"""Transparency endpoint powering 'Show the Math'."""

from __future__ import annotations

from fastapi import APIRouter

from src.analytics.popometer import (
    TIERS,
    W_CLINICAL,
    W_CLINICAL_FALLBACK,
    W_MOMENTUM,
    W_MOMENTUM_FALLBACK,
    W_WASTEWATER,
)
from src.api.schemas import MethodologyResponse

router = APIRouter(prefix="/methodology", tags=["Methodology"])


@router.get(
    "", response_model=MethodologyResponse, summary="Inspect PöpöMeter formulas and data sources"
)
def get_methodology() -> MethodologyResponse:
    """Return exact PöpöMeter weights, tier cutoffs, normalization formulas, and CC-BY-4.0 sources."""
    return MethodologyResponse(
        version="1.0.0-m3",
        evaluated_week_rule=(
            "Scores evaluate the latest complete ISO week (week_start_date <= CURRENT_DATE - 7 days) "
            "to prevent incomplete/partial-week reporting drops."
        ),
        weights_with_wastewater={
            "wastewater": W_WASTEWATER,
            "clinical": W_CLINICAL,
            "momentum": W_MOMENTUM,
        },
        weights_clinical_fallback={
            "wastewater": 0.0,
            "clinical": W_CLINICAL_FALLBACK,
            "momentum": W_MOMENTUM_FALLBACK,
        },
        tiers=[
            {
                "key": t.key,
                "min_score": t.min_score,
                "max_score": t.max_score,
                "label_en": t.label_en,
                "label_fi": t.label_fi,
                "description_en": t.description_en,
                "description_fi": t.description_fi,
                "color": t.color,
            }
            for t in TIERS
        ],
        formulas={
            "clinical_subscore": "clamp(0, 100, (rolling_4w_incidence / p95_clinical_pathogen) * 85)",
            "wastewater_subscore": "empirical_percentile_rank(wastewater_rna, historical_positive_values_for_pathogen) * 100 (0 when RNA = 0)",
            "momentum_subscore": "clamp(0, 100, 50 + clamp(activity_weighted_wow_pct, -50, 100) * 0.5)",
            "composite_with_wastewater": "clamp(0, 100, 0.45 * wastewater + 0.35 * clinical + 0.20 * momentum)",
            "composite_fallback": "clamp(0, 100, 0.65 * clinical + 0.35 * momentum)",
            "absolute_humidity_g_m3": "(6.112 * exp((17.67 * T) / (T + 243.5)) * RH * 2.1674) / (273.15 + T)",
        },
        weather_context_note=(
            "FMI temperature and humidity are presented strictly as seasonal environmental context "
            "(cold/dry winter air and indoor crowding correlate with respiratory spread; weather does not "
            "independently cause viral outbreaks) and are not weighted into the viral PöpöMeter score."
        ),
        sources=[
            {
                "name": "THL Sotkanet REST API (Regions & Population Indicator 127)",
                "url": "https://sotkanet.fi/rest/1.1/regions",
                "license": "CC-BY-4.0",
            },
            {
                "name": "THL Infectious Diseases Register (Sampo Weekly Cube)",
                "url": "https://sampo.thl.fi/pivot/prod/en/ttr/casesweek/fact_ttr_casesweek.json",
                "license": "CC-BY-4.0",
            },
            {
                "name": "THL Wastewater Surveillance Weekly Report",
                "url": "https://www.thl.fi/episeuranta/jatevesi/wastewater_weekly_report.html",
                "license": "CC-BY-4.0",
            },
            {
                "name": "Finnish Meteorological Institute (FMI) Open Data WFS",
                "url": "https://opendata.fmi.fi/wfs",
                "license": "CC-BY-4.0",
            },
        ],
    )
