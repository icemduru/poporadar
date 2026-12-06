"""Transparent PöpöMeter (0-100) scoring engine and tier classifier."""

from __future__ import annotations

import json
from bisect import bisect_right
from dataclasses import dataclass
from datetime import date

import psycopg

W_WASTEWATER = 0.45
W_CLINICAL = 0.35
W_MOMENTUM = 0.20

W_CLINICAL_FALLBACK = 0.65
W_MOMENTUM_FALLBACK = 0.35


@dataclass(frozen=True)
class TierDefinition:
    key: str
    min_score: int
    max_score: int
    label_en: str
    label_fi: str
    description_en: str
    description_fi: str
    color: str


TIERS: tuple[TierDefinition, ...] = (
    TierDefinition(
        key="all_clear",
        min_score=0,
        max_score=25,
        label_en="Low Activity",
        label_fi="Matala",
        description_en="Normal baseline; enjoy the fresh air.",
        description_fi="Perustaso; nauti raittiista ilmasta.",
        color="green",
    ),
    TierDefinition(
        key="sniffle_watch",
        min_score=26,
        max_score=50,
        label_en="Moderate",
        label_fi="Kohtalainen",
        description_en="Mild seasonal uptick starting.",
        description_fi="Lievää kausinousua havaittavissa.",
        color="yellow",
    ),
    TierDefinition(
        key="tea_wool_socks",
        min_score=51,
        max_score=75,
        label_en="Elevated",
        label_fi="Kohonnut",
        description_en="Viruses are circulating — wash hands and take care.",
        description_fi="Viruksia kiertää tavallista enemmän — pese kädet ja pidä huolta.",
        color="orange",
    ),
    TierDefinition(
        key="peak_wave",
        min_score=76,
        max_score=100,
        label_en="High Activity",
        label_fi="Korkea",
        description_en="Widespread circulation across the region; extra caution advised.",
        description_fi="Laaja levinneisyys alueella; noudata erityistä varovaisuutta.",
        color="red",
    ),
)


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def classify_tier(score: int) -> TierDefinition:
    clamped = int(clamp(score, 0, 100))
    for tier in TIERS:
        if tier.min_score <= clamped <= tier.max_score:
            return tier
    return TIERS[-1]


def compute_popometer_score(
    clinical_score: float,
    momentum_score: float,
    wastewater_score: float | None = None,
) -> tuple[int, TierDefinition, bool]:
    """Compute bounded 0-100 PöpöMeter score with transparent wastewater fallback."""
    c = clamp(clinical_score)
    m = clamp(momentum_score)
    if wastewater_score is not None:
        w = clamp(wastewater_score)
        raw_score = W_WASTEWATER * w + W_CLINICAL * c + W_MOMENTUM * m
        has_ww = True
    else:
        raw_score = W_CLINICAL_FALLBACK * c + W_MOMENTUM_FALLBACK * m
        has_ww = False

    final_score = int(round(clamp(raw_score, 0.0, 100.0)))
    return final_score, classify_tier(final_score), has_ww


def get_target_complete_week(conn: psycopg.Connection) -> tuple[date, str]:
    """Select latest complete ISO week (at least 7 days old) to avoid partial-week distortion."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                week_start_date,
                iso_year || '-W' || LPAD(iso_week::text, 2, '0') AS iso_week
            FROM analytics.regional_weekly_metrics
            WHERE week_start_date <= (CURRENT_DATE - INTERVAL '7 days')
            ORDER BY week_start_date DESC
            LIMIT 1
            """
        )
        row = cur.fetchone()
        if row is None:
            cur.execute(
                """
                SELECT
                    week_start_date,
                    iso_year || '-W' || LPAD(iso_week::text, 2, '0') AS iso_week
                FROM analytics.regional_weekly_metrics
                ORDER BY week_start_date DESC
                LIMIT 1
                """
            )
            row = cur.fetchone()
    if row is None:
        raise RuntimeError("analytics.regional_weekly_metrics is empty")
    return row[0], row[1]


def empirical_percentile_score(value: float, sorted_positive_history: list[float]) -> float:
    """Rank value (0-100) against historical positive measurements for the same pathogen."""
    if value <= 0.0 or not sorted_positive_history:
        return 0.0
    rank = bisect_right(sorted_positive_history, value)
    return clamp((rank / len(sorted_positive_history)) * 100.0)


def _blend_top_scores(scores: list[float]) -> float:
    if not scores:
        return 0.0
    ordered = sorted(scores, reverse=True)
    if len(ordered) == 1:
        return ordered[0]
    top2_avg = (ordered[0] + ordered[1]) / 2.0
    return 0.65 * ordered[0] + 0.35 * top2_avg


def refresh_popometer_scores(conn: psycopg.Connection) -> int:
    """Compute and upsert PöpöMeter (0-100) scores for all regions on the latest complete week."""
    target_week, target_iso_week = get_target_complete_week(conn)

    with conn.cursor() as cur:
        # 1. Per-pathogen 95th-percentile clinical baseline + positive wastewater distributions
        cur.execute(
            """
            SELECT
                pathogen_code,
                GREATEST(
                    COALESCE(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY rolling_4w_incidence), 1.0),
                    1.0
                ) AS p95_clinical
            FROM analytics.regional_weekly_metrics
            GROUP BY pathogen_code
            """
        )
        clinical_baselines = {row[0]: float(row[1]) for row in cur.fetchall()}

        cur.execute(
            """
            SELECT
                pathogen_code,
                ARRAY_AGG(wastewater_rna::float8 ORDER BY wastewater_rna) AS sorted_vals
            FROM analytics.regional_weekly_metrics
            WHERE wastewater_rna IS NOT NULL AND wastewater_rna > 0
            GROUP BY pathogen_code
            """
        )
        ww_history: dict[str, list[float]] = {row[0]: list(row[1]) for row in cur.fetchall()}

        # 2. Fetch target week metrics for every region + latest wastewater within 14 days if sampled bi-weekly
        cur.execute(
            """
            WITH latest_ww AS (
                SELECT DISTINCT ON (region_code, pathogen_code)
                    region_code,
                    pathogen_code,
                    wastewater_rna,
                    wastewater_wow_pct,
                    week_start_date AS ww_week_start_date
                FROM analytics.regional_weekly_metrics
                WHERE week_start_date BETWEEN (%s::date - INTERVAL '14 days') AND %s::date
                  AND wastewater_rna IS NOT NULL
                ORDER BY region_code, pathogen_code, week_start_date DESC
            )
            SELECT
                m.region_code,
                m.pathogen_code,
                m.case_count,
                m.incidence_per_100k,
                m.rolling_4w_incidence,
                m.wow_change_pct,
                COALESCE(m.wastewater_rna, lw.wastewater_rna) AS eff_ww_rna,
                COALESCE(m.wastewater_wow_pct, lw.wastewater_wow_pct) AS eff_ww_wow
            FROM analytics.regional_weekly_metrics m
            LEFT JOIN latest_ww lw
                ON lw.region_code = m.region_code
               AND lw.pathogen_code = m.pathogen_code
            WHERE m.week_start_date = %s
            ORDER BY m.region_code, m.pathogen_code
            """,
            (target_week, target_week, target_week),
        )
        rows = cur.fetchall()

    by_region: dict[str, list[dict]] = {}
    for reg, path, cases, inc, roll4, clin_wow, ww_rna, ww_wow in rows:
        p95_clin = clinical_baselines.get(path, 1.0)
        roll4_f = float(roll4)
        clin_s = clamp((roll4_f / p95_clin) * 85.0)

        ww_s: float | None = None
        if ww_rna is not None:
            ww_s = empirical_percentile_score(float(ww_rna), ww_history.get(path, []))

        # Dampen momentum when absolute incidence is tiny to prevent low-count percentage spikes
        activity_weight = min(1.0, roll4_f / 2.0)
        eff_clin_wow = float(clin_wow) * activity_weight if clin_wow is not None else 0.0
        eff_ww_wow = (
            float(ww_wow) if (ww_wow is not None and ww_rna and float(ww_rna) > 0) else None
        )
        combined_wow = (
            0.55 * eff_ww_wow + 0.45 * eff_clin_wow if eff_ww_wow is not None else eff_clin_wow
        )
        mom_s = clamp(50.0 + clamp(combined_wow, -50.0, 100.0) * 0.5)
        combined_sub, _, _ = compute_popometer_score(clin_s, mom_s, ww_s)

        by_region.setdefault(reg, []).append(
            {
                "pathogen_code": path,
                "case_count": int(cases),
                "incidence_per_100k": float(inc),
                "rolling_4w_incidence": roll4_f,
                "clinical_wow_pct": float(clin_wow) if clin_wow is not None else None,
                "wastewater_rna": float(ww_rna) if ww_rna is not None else None,
                "wastewater_wow_pct": float(ww_wow) if ww_wow is not None else None,
                "clinical_subscore": round(clin_s, 2),
                "wastewater_subscore": round(ww_s, 2) if ww_s is not None else None,
                "momentum_subscore": round(mom_s, 2),
                "combined_subscore": combined_sub,
            }
        )

    upsert_rows = []
    for region_code, items in by_region.items():
        clin_comp = round(_blend_top_scores([i["clinical_subscore"] for i in items]), 2)
        ww_scores = [
            i["wastewater_subscore"] for i in items if i["wastewater_subscore"] is not None
        ]
        ww_comp = round(_blend_top_scores(ww_scores), 2) if ww_scores else None
        mom_comp = round(_blend_top_scores([i["momentum_subscore"] for i in items]), 2)

        final_score, tier, has_ww = compute_popometer_score(clin_comp, mom_comp, ww_comp)

        dominant_item = max(
            items,
            key=lambda i: (i["combined_subscore"], i["incidence_per_100k"]),
        )
        details = {
            "weights": (
                {"wastewater": W_WASTEWATER, "clinical": W_CLINICAL, "momentum": W_MOMENTUM}
                if has_ww
                else {
                    "wastewater": 0.0,
                    "clinical": W_CLINICAL_FALLBACK,
                    "momentum": W_MOMENTUM_FALLBACK,
                }
            ),
            "pathogen_breakdown": items,
        }
        upsert_rows.append(
            (
                region_code,
                target_week,
                target_iso_week,
                final_score,
                tier.key,
                ww_comp,
                clin_comp,
                mom_comp,
                has_ww,
                dominant_item["pathogen_code"],
                json.dumps(details),
            )
        )

    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO analytics.popometer_scores (
                region_code,
                week_start_date,
                iso_week,
                score,
                tier,
                wastewater_component,
                clinical_component,
                momentum_component,
                has_wastewater_data,
                dominant_pathogen,
                details_json,
                updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, NOW())
            ON CONFLICT (region_code, week_start_date) DO UPDATE SET
                iso_week = EXCLUDED.iso_week,
                score = EXCLUDED.score,
                tier = EXCLUDED.tier,
                wastewater_component = EXCLUDED.wastewater_component,
                clinical_component = EXCLUDED.clinical_component,
                momentum_component = EXCLUDED.momentum_component,
                has_wastewater_data = EXCLUDED.has_wastewater_data,
                dominant_pathogen = EXCLUDED.dominant_pathogen,
                details_json = EXCLUDED.details_json,
                updated_at = NOW()
            """,
            upsert_rows,
        )
    conn.commit()
    return len(upsert_rows)
