"""Endpoints for national and regional PöpöMeter (0-100) scores."""

from __future__ import annotations

import psycopg
from fastapi import APIRouter, Depends, HTTPException

from src.analytics.popometer import TIERS
from src.api.dependencies import get_db
from src.api.schemas import MeterResponse, PopoMeterComponents, RegionMeterSummary

router = APIRouter(prefix="/meter", tags=["PöpöMeter"])

TIER_MAP = {t.key: t for t in TIERS}


def row_to_meter_summary(row: tuple) -> RegionMeterSummary:
    (
        region_code,
        name_en,
        name_fi,
        score,
        tier_key,
        ww_comp,
        clin_comp,
        mom_comp,
        has_ww,
        dom_pathogen,
        details_json,
    ) = row
    tier = TIER_MAP[tier_key]
    return RegionMeterSummary(
        region_code=region_code,
        name_en=name_en,
        name_fi=name_fi,
        score=int(score),
        tier=tier.key,
        label_en=tier.label_en,
        label_fi=tier.label_fi,
        description_en=tier.description_en,
        description_fi=tier.description_fi,
        color=tier.color,
        dominant_pathogen=dom_pathogen,
        components=PopoMeterComponents(
            wastewater_score=float(ww_comp) if ww_comp is not None else None,
            clinical_score=float(clin_comp),
            momentum_score=float(mom_comp),
            has_wastewater_data=bool(has_ww),
        ),
        details=details_json or {},
    )


@router.get(
    "", response_model=MeterResponse, summary="Get latest national and regional PöpöMeter scores"
)
def get_meter(conn: psycopg.Connection = Depends(get_db)) -> MeterResponse:
    """Return latest complete-week PöpöMeter (0-100) for all regions and national `FI`."""
    with conn.cursor() as cur:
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
            WHERE p.week_start_date = (SELECT MAX(week_start_date) FROM analytics.popometer_scores)
            ORDER BY CASE WHEN p.region_code = 'FI' THEN 0 ELSE 1 END, p.region_code
            """
        )
        rows = cur.fetchall()

    if not rows:
        raise HTTPException(status_code=503, detail="PöpöMeter scores not yet computed")

    week_start_date = rows[0][0]
    as_of_week = rows[0][1]
    summaries = [row_to_meter_summary(r[2:]) for r in rows]

    national = next((s for s in summaries if s.region_code == "FI"), summaries[0])
    regional = [s for s in summaries if s.region_code != "FI"]

    return MeterResponse(
        as_of_week=as_of_week,
        week_start_date=week_start_date,
        national=national,
        regions=regional,
    )
