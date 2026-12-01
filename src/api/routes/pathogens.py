"""Endpoints for tracked respiratory pathogens and weekly regional trends."""

from __future__ import annotations

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.dependencies import get_db
from src.api.schemas import (
    PathogenInfo,
    PathogensResponse,
    PathogenTrendsResponse,
    RegionItem,
    WeeklyTrendPoint,
)

router = APIRouter(prefix="/pathogens", tags=["Pathogens"])

PATHOGEN_CATALOG: dict[str, PathogenInfo] = {
    "influenza_a": PathogenInfo(code="influenza_a", name_en="Influenza A", name_fi="Influenssa A"),
    "influenza_b": PathogenInfo(code="influenza_b", name_en="Influenza B", name_fi="Influenssa B"),
    "rsv": PathogenInfo(
        code="rsv",
        name_en="Respiratory Syncytial Virus (RSV)",
        name_fi="RS-virus (RSV)",
    ),
    "sars_cov_2": PathogenInfo(
        code="sars_cov_2",
        name_en="Coronavirus SARS-CoV-2",
        name_fi="Koronavirus SARS-CoV-2",
    ),
}


@router.get("", response_model=PathogensResponse, summary="List tracked pathogens")
def list_pathogens() -> PathogensResponse:
    """Return the respiratory pathogens tracked by PöpöRadar."""
    items = list(PATHOGEN_CATALOG.values())
    return PathogensResponse(count=len(items), pathogens=items)


@router.get(
    "/{pathogen_code}/trends",
    response_model=PathogenTrendsResponse,
    summary="Get weekly clinical, wastewater, and weather trends for a pathogen and region",
)
def get_pathogen_trends(
    pathogen_code: str,
    region: str = Query(default="FI", description="Region code (e.g., 'FI' or '90' for Helsinki)"),
    weeks: int = Query(
        default=26, ge=1, le=156, description="Number of most recent weeks to return"
    ),
    conn: psycopg.Connection = Depends(get_db),
) -> PathogenTrendsResponse:
    """Return weekly case counts, per-100k incidence, 4-week rolling averages, wastewater RNA, and weather."""
    pathogen = PATHOGEN_CATALOG.get(pathogen_code)
    if pathogen is None:
        raise HTTPException(status_code=404, detail=f"Unknown pathogen code: {pathogen_code}")

    region_code = region.upper() if region.upper() == "FI" else region
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT region_code, category, name_fi, name_en, population, population_year
            FROM staging.regions
            WHERE region_code = %s
            """,
            (region_code,),
        )
        reg_row = cur.fetchone()
        if reg_row is None:
            raise HTTPException(status_code=404, detail=f"Unknown region code: {region}")

        cur.execute(
            """
            SELECT
                week_start_date,
                iso_year || '-W' || LPAD(iso_week::text, 2, '0') AS iso_week,
                case_count,
                incidence_per_100k,
                rolling_4w_incidence,
                wow_change_pct,
                wastewater_rna,
                wastewater_wow_pct,
                wastewater_result,
                temp_avg_c,
                rh_avg_pct
            FROM (
                SELECT
                    week_start_date,
                    iso_year,
                    iso_week,
                    case_count,
                    incidence_per_100k,
                    rolling_4w_incidence,
                    wow_change_pct,
                    wastewater_rna,
                    wastewater_wow_pct,
                    wastewater_result,
                    temp_avg_c,
                    rh_avg_pct
                FROM analytics.regional_weekly_metrics
                WHERE region_code = %s
                  AND pathogen_code = %s
                ORDER BY week_start_date DESC
                LIMIT %s
            ) recent
            ORDER BY week_start_date ASC
            """,
            (region_code, pathogen_code, weeks),
        )
        trend_rows = cur.fetchall()

    region_item = RegionItem(
        region_code=reg_row[0],
        category=reg_row[1],
        name_fi=reg_row[2],
        name_en=reg_row[3],
        population=reg_row[4],
        population_year=reg_row[5],
    )
    series = [
        WeeklyTrendPoint(
            week_start_date=r[0],
            iso_week=r[1],
            case_count=r[2],
            incidence_per_100k=float(r[3]),
            rolling_4w_incidence=float(r[4]),
            wow_change_pct=float(r[5]) if r[5] is not None else None,
            wastewater_rna=float(r[6]) if r[6] is not None else None,
            wastewater_wow_pct=float(r[7]) if r[7] is not None else None,
            wastewater_result=r[8],
            temp_avg_c=float(r[9]) if r[9] is not None else None,
            rh_avg_pct=float(r[10]) if r[10] is not None else None,
        )
        for r in trend_rows
    ]
    return PathogenTrendsResponse(
        pathogen=pathogen,
        region=region_item,
        weeks_requested=weeks,
        series=series,
    )
