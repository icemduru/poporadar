"""Endpoints for Finnish wellbeing services counties (hyvinvointialueet)."""

from __future__ import annotations

import psycopg
from fastapi import APIRouter, Depends, HTTPException

from src.api.dependencies import get_db
from src.api.routes.meter import row_to_meter_summary
from src.api.routes.pathogens import PATHOGEN_CATALOG
from src.api.schemas import (
    AlertItem,
    RegionDetailResponse,
    RegionItem,
    RegionPathogenSnapshot,
    RegionsResponse,
    WeatherContext,
)

router = APIRouter(prefix="/regions", tags=["Regions"])


@router.get("", response_model=RegionsResponse, summary="List Finnish regions and populations")
def list_regions(conn: psycopg.Connection = Depends(get_db)) -> RegionsResponse:
    """Return national (`FI`) and all 23 wellbeing services counties / areas with latest populations."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                region_code,
                category,
                name_fi,
                name_en,
                population,
                population_year
            FROM staging.regions
            ORDER BY CASE WHEN region_code = 'FI' THEN 0 ELSE 1 END, region_code
            """
        )
        rows = cur.fetchall()

    items = [
        RegionItem(
            region_code=row[0],
            category=row[1],
            name_fi=row[2],
            name_en=row[3],
            population=row[4],
            population_year=row[5],
        )
        for row in rows
    ]
    return RegionsResponse(count=len(items), regions=items)


@router.get(
    "/{region_code}",
    response_model=RegionDetailResponse,
    summary="Get detailed PöpöMeter, weather context, top pathogens, and alerts for one region",
)
def get_region_detail(
    region_code: str,
    conn: psycopg.Connection = Depends(get_db),
) -> RegionDetailResponse:
    """Return latest complete-week PöpöMeter breakdown, FMI weather context, pathogens, and alerts."""
    normalized_code = region_code.upper() if region_code.upper() == "FI" else region_code
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT region_code, category, name_fi, name_en, population, population_year
            FROM staging.regions
            WHERE region_code = %s
            """,
            (normalized_code,),
        )
        reg_row = cur.fetchone()
        if reg_row is None:
            raise HTTPException(status_code=404, detail=f"Unknown region code: {region_code}")

        cur.execute(
            """
            SELECT
                p.week_start_date,
                p.iso_week,
                p.region_code,
                r.name_en,
                r.name_fi,
                p.score,
                p.tier,
                p.wastewater_component,
                p.clinical_component,
                p.momentum_component,
                p.has_wastewater_data,
                p.dominant_pathogen,
                p.details_json
            FROM analytics.popometer_scores p
            JOIN staging.regions r ON r.region_code = p.region_code
            WHERE p.region_code = %s
            ORDER BY p.week_start_date DESC
            LIMIT 1
            """,
            (normalized_code,),
        )
        meter_row = cur.fetchone()
        if meter_row is None:
            raise HTTPException(status_code=503, detail="PöpöMeter scores not yet computed")

        target_week = meter_row[0]
        as_of_week = meter_row[1]

        cur.execute(
            """
            SELECT
                iso_week,
                temp_avg_c,
                temp_min_c,
                rh_avg_pct,
                abs_humidity_g_m3,
                condition_key,
                badge_en,
                badge_fi
            FROM analytics.weather_context
            WHERE region_code = %s
              AND week_start_date = %s
            """,
            (normalized_code, target_week),
        )
        wx_row = cur.fetchone()

        cur.execute(
            """
            SELECT
                m.pathogen_code,
                m.case_count,
                m.incidence_per_100k,
                m.rolling_4w_incidence,
                m.wow_change_pct,
                m.wastewater_rna,
                m.wastewater_wow_pct,
                m.wastewater_result
            FROM analytics.regional_weekly_metrics m
            WHERE m.region_code = %s
              AND m.week_start_date = %s
            ORDER BY m.rolling_4w_incidence DESC, m.case_count DESC
            """,
            (normalized_code, target_week),
        )
        path_rows = cur.fetchall()

        cur.execute(
            """
            SELECT
                a.region_code,
                r.name_en,
                r.name_fi,
                a.pathogen_code,
                a.iso_week,
                a.alert_type,
                a.severity,
                a.pct_change,
                a.message_en,
                a.message_fi,
                w.badge_en,
                w.badge_fi
            FROM analytics.early_warning_alerts a
            JOIN staging.regions r ON r.region_code = a.region_code
            LEFT JOIN analytics.weather_context w
                ON w.region_code = a.region_code
               AND w.week_start_date = a.week_start_date
            WHERE a.region_code = %s
              AND a.week_start_date = %s
            ORDER BY a.pct_change DESC
            """,
            (normalized_code, target_week),
        )
        alert_rows = cur.fetchall()

    region_item = RegionItem(
        region_code=reg_row[0],
        category=reg_row[1],
        name_fi=reg_row[2],
        name_en=reg_row[3],
        population=reg_row[4],
        population_year=reg_row[5],
    )
    popometer = row_to_meter_summary(meter_row[2:])

    weather = (
        WeatherContext(
            iso_week=wx_row[0],
            temp_avg_c=float(wx_row[1]),
            temp_min_c=float(wx_row[2]) if wx_row[2] is not None else None,
            rh_avg_pct=float(wx_row[3]) if wx_row[3] is not None else None,
            abs_humidity_g_m3=float(wx_row[4]) if wx_row[4] is not None else None,
            condition_key=wx_row[5],
            badge_en=wx_row[6],
            badge_fi=wx_row[7],
        )
        if wx_row is not None
        else None
    )

    top_pathogens = []
    for prow in path_rows:
        pinfo = PATHOGEN_CATALOG.get(prow[0])
        top_pathogens.append(
            RegionPathogenSnapshot(
                pathogen_code=prow[0],
                name_en=pinfo.name_en if pinfo else prow[0],
                name_fi=pinfo.name_fi if pinfo else prow[0],
                case_count=int(prow[1]),
                incidence_per_100k=float(prow[2]),
                rolling_4w_incidence=float(prow[3]),
                wow_change_pct=float(prow[4]) if prow[4] is not None else None,
                wastewater_rna=float(prow[5]) if prow[5] is not None else None,
                wastewater_wow_pct=float(prow[6]) if prow[6] is not None else None,
                wastewater_result=prow[7],
            )
        )

    alerts = [
        AlertItem(
            region_code=ar[0],
            region_name_en=ar[1],
            region_name_fi=ar[2],
            pathogen_code=ar[3],
            iso_week=ar[4],
            alert_type=ar[5],
            severity=ar[6],
            pct_change=float(ar[7]),
            message_en=ar[8],
            message_fi=ar[9],
            weather_badge_en=ar[10],
            weather_badge_fi=ar[11],
        )
        for ar in alert_rows
    ]

    return RegionDetailResponse(
        region=region_item,
        as_of_week=as_of_week,
        popometer=popometer,
        weather=weather,
        top_pathogens=top_pathogens,
        alerts=alerts,
    )
