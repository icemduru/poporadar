"""THL Sotkanet extractor for Finnish wellbeing services counties and populations."""

from __future__ import annotations

import httpx
import psycopg

from src.config import settings
from src.ingestion.http import get_with_retry
from src.ingestion.models import SotkanetPopulationRecord, SotkanetRegionRecord

SOTKANET_REGIONS_URL = "https://sotkanet.fi/rest/1.1/regions"
SOTKANET_DATA_URL = "https://sotkanet.fi/rest/1.1/json"
POPULATION_INDICATOR_ID = 127
TARGET_CATEGORIES = {"HYVINVOINTIALUE", "MAA"}


def fetch_sotkanet_regions(client: httpx.Client) -> list[SotkanetRegionRecord]:
    resp = get_with_retry(client, SOTKANET_REGIONS_URL)
    records: list[SotkanetRegionRecord] = []
    for item in resp.json():
        if item.get("category") not in TARGET_CATEGORIES:
            continue
        title = item.get("title") or {}
        records.append(
            SotkanetRegionRecord(
                region_id=int(item["id"]),
                region_code=str(item["code"]),
                category=str(item["category"]),
                title_fi=str(title.get("fi") or ""),
                title_en=str(title.get("en") or ""),
            )
        )
    return records


def fetch_sotkanet_populations(
    client: httpx.Client,
    region_ids: set[int],
    years: list[int] | None = None,
) -> list[SotkanetPopulationRecord]:
    target_years = years or settings.population_years
    resp = get_with_retry(
        client,
        SOTKANET_DATA_URL,
        params={
            "indicator": POPULATION_INDICATOR_ID,
            "years": target_years,
            "genders": "total",
        },
    )
    records: list[SotkanetPopulationRecord] = []
    for row in resp.json():
        rid = int(row["region"])
        if rid not in region_ids or row.get("value") is None:
            continue
        records.append(
            SotkanetPopulationRecord(
                region_id=rid,
                year=int(row["year"]),
                population=int(row["value"]),
            )
        )
    return records


def ingest_sotkanet(conn: psycopg.Connection, client: httpx.Client) -> tuple[int, int]:
    """Fetch and idempotently upsert Sotkanet regions and population denominators."""
    regions = fetch_sotkanet_regions(client)
    region_ids = {r.region_id for r in regions}
    populations = fetch_sotkanet_populations(client, region_ids=region_ids)

    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO raw.sotkanet_regions (region_id, region_code, category, title_fi, title_en)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (region_id) DO UPDATE SET
                region_code = EXCLUDED.region_code,
                category = EXCLUDED.category,
                title_fi = EXCLUDED.title_fi,
                title_en = EXCLUDED.title_en,
                ingested_at = NOW()
            """,
            [(r.region_id, r.region_code, r.category, r.title_fi, r.title_en) for r in regions],
        )
        cur.executemany(
            """
            INSERT INTO raw.sotkanet_population (region_id, year, population)
            VALUES (%s, %s, %s)
            ON CONFLICT (region_id, year) DO UPDATE SET
                population = EXCLUDED.population,
                ingested_at = NOW()
            """,
            [(p.region_id, p.year, p.population) for p in populations],
        )
    conn.commit()
    return len(regions), len(populations)
