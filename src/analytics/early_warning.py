"""Early-warning radar detecting wastewater lead-time spikes and clinical surges."""

from __future__ import annotations

import psycopg

from src.analytics.popometer import get_target_complete_week

WASTEWATER_SPIKE_PCT_THRESHOLD = 25.0
WASTEWATER_MIN_RNA_THRESHOLD = 500.0
CLINICAL_SURGE_PCT_THRESHOLD = 40.0
CLINICAL_MIN_CASES_THRESHOLD = 10

PATHOGEN_NAMES: dict[str, tuple[str, str]] = {
    "influenza_a": ("Influenza A", "Influenssa A"),
    "influenza_b": ("Influenza B", "Influenssa B"),
    "rsv": ("RSV", "RS-virus"),
    "sars_cov_2": ("SARS-CoV-2", "Koronavirus SARS-CoV-2"),
}


def build_wastewater_alert_messages(
    region_en: str,
    region_fi: str,
    pathogen_code: str,
    pct_change: float,
) -> tuple[str, str]:
    p_en, p_fi = PATHOGEN_NAMES.get(pathogen_code, (pathogen_code, pathogen_code))
    msg_en = (
        f"Heads up, {region_en}: {p_en} wastewater viral load jumped +{pct_change:.0f}% "
        "this week — clinical cases often follow in ~1–2 weeks."
    )
    msg_fi = (
        f"Huomio, {region_fi}: {p_fi} -virusmäärä jätevedessä nousi +{pct_change:.0f}% "
        "tällä viikolla — tartuntamäärät seuraavat usein 1–2 viikon viiveellä."
    )
    return msg_en, msg_fi


def build_clinical_alert_messages(
    region_en: str,
    region_fi: str,
    pathogen_code: str,
    pct_change: float,
    case_count: int,
) -> tuple[str, str]:
    p_en, p_fi = PATHOGEN_NAMES.get(pathogen_code, (pathogen_code, pathogen_code))
    msg_en = (
        f"Rising activity in {region_en}: confirmed {p_en} cases rose +{pct_change:.0f}% "
        f"week-over-week ({case_count} cases)."
    )
    msg_fi = (
        f"Nousussa alueella {region_fi}: todetut {p_fi} -tapaukset kasvoivat +{pct_change:.0f}% "
        f"edellisviikosta ({case_count} tapausta)."
    )
    return msg_en, msg_fi


def refresh_early_warning_alerts(conn: psycopg.Connection) -> int:
    """Evaluate wastewater lead-time spikes and clinical surges for the latest complete week."""
    target_week, target_iso_week = get_target_complete_week(conn)

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                m.region_code,
                r.name_en,
                r.name_fi,
                m.pathogen_code,
                m.case_count,
                m.wow_change_pct,
                m.wastewater_rna,
                m.wastewater_wow_pct
            FROM analytics.regional_weekly_metrics m
            JOIN staging.regions r ON r.region_code = m.region_code
            WHERE m.week_start_date = %s
            """,
            (target_week,),
        )
        rows = cur.fetchall()

    alerts_to_insert = []
    for region_code, name_en, name_fi, pathogen_code, cases, clin_wow, ww_rna, ww_wow in rows:
        if (
            ww_wow is not None
            and ww_rna is not None
            and float(ww_rna) >= WASTEWATER_MIN_RNA_THRESHOLD
            and float(ww_wow) >= WASTEWATER_SPIKE_PCT_THRESHOLD
        ):
            pct = float(ww_wow)
            severity = "high" if pct >= 60.0 else "moderate"
            msg_en, msg_fi = build_wastewater_alert_messages(name_en, name_fi, pathogen_code, pct)
            alerts_to_insert.append(
                (
                    region_code,
                    pathogen_code,
                    target_week,
                    target_iso_week,
                    "wastewater_lead_spike",
                    severity,
                    round(pct, 2),
                    msg_en,
                    msg_fi,
                )
            )

        if (
            clin_wow is not None
            and int(cases) >= CLINICAL_MIN_CASES_THRESHOLD
            and float(clin_wow) >= CLINICAL_SURGE_PCT_THRESHOLD
        ):
            pct = float(clin_wow)
            severity = "high" if pct >= 75.0 else "moderate"
            msg_en, msg_fi = build_clinical_alert_messages(
                name_en, name_fi, pathogen_code, pct, int(cases)
            )
            alerts_to_insert.append(
                (
                    region_code,
                    pathogen_code,
                    target_week,
                    target_iso_week,
                    "clinical_surge",
                    severity,
                    round(pct, 2),
                    msg_en,
                    msg_fi,
                )
            )

    with conn.cursor() as cur:
        cur.execute(
            "DELETE FROM analytics.early_warning_alerts WHERE week_start_date = %s", (target_week,)
        )
        if alerts_to_insert:
            cur.executemany(
                """
                INSERT INTO analytics.early_warning_alerts (
                    region_code,
                    pathogen_code,
                    week_start_date,
                    iso_week,
                    alert_type,
                    severity,
                    pct_change,
                    message_en,
                    message_fi,
                    updated_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                """,
                alerts_to_insert,
            )
    conn.commit()
    return len(alerts_to_insert)
