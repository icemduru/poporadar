"""FMI Open Data WFS extractor for Finnish regional temperature and humidity."""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta

import httpx
import psycopg
from lxml import etree

from src.config import settings
from src.ingestion.http import get_with_retry
from src.ingestion.models import FmiWeatherDailyRecord

logger = logging.getLogger(__name__)

FMI_WFS_URL = "https://opendata.fmi.fi/wfs"
FMI_STORED_QUERY = "fmi::observations::weather::hourly::simple"
FMI_PARAMETERS = "TA_PT1H_AVG,RH_PT1H_AVG"
BSWFS_NS = "{http://xml.fmi.fi/schema/wfs/2.0}"

# Representative FMI station place names verified against FMI WFS for all 23 areas
REGION_FMI_PLACES: dict[str, str] = {
    "01": "Porvoo",
    "02": "Hyvinkää",
    "03": "Espoo",
    "04": "Vantaa",
    "05": "Turku",
    "06": "Pori",
    "07": "Hämeenlinna",
    "08": "Tampere",
    "09": "Lahti",
    "10": "Kouvola",
    "11": "Lappeenranta",
    "12": "Mikkeli",
    "13": "Kuopio",
    "14": "Joensuu",
    "15": "Jyväskylä",
    "16": "Seinäjoki",
    "17": "Vaasa",
    "18": "Kokkola",
    "19": "Oulu",
    "20": "Kajaani",
    "21": "Rovaniemi",
    "90": "Helsinki",
    "91": "Mariehamn",
}


def parse_fmi_hourly_xml(
    xml_bytes: bytes,
    region_code: str,
    place: str,
) -> list[FmiWeatherDailyRecord]:
    """Parse FMI BsWfsElement hourly XML and aggregate into daily temperature & humidity records."""
    root = etree.fromstring(xml_bytes)
    by_date_temps: dict[date, list[float]] = defaultdict(list)
    by_date_rhs: dict[date, list[float]] = defaultdict(list)
    by_date_hours: dict[date, set[str]] = defaultdict(set)

    for elem in root.findall(f".//{BSWFS_NS}BsWfsElement"):
        ts = elem.findtext(f"{BSWFS_NS}Time")
        pname = elem.findtext(f"{BSWFS_NS}ParameterName")
        pval = elem.findtext(f"{BSWFS_NS}ParameterValue")
        if not ts or not pname or not pval or pval == "NaN":
            continue

        obs_day = date.fromisoformat(ts[:10])
        try:
            num_val = float(pval)
        except ValueError:
            continue

        by_date_hours[obs_day].add(ts)
        if pname == "TA_PT1H_AVG":
            by_date_temps[obs_day].append(num_val)
        elif pname == "RH_PT1H_AVG":
            by_date_rhs[obs_day].append(max(0.0, min(100.0, num_val)))

    records: list[FmiWeatherDailyRecord] = []
    for obs_day in sorted(by_date_hours):
        temps = by_date_temps.get(obs_day, [])
        rhs = by_date_rhs.get(obs_day, [])
        if not temps and not rhs:
            continue
        records.append(
            FmiWeatherDailyRecord(
                region_code=region_code,
                station_place=place,
                obs_date=obs_day,
                temp_mean_c=round(sum(temps) / len(temps), 2) if temps else None,
                temp_min_c=round(min(temps), 2) if temps else None,
                rh_mean_pct=round(sum(rhs) / len(rhs), 2) if rhs else None,
                sample_hours=len(by_date_hours[obs_day]),
            )
        )
    return records


def fetch_fmi_weather_for_region(
    client: httpx.Client,
    region_code: str,
    place: str,
    lookback_days: int,
) -> list[FmiWeatherDailyRecord]:
    """Fetch hourly weather in 7-day WFS chunks (FMI WFS limits single request span to ~1 week)."""
    end_dt = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    start_dt = end_dt - timedelta(days=lookback_days)

    merged_by_day: dict[date, FmiWeatherDailyRecord] = {}
    cursor_start = start_dt
    while cursor_start < end_dt:
        cursor_end = min(cursor_start + timedelta(days=7), end_dt)
        resp = get_with_retry(
            client,
            FMI_WFS_URL,
            params={
                "service": "WFS",
                "version": "2.0.0",
                "request": "getFeature",
                "storedquery_id": FMI_STORED_QUERY,
                "place": place,
                "starttime": cursor_start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "endtime": cursor_end.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "parameters": FMI_PARAMETERS,
            },
        )
        for rec in parse_fmi_hourly_xml(resp.content, region_code=region_code, place=place):
            # Prefer record with more sample hours if day straddles two 7-day chunks
            existing = merged_by_day.get(rec.obs_date)
            if existing is None or rec.sample_hours >= existing.sample_hours:
                merged_by_day[rec.obs_date] = rec
        cursor_start = cursor_end

    return [merged_by_day[d] for d in sorted(merged_by_day)]


def ingest_fmi_weather(
    conn: psycopg.Connection,
    client: httpx.Client,
    lookback_days: int | None = None,
) -> int:
    """Fetch FMI weather observations for all 23 regions and upsert into raw.fmi_weather_daily."""
    days = lookback_days or settings.weather_lookback_days
    all_records: list[FmiWeatherDailyRecord] = []
    failed_regions: list[str] = []
    for region_code, place in REGION_FMI_PLACES.items():
        try:
            all_records.extend(fetch_fmi_weather_for_region(client, region_code, place, days))
        except httpx.HTTPError as exc:
            failed_regions.append(f"{region_code}({place})")
            logger.warning(
                "Skipping FMI station %s (%s) after retries: %s", region_code, place, exc
            )

    if not all_records:
        raise RuntimeError(f"All FMI stations failed: {', '.join(failed_regions)}")

    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO raw.fmi_weather_daily (
                region_code,
                station_place,
                obs_date,
                temp_mean_c,
                temp_min_c,
                rh_mean_pct,
                sample_hours
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (region_code, obs_date) DO UPDATE SET
                station_place = EXCLUDED.station_place,
                temp_mean_c = EXCLUDED.temp_mean_c,
                temp_min_c = EXCLUDED.temp_min_c,
                rh_mean_pct = EXCLUDED.rh_mean_pct,
                sample_hours = EXCLUDED.sample_hours,
                ingested_at = NOW()
            """,
            [
                (
                    r.region_code,
                    r.station_place,
                    r.obs_date,
                    r.temp_mean_c,
                    r.temp_min_c,
                    r.rh_mean_pct,
                    r.sample_hours,
                )
                for r in all_records
            ],
        )
    conn.commit()
    return len(all_records)
