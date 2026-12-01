"""Export human-readable CSV samples from all 4 live PöpöRadar data sources.

Creates files in data_samples/ (gitignored) so you can inspect the raw shapes,
values, and real-world quirks directly in Excel, Numbers, or VS Code.
"""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
from lxml import etree

OUT_DIR = Path(__file__).resolve().parent.parent / "data_samples"
OUT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "PopoRadar/0.1 (https://github.com/poporadar)"}


def _parse_jsonp(text: str) -> list | dict:
    match = re.match(r"^[^(]+\((.*)\)\s*;?\s*$", text, re.S)
    if not match:
        raise ValueError("Expected JSONP payload")
    return json.loads(match.group(1))


def export_sotkanet(client: httpx.Client) -> tuple[Path, int]:
    regions = client.get("https://sotkanet.fi/rest/1.1/regions").json()
    selected = [r for r in regions if r.get("category") in {"HYVINVOINTIALUE", "MAA"}]

    pop_rows = client.get(
        "https://sotkanet.fi/rest/1.1/json",
        params={"indicator": 127, "years": [2023, 2024, 2025], "genders": "total"},
    ).json()
    pop_map: dict[tuple[int, int], int] = {
        (row["region"], row["year"]): row["value"] for row in pop_rows
    }

    out_path = OUT_DIR / "01_sotkanet_regions_population.csv"
    rows_written = 0
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "region_id",
                "region_code",
                "category",
                "name_fi",
                "name_en",
                "pop_2023",
                "pop_2024",
                "pop_2025",
            ]
        )
        for r in sorted(selected, key=lambda x: (x["category"], str(x.get("code", "")))):
            rid = r["id"]
            writer.writerow(
                [
                    rid,
                    r.get("code", ""),
                    r.get("category", ""),
                    r.get("title", {}).get("fi", ""),
                    r.get("title", {}).get("en", ""),
                    pop_map.get((rid, 2023), ""),
                    pop_map.get((rid, 2024), ""),
                    pop_map.get((rid, 2025), ""),
                ]
            )
            rows_written += 1

    return out_path, rows_written


def export_thl_clinical(client: httpx.Client) -> tuple[Path, int]:
    dims_url = "https://sampo.thl.fi/pivot/prod/en/ttr/casesweek/fact_ttr_casesweek.dimensions.json"
    dims = _parse_jsonp(client.get(dims_url).text)

    # Resolve target pathogens dynamically from dimension 0
    target_labels = {"Influenza A", "Influenza B", "RSV", "Coronavirus SARS-CoV-2"}
    microbe_nodes = dims[0]["children"][0]["children"]
    targets = [m for m in microbe_nodes if m["label"] in target_labels]

    # Resolve all 2026 weeks from dimension 1
    year_nodes = dims[1]["children"][0]["children"]
    y2026 = next(y for y in year_nodes if str(y.get("code")) == "2026")
    week_nodes = y2026["children"]
    week_sids = ".".join(str(w["sid"]) for w in week_nodes)
    week_sid_to_code = {str(w["sid"]): w.get("code", w["label"]) for w in week_nodes}

    # Resolve HVA code mapping from dimension 2
    hva_nodes = [dims[2]["children"][0], *dims[2]["children"][0]["children"]]
    hva_sid_to_code = {str(h["sid"]): h.get("code", str(h["sid"])) for h in hva_nodes}

    data_url = "https://sampo.thl.fi/pivot/prod/en/ttr/casesweek/fact_ttr_casesweek.json"
    out_path = OUT_DIR / "02_thl_clinical_weekly_2026.csv"
    rows_written = 0

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["pathogen", "hva_code", "region_name", "iso_week", "cases"])

        for microbe in targets:
            resp = client.get(
                data_url,
                params={
                    "row": "hva-841988L",
                    "column": f"yearweek-{week_sids}",
                    "filter": f"nidrreportgroup-{microbe['sid']}",
                },
            )
            resp.raise_for_status()
            ds = resp.json()["dataset"]
            dim_ids = ds["dimension"]["id"]
            dim_sizes = ds["dimension"]["size"]
            values = ds.get("value", {})

            hva_dim = ds["dimension"]["hva"]["category"]
            week_dim = ds["dimension"]["yearweek"]["category"]
            hva_index = hva_dim["index"]
            week_index = week_dim["index"]
            hva_labels = hva_dim["label"]

            # Support both dict-style and list-style index in JSON-stat 2.0
            hva_items = (
                sorted(hva_index.items(), key=lambda x: x[1])
                if isinstance(hva_index, dict)
                else [(k, i) for i, k in enumerate(hva_index)]
            )
            week_items = (
                sorted(week_index.items(), key=lambda x: x[1])
                if isinstance(week_index, dict)
                else [(k, i) for i, k in enumerate(week_index)]
            )

            hva_pos = dim_ids.index("hva")
            week_pos = dim_ids.index("yearweek")
            strides = [1] * len(dim_ids)
            for i in range(len(dim_ids) - 2, -1, -1):
                strides[i] = strides[i + 1] * dim_sizes[i + 1]

            for h_sid, h_idx in hva_items:
                for w_sid, w_idx in week_items:
                    flat_idx = h_idx * strides[hva_pos] + w_idx * strides[week_pos]
                    if isinstance(values, dict):
                        raw_val = values.get(str(flat_idx), 0)
                    else:
                        raw_val = (
                            values[flat_idx]
                            if flat_idx < len(values) and values[flat_idx] is not None
                            else 0
                        )
                    writer.writerow(
                        [
                            microbe["label"],
                            hva_sid_to_code.get(str(h_sid), str(h_sid)),
                            hva_labels.get(str(h_sid), str(h_sid)),
                            week_sid_to_code.get(str(w_sid), str(w_sid)),
                            int(raw_val),
                        ]
                    )
                    rows_written += 1

    return out_path, rows_written


def export_thl_wastewater(client: httpx.Client) -> tuple[Path, int]:
    url = "https://www.thl.fi/episeuranta/jatevesi/wastewater_weekly_report.html"
    resp = client.get(url, timeout=30.0)
    resp.raise_for_status()

    parts = resp.text.split("data-for=")
    table_data = None
    for part in parts[1:]:
        payload = part.split(">", 1)[1].split("</script>", 1)[0]
        if not payload.strip().startswith("{"):
            continue
        obj = json.loads(payload)
        x = obj.get("x", {})
        if isinstance(x, dict) and "container" in x and "Date of sample" in x["container"]:
            table_data = x["data"]
            break

    if table_data is None:
        raise RuntimeError("Could not locate wastewater DT DataTable inside THL HTML")

    out_path = OUT_DIR / "03_thl_wastewater_samples.csv"
    num_rows = len(table_data[0])
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "date_of_sample",
                "treatment_plant",
                "location",
                "residents",
                "inflow",
                "method",
                "uncertainties",
                "virus",
                "wastewater_result",
                "normalized_rna_count",
            ]
        )
        for i in range(num_rows):
            writer.writerow(["" if col[i] is None else col[i] for col in table_data])

    return out_path, num_rows


def export_fmi_weather(client: httpx.Client) -> tuple[Path, int]:
    end_dt = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    start_dt = end_dt - timedelta(days=7)

    resp = client.get(
        "https://opendata.fmi.fi/wfs",
        params={
            "service": "WFS",
            "version": "2.0.0",
            "request": "getFeature",
            "storedquery_id": "fmi::observations::weather::hourly::simple",
            "place": "helsinki",
            "starttime": start_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "endtime": end_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "parameters": "TA_PT1H_AVG,RH_PT1H_AVG",
        },
    )
    resp.raise_for_status()

    root = etree.fromstring(resp.content)
    ns = "{http://xml.fmi.fi/schema/wfs/2.0}"
    by_time: dict[str, dict[str, str]] = defaultdict(dict)
    for elem in root.findall(f".//{ns}BsWfsElement"):
        ts = elem.findtext(f"{ns}Time") or ""
        pname = elem.findtext(f"{ns}ParameterName") or ""
        pval = elem.findtext(f"{ns}ParameterValue") or ""
        if ts and pname:
            by_time[ts][pname] = "" if pval == "NaN" else pval

    out_path = OUT_DIR / "04_fmi_weather_helsinki_7d.csv"
    rows_written = 0
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp_utc", "place", "temp_c_avg", "rh_pct_avg"])
        for ts in sorted(by_time):
            vals = by_time[ts]
            writer.writerow(
                [ts, "helsinki", vals.get("TA_PT1H_AVG", ""), vals.get("RH_PT1H_AVG", "")]
            )
            rows_written += 1

    return out_path, rows_written


def main() -> None:
    with httpx.Client(headers=HEADERS, timeout=30.0, follow_redirects=True) as client:
        for label, fn in [
            ("Sotkanet regions + population", export_sotkanet),
            ("THL clinical weekly (2026)", export_thl_clinical),
            ("THL wastewater samples", export_thl_wastewater),
            ("FMI weather Helsinki (7d hourly)", export_fmi_weather),
        ]:
            path, count = fn(client)
            print(f"{label}: {count:,} rows -> {path}")


if __name__ == "__main__":
    main()
