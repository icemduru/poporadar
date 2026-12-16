"""THL Sampo Infectious Diseases Register (weekly cube) extractor."""

from __future__ import annotations

import json
import re

import httpx
import psycopg

from src.config import settings
from src.ingestion.http import get_with_retry
from src.ingestion.models import ThlClinicalCaseRecord

SAMPO_DIMS_URL = (
    "https://sampo.thl.fi/pivot/prod/en/ttr/casesweek/fact_ttr_casesweek.dimensions.json"
)
SAMPO_DATA_URL = "https://sampo.thl.fi/pivot/prod/en/ttr/casesweek/fact_ttr_casesweek.json"

TARGET_PATHOGENS: dict[str, str] = {
    "influenza_a": "Influenza A",
    "influenza_b": "Influenza B",
    "rsv": "RSV",
    "sars_cov_2": "Coronavirus SARS-CoV-2",
}


def parse_jsonp(text: str) -> list:
    match = re.match(r"^[^(]+\((.*)\)\s*;?\s*$", text, re.S)
    if not match:
        raise ValueError("Expected JSONP payload from THL Sampo dimensions endpoint")
    return json.loads(match.group(1))


def _index_items(index_obj: dict[str, int] | list[str]) -> list[tuple[str, int]]:
    if isinstance(index_obj, dict):
        return sorted(index_obj.items(), key=lambda x: x[1])
    return [(str(k), i) for i, k in enumerate(index_obj)]


def unpack_casesweek_slice(
    dataset: dict,
    pathogen_code: str,
    pathogen_name_en: str,
    hva_sid_to_code: dict[str, str],
    week_sid_to_code: dict[str, str],
) -> list[ThlClinicalCaseRecord]:
    """Unpack a 2D JSON-stat 2.0 slice (hva x yearweek) into validated Pydantic records."""
    dim_ids: list[str] = dataset["dimension"]["id"]
    dim_sizes: list[int] = dataset["dimension"]["size"]
    values = dataset.get("value", {})

    hva_cat = dataset["dimension"]["hva"]["category"]
    week_cat = dataset["dimension"]["yearweek"]["category"]
    hva_items = _index_items(hva_cat["index"])
    week_items = _index_items(week_cat["index"])
    hva_labels: dict[str, str] = hva_cat["label"]

    strides = [1] * len(dim_ids)
    for i in range(len(dim_ids) - 2, -1, -1):
        strides[i] = strides[i + 1] * dim_sizes[i + 1]

    hva_pos = dim_ids.index("hva")
    week_pos = dim_ids.index("yearweek")

    records: list[ThlClinicalCaseRecord] = []
    for h_sid, h_idx in hva_items:
        h_sid_str = str(h_sid)
        hva_code = hva_sid_to_code.get(h_sid_str, h_sid_str)
        region_label_en = str(hva_labels.get(h_sid_str, h_sid_str))

        for w_sid, w_idx in week_items:
            w_sid_str = str(w_sid)
            iso_week_label = week_sid_to_code[w_sid_str]
            year_part, week_part = iso_week_label.split("-W")
            flat_idx = h_idx * strides[hva_pos] + w_idx * strides[week_pos]

            if isinstance(values, dict):
                raw_val = values.get(str(flat_idx), 0)
            else:
                raw_val = (
                    values[flat_idx]
                    if flat_idx < len(values) and values[flat_idx] is not None
                    else 0
                )

            records.append(
                ThlClinicalCaseRecord(
                    hva_code=hva_code,
                    region_label_en=region_label_en,
                    pathogen_code=pathogen_code,
                    pathogen_name_en=pathogen_name_en,
                    iso_year=int(year_part),
                    iso_week=int(week_part),
                    iso_week_label=iso_week_label,
                    case_count=int(raw_val),
                )
            )
    return records


def fetch_thl_clinical_cases(
    client: httpx.Client,
    years: list[int] | None = None,
) -> list[ThlClinicalCaseRecord]:
    target_years = {str(y) for y in (years or settings.clinical_years)}
    dims_resp = get_with_retry(client, SAMPO_DIMS_URL)
    dims = parse_jsonp(dims_resp.text)

    # Dimension 0: microbes
    label_to_internal = {v: k for k, v in TARGET_PATHOGENS.items()}
    microbes = [
        (label_to_internal[m["label"]], m["label"], m["sid"])
        for m in dims[0]["children"][0]["children"]
        if m["label"] in label_to_internal
    ]

    # Dimension 1: yearweek
    year_nodes = [
        y for y in dims[1]["children"][0]["children"] if str(y.get("code")) in target_years
    ]

    # Dimension 2: HVA areas (hva1 root + hva2..hva24 children)
    hva_root = dims[2]["children"][0]
    hva_sid_to_code = {
        str(h["sid"]): str(h.get("code") or h["sid"]) for h in [hva_root, *hva_root["children"]]
    }

    all_records: list[ThlClinicalCaseRecord] = []
    for pathogen_code, pathogen_label, microbe_sid in microbes:
        for year_node in year_nodes:
            week_nodes = year_node.get("children", [])
            if not week_nodes:
                continue
            week_sids = ".".join(str(w["sid"]) for w in week_nodes)
            week_sid_to_code = {str(w["sid"]): str(w["code"]) for w in week_nodes}

            resp = get_with_retry(
                client,
                SAMPO_DATA_URL,
                params={
                    "row": f"hva-{hva_root['sid']}L",
                    "column": f"yearweek-{week_sids}",
                    "filter": f"nidrreportgroup-{microbe_sid}",
                },
            )
            dataset = resp.json()["dataset"]
            all_records.extend(
                unpack_casesweek_slice(
                    dataset=dataset,
                    pathogen_code=pathogen_code,
                    pathogen_name_en=pathogen_label,
                    hva_sid_to_code=hva_sid_to_code,
                    week_sid_to_code=week_sid_to_code,
                )
            )
    return all_records


def ingest_thl_clinical(conn: psycopg.Connection, client: httpx.Client) -> int:
    """Fetch and idempotently upsert weekly clinical infectious disease cases."""
    records = fetch_thl_clinical_cases(client)
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO raw.thl_clinical_cases (
                hva_code,
                region_label_en,
                pathogen_code,
                pathogen_name_en,
                iso_year,
                iso_week,
                iso_week_label,
                case_count
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (hva_code, pathogen_code, iso_year, iso_week) DO UPDATE SET
                region_label_en = EXCLUDED.region_label_en,
                pathogen_name_en = EXCLUDED.pathogen_name_en,
                iso_week_label = EXCLUDED.iso_week_label,
                case_count = EXCLUDED.case_count,
                ingested_at = NOW()
            """,
            [
                (
                    r.hva_code,
                    r.region_label_en,
                    r.pathogen_code,
                    r.pathogen_name_en,
                    r.iso_year,
                    r.iso_week,
                    r.iso_week_label,
                    r.case_count,
                )
                for r in records
            ],
        )
    conn.commit()
    return len(records)
