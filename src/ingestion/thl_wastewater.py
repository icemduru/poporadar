"""THL Wastewater Surveillance extractor and plant-to-county mapping."""

from __future__ import annotations

import json
from datetime import date

import httpx
import psycopg

from src.ingestion.http import get_with_retry
from src.ingestion.models import ThlWastewaterRecord

THL_WASTEWATER_URL = "https://www.thl.fi/episeuranta/jatevesi/wastewater_weekly_report.html"

VIRUS_LABEL_MAP: dict[str, str] = {
    "SARS-CoV-2": "sars_cov_2",
    "Influenza A": "influenza_a",
    "Influenza B": "influenza_b",
}

# Mapping of THL wastewater treatment plants to Finnish Sotkanet region_code (hyvinvointialue / FI)
WASTEWATER_PLANT_REGION_MAP: dict[str, tuple[str | None, str]] = {
    "Aggregated": ("Aggregated", "FI"),
    "Viikinmäki": ("Helsinki", "90"),
    "Blominmäki": ("Espoo", "03"),
    "Suomenoja": ("Espoo", "03"),
    "Nummela": ("Vihti", "03"),
    "Kakolanmäki": ("Turku", "05"),
    "Salonkeskuspuhdistamo": ("Salo", "05"),
    "Luotsinmäki": ("Pori", "06"),
    "Maanpäänniemi": ("Rauma", "06"),
    "Paroinen": ("Hämeenlinna", "07"),
    "Sulkavuori": ("Tampere", "08"),
    "Viinikanlahti": ("Tampere", "08"),
    "Ali-Juhakkala": ("Lahti", "09"),
    "Kariniemi": ("Lahti", "09"),
    "Mussalo": ("Kotka", "10"),
    "Mäkikylä": ("Kouvola", "10"),
    "Toikansuo": ("Lappeenranta", "11"),
    "Kenkäveronniemi": ("Mikkeli", "12"),
    "Pihlajaniemi": ("Savonlinna", "12"),
    "Lehtoniemi": ("Kuopio", "13"),
    "Kuhasalo": ("Joensuu", "14"),
    "Nenäinniemi": ("Jyväskylä", "15"),
    "Seinäjoenkeskuspuhdistamo": ("Seinäjoki", "16"),
    "Pått": ("Vaasa", "17"),
    "Alheda": ("Jakobstad", "17"),
    "Hopeakivenlahti": ("Kokkola", "18"),
    "Taskila": ("Oulu", "19"),
    "Peuraniemi": ("Kajaani", "20"),
    "Alakorkalo": ("Rovaniemi", "21"),
    "Peurasaari": ("Kemi", "21"),
    "Lotsbroverket": ("Mariehamn", "91"),
}


def _clean_str(val: object) -> str | None:
    if val is None:
        return None
    text = str(val).strip()
    return text if text else None


def parse_wastewater_html(html: str) -> list[ThlWastewaterRecord]:
    """Extract structured wastewater records from THL's embedded DT DataTable JSON."""
    parts = html.split("data-for=")
    table_data: list[list] | None = None

    for part in parts[1:]:
        if ">" not in part or "</script>" not in part:
            continue
        payload = part.split(">", 1)[1].split("</script>", 1)[0]
        if not payload.strip().startswith("{"):
            continue
        obj = json.loads(payload)
        x = obj.get("x", {})
        if isinstance(x, dict) and "container" in x and "Date of sample" in x["container"]:
            table_data = x["data"]
            break

    if table_data is None or not table_data:
        raise ValueError("Could not locate wastewater DataTable widget inside THL HTML")

    num_rows = len(table_data[0])
    records: list[ThlWastewaterRecord] = []
    for i in range(num_rows):
        virus_label = str(table_data[7][i]).strip()
        pathogen_code = VIRUS_LABEL_MAP.get(virus_label)
        if pathogen_code is None:
            continue

        rna_raw = table_data[9][i]
        residents_raw = table_data[3][i]
        inflow_raw = table_data[4][i]

        records.append(
            ThlWastewaterRecord(
                sample_date=date.fromisoformat(str(table_data[0][i])),
                treatment_plant=str(table_data[1][i]).strip(),
                location=_clean_str(table_data[2][i]),
                residents=int(residents_raw) if residents_raw is not None else None,
                inflow=float(inflow_raw) if inflow_raw is not None else None,
                method=_clean_str(table_data[5][i]),
                uncertainties=_clean_str(table_data[6][i]),
                pathogen_code=pathogen_code,
                wastewater_result=_clean_str(table_data[8][i]),
                normalized_rna_count=float(rna_raw) if rna_raw is not None else None,
            )
        )
    return records


def fetch_thl_wastewater(client: httpx.Client) -> list[ThlWastewaterRecord]:
    resp = get_with_retry(client, THL_WASTEWATER_URL)
    return parse_wastewater_html(resp.text)


def ingest_thl_wastewater(conn: psycopg.Connection, client: httpx.Client) -> int:
    """Upsert plant-to-region reference map and THL wastewater measurements."""
    records = fetch_thl_wastewater(client)

    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO raw.ref_wastewater_region_map (treatment_plant, location, region_code)
            VALUES (%s, %s, %s)
            ON CONFLICT (treatment_plant) DO UPDATE SET
                location = EXCLUDED.location,
                region_code = EXCLUDED.region_code,
                updated_at = NOW()
            """,
            [
                (plant, location, region_code)
                for plant, (location, region_code) in WASTEWATER_PLANT_REGION_MAP.items()
            ],
        )

        cur.executemany(
            """
            INSERT INTO raw.thl_wastewater (
                sample_date,
                treatment_plant,
                location,
                residents,
                inflow,
                method,
                uncertainties,
                pathogen_code,
                wastewater_result,
                normalized_rna_count
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (sample_date, treatment_plant, pathogen_code) DO UPDATE SET
                location = EXCLUDED.location,
                residents = EXCLUDED.residents,
                inflow = EXCLUDED.inflow,
                method = EXCLUDED.method,
                uncertainties = EXCLUDED.uncertainties,
                wastewater_result = EXCLUDED.wastewater_result,
                normalized_rna_count = EXCLUDED.normalized_rna_count,
                ingested_at = NOW()
            """,
            [
                (
                    r.sample_date,
                    r.treatment_plant,
                    r.location,
                    r.residents,
                    r.inflow,
                    r.method,
                    r.uncertainties,
                    r.pathogen_code,
                    r.wastewater_result,
                    r.normalized_rna_count,
                )
                for r in records
            ],
        )
    conn.commit()
    return len(records)
