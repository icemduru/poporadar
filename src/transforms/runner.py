"""Execute layered SQL transforms from staging into analytics tables."""

from __future__ import annotations

import psycopg

WEEKLY_METRICS_UPSERT_SQL = """
WITH merged AS (
    SELECT
        c.region_code,
        c.pathogen_code,
        c.week_start_date,
        c.iso_year,
        c.iso_week,
        c.case_count,
        c.population,
        c.incidence_per_100k,
        w.wastewater_rna,
        w.wastewater_result,
        wx.temp_avg_c,
        wx.rh_avg_pct
    FROM staging.clinical_weekly c
    LEFT JOIN staging.wastewater_weekly w
        ON w.region_code = c.region_code
       AND w.pathogen_code = c.pathogen_code
       AND w.week_start_date = c.week_start_date
    LEFT JOIN staging.weather_weekly wx
        ON wx.region_code = c.region_code
       AND wx.week_start_date = c.week_start_date
),
windowed AS (
    SELECT
        region_code,
        pathogen_code,
        week_start_date,
        iso_year,
        iso_week,
        case_count,
        population,
        incidence_per_100k,
        ROUND(
            AVG(incidence_per_100k) OVER (
                PARTITION BY region_code, pathogen_code
                ORDER BY week_start_date
                ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
            ),
            2
        ) AS rolling_4w_incidence,
        LAG(incidence_per_100k) OVER (
            PARTITION BY region_code, pathogen_code
            ORDER BY week_start_date
        ) AS prev_incidence,
        wastewater_rna,
        LAG(wastewater_rna) OVER (
            PARTITION BY region_code, pathogen_code
            ORDER BY week_start_date
        ) AS prev_wastewater_rna,
        wastewater_result,
        temp_avg_c,
        rh_avg_pct
    FROM merged
)
INSERT INTO analytics.regional_weekly_metrics (
    region_code,
    pathogen_code,
    week_start_date,
    iso_year,
    iso_week,
    case_count,
    population,
    incidence_per_100k,
    rolling_4w_incidence,
    wow_change_pct,
    wastewater_rna,
    wastewater_wow_pct,
    wastewater_result,
    temp_avg_c,
    rh_avg_pct,
    updated_at
)
SELECT
    region_code,
    pathogen_code,
    week_start_date,
    iso_year,
    iso_week,
    case_count,
    population,
    incidence_per_100k,
    rolling_4w_incidence,
    CASE
        WHEN prev_incidence IS NOT NULL AND prev_incidence > 0
            THEN ROUND(((incidence_per_100k - prev_incidence) / prev_incidence) * 100, 2)
        ELSE NULL
    END AS wow_change_pct,
    wastewater_rna,
    CASE
        WHEN wastewater_rna IS NOT NULL
         AND prev_wastewater_rna IS NOT NULL
         AND prev_wastewater_rna > 0
            THEN ROUND(((wastewater_rna - prev_wastewater_rna) / prev_wastewater_rna) * 100, 2)
        ELSE NULL
    END AS wastewater_wow_pct,
    wastewater_result,
    temp_avg_c,
    rh_avg_pct,
    NOW()
FROM windowed
ON CONFLICT (region_code, pathogen_code, week_start_date) DO UPDATE SET
    iso_year = EXCLUDED.iso_year,
    iso_week = EXCLUDED.iso_week,
    case_count = EXCLUDED.case_count,
    population = EXCLUDED.population,
    incidence_per_100k = EXCLUDED.incidence_per_100k,
    rolling_4w_incidence = EXCLUDED.rolling_4w_incidence,
    wow_change_pct = EXCLUDED.wow_change_pct,
    wastewater_rna = EXCLUDED.wastewater_rna,
    wastewater_wow_pct = EXCLUDED.wastewater_wow_pct,
    wastewater_result = EXCLUDED.wastewater_result,
    temp_avg_c = EXCLUDED.temp_avg_c,
    rh_avg_pct = EXCLUDED.rh_avg_pct,
    updated_at = NOW();
"""


def refresh_analytics_weekly_metrics(conn: psycopg.Connection) -> int:
    """Recompute analytics.regional_weekly_metrics joining clinical, wastewater, and weather."""
    with conn.cursor() as cur:
        cur.execute(WEEKLY_METRICS_UPSERT_SQL)
        row_count = cur.rowcount
    conn.commit()
    return row_count


refresh_analytics_clinical = refresh_analytics_weekly_metrics
