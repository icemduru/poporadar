"""Automated data-quality checks recorded in ops.quality_checks."""

from __future__ import annotations

import psycopg


def run_quality_checks(
    conn: psycopg.Connection,
    run_id: int | None = None,
) -> tuple[str, list[dict[str, str]]]:
    """Run core warehouse assertions, persist them to ops.quality_checks, and return overall status."""
    checks: list[dict[str, str]] = []

    with conn.cursor() as cur:
        # 1. Sotkanet canonical region count == 24 (FI + 23 areas)
        cur.execute("SELECT COUNT(*) FROM staging.regions")
        reg_count = int(cur.fetchone()[0])
        checks.append(
            {
                "check_name": "sotkanet_regions_count",
                "status": "pass" if reg_count == 24 else "fail",
                "observed_value": str(reg_count),
                "details": "Expected 24 canonical regions (FI + 23 counties/areas)",
            }
        )

        # 2. Clinical analytics rows > 0
        cur.execute("SELECT COUNT(*) FROM analytics.regional_weekly_metrics")
        clin_count = int(cur.fetchone()[0])
        checks.append(
            {
                "check_name": "clinical_rows_non_empty",
                "status": "pass" if clin_count > 0 else "fail",
                "observed_value": str(clin_count),
                "details": "analytics.regional_weekly_metrics row count",
            }
        )

        # 3. Clinical freshness (within 21 days of CURRENT_DATE)
        cur.execute("SELECT MAX(week_start_date) FROM analytics.regional_weekly_metrics")
        latest_week = cur.fetchone()[0]
        if latest_week is None:
            fresh_status, fresh_obs = "fail", "none"
        else:
            cur.execute("SELECT (CURRENT_DATE - %s::date)", (latest_week,))
            age_days = int(cur.fetchone()[0])
            fresh_status = "pass" if age_days <= 21 else "warn"
            fresh_obs = f"{latest_week} ({age_days}d ago)"
        checks.append(
            {
                "check_name": "clinical_freshness_days",
                "status": fresh_status,
                "observed_value": fresh_obs,
                "details": "Latest clinical week should be within 21 days",
            }
        )

        # 4. Wastewater rows > 0
        cur.execute("SELECT COUNT(*) FROM raw.thl_wastewater")
        ww_count = int(cur.fetchone()[0])
        checks.append(
            {
                "check_name": "wastewater_rows_non_empty",
                "status": "pass" if ww_count > 0 else "fail",
                "observed_value": str(ww_count),
                "details": "raw.thl_wastewater row count",
            }
        )

        # 5. Weather context coverage on latest evaluated week
        cur.execute(
            """
            SELECT COUNT(*)
            FROM analytics.weather_context
            WHERE week_start_date = (SELECT MAX(week_start_date) FROM analytics.weather_context)
            """
        )
        wx_count = int(cur.fetchone()[0])
        checks.append(
            {
                "check_name": "weather_context_regions",
                "status": "pass" if wx_count == 24 else ("warn" if wx_count > 0 else "fail"),
                "observed_value": str(wx_count),
                "details": "Expected 24 regions with FMI weather context",
            }
        )

        # 6. PöpöMeter bounds 0..100 and 24 regions scored
        cur.execute(
            """
            SELECT
                COUNT(*) FILTER (
                    WHERE week_start_date = (SELECT MAX(week_start_date) FROM analytics.popometer_scores)
                ) AS latest_cnt,
                COUNT(*) FILTER (WHERE score < 0 OR score > 100) AS out_of_bounds
            FROM analytics.popometer_scores
            """
        )
        pm_latest, pm_bad = cur.fetchone()
        pm_ok = int(pm_latest) == 24 and int(pm_bad) == 0
        checks.append(
            {
                "check_name": "popometer_bounds_0_100",
                "status": "pass" if pm_ok else "fail",
                "observed_value": f"scored={pm_latest}, out_of_bounds={pm_bad}",
                "details": "All 24 regions must have scores strictly within [0, 100]",
            }
        )

        # 7. No negative clinical case counts
        cur.execute("SELECT COUNT(*) FROM analytics.regional_weekly_metrics WHERE case_count < 0")
        neg_count = int(cur.fetchone()[0])
        checks.append(
            {
                "check_name": "no_negative_cases",
                "status": "pass" if neg_count == 0 else "fail",
                "observed_value": str(neg_count),
                "details": "Negative case counts indicate upstream parsing error",
            }
        )

        cur.executemany(
            """
            INSERT INTO ops.quality_checks (run_id, check_name, status, observed_value, details)
            VALUES (%s, %s, %s, %s, %s)
            """,
            [
                (run_id, c["check_name"], c["status"], c["observed_value"], c["details"])
                for c in checks
            ],
        )
    conn.commit()

    statuses = {c["status"] for c in checks}
    if "fail" in statuses:
        overall = "failed"
    elif "warn" in statuses:
        overall = "warning"
    else:
        overall = "success"
    return overall, checks
