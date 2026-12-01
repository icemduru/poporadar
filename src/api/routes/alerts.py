"""Endpoints for active early-warning alerts."""

from __future__ import annotations

import psycopg
from fastapi import APIRouter, Depends, Query

from src.api.dependencies import get_db
from src.api.schemas import AlertItem, AlertsResponse

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=AlertsResponse, summary="List active early-warning alerts")
def list_alerts(
    region: str | None = Query(
        default=None, description="Optional region code filter (e.g., 'FI', '90')"
    ),
    conn: psycopg.Connection = Depends(get_db),
) -> AlertsResponse:
    """Return active wastewater lead-time spikes and clinical surges paired with FMI weather context."""
    with conn.cursor() as cur:
        cur.execute("SELECT MAX(week_start_date) FROM analytics.popometer_scores")
        latest_week = cur.fetchone()[0]
        if latest_week is None:
            return AlertsResponse(count=0, as_of_week=None, alerts=[])

        params: list = [latest_week]
        region_filter_sql = ""
        if region:
            region_code = region.upper() if region.upper() == "FI" else region
            region_filter_sql = "AND a.region_code = %s"
            params.append(region_code)

        cur.execute(
            f"""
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
            WHERE a.week_start_date = %s
            {region_filter_sql}
            ORDER BY
                CASE WHEN a.alert_type = 'wastewater_lead_spike' THEN 0 ELSE 1 END,
                a.pct_change DESC
            """,
            params,
        )
        rows = cur.fetchall()

    items = [
        AlertItem(
            region_code=r[0],
            region_name_en=r[1],
            region_name_fi=r[2],
            pathogen_code=r[3],
            iso_week=r[4],
            alert_type=r[5],
            severity=r[6],
            pct_change=float(r[7]),
            message_en=r[8],
            message_fi=r[9],
            weather_badge_en=r[10],
            weather_badge_fi=r[11],
        )
        for r in rows
    ]
    as_of = items[0].iso_week if items else None
    return AlertsResponse(count=len(items), as_of_week=as_of, alerts=items)
