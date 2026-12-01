"""Command-line interface for initializing the database and running the ETL pipeline."""

from __future__ import annotations

import argparse
import json

import httpx

from src.analytics.early_warning import refresh_early_warning_alerts
from src.analytics.popometer import refresh_popometer_scores
from src.analytics.quality_checks import run_quality_checks
from src.analytics.weather_context import refresh_weather_context
from src.config import settings
from src.db.connection import get_connection
from src.db.migrations import apply_migrations
from src.ingestion.fmi_weather import ingest_fmi_weather
from src.ingestion.sotkanet import ingest_sotkanet
from src.ingestion.thl_sampo import ingest_thl_clinical
from src.ingestion.thl_wastewater import ingest_thl_wastewater
from src.transforms.runner import refresh_analytics_weekly_metrics


def cmd_init_db() -> None:
    with get_connection() as conn:
        applied = apply_migrations(conn)
    print(f"Applied SQL migrations: {', '.join(applied)}")


def cmd_run_etl() -> None:
    headers = {"User-Agent": settings.http_user_agent}
    with (
        httpx.Client(
            headers=headers,
            timeout=settings.http_timeout_seconds,
            follow_redirects=True,
        ) as client,
        get_connection() as conn,
    ):
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO ops.pipeline_runs (status) VALUES ('running') RETURNING run_id"
            )
            run_id = int(cur.fetchone()[0])
        conn.commit()

        try:
            regions_n, pops_n = ingest_sotkanet(conn, client)
            clinical_n = ingest_thl_clinical(conn, client)
            wastewater_n = ingest_thl_wastewater(conn, client)
            weather_n = ingest_fmi_weather(conn, client)
            analytics_n = refresh_analytics_weekly_metrics(conn)
            popometer_n = refresh_popometer_scores(conn)
            alerts_n = refresh_early_warning_alerts(conn)
            wx_ctx_n = refresh_weather_context(conn)

            summary = {
                "sotkanet_regions": regions_n,
                "sotkanet_pop": pops_n,
                "thl_clinical": clinical_n,
                "thl_wastewater": wastewater_n,
                "fmi_weather_daily": weather_n,
                "analytics_weekly": analytics_n,
                "popometer_scores": popometer_n,
                "alerts": alerts_n,
                "weather_context": wx_ctx_n,
            }
            overall_status, checks = run_quality_checks(conn, run_id=run_id)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE ops.pipeline_runs
                    SET finished_at = NOW(), status = %s, rows_summary = %s::jsonb
                    WHERE run_id = %s
                    """,
                    (overall_status, json.dumps(summary), run_id),
                )
            conn.commit()
        except Exception as exc:
            conn.rollback()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE ops.pipeline_runs
                    SET finished_at = NOW(), status = 'failed', error_message = %s
                    WHERE run_id = %s
                    """,
                    (str(exc), run_id),
                )
            conn.commit()
            raise

    print(
        f"ETL complete (run_id={run_id}, status={overall_status}, checks={len(checks)}) | "
        f"sotkanet_regions={regions_n}, sotkanet_pop={pops_n}, thl_clinical={clinical_n}, "
        f"thl_wastewater={wastewater_n}, fmi_weather_daily={weather_n}, "
        f"analytics_weekly={analytics_n}, popometer_scores={popometer_n}, "
        f"alerts={alerts_n}, weather_context={wx_ctx_n}"
    )


def cmd_check_quality() -> None:
    with get_connection() as conn:
        overall, checks = run_quality_checks(conn, run_id=None)
    print(f"Quality Check Status: {overall.upper()}")
    for c in checks:
        print(f"  [{c['status'].upper():4s}] {c['check_name']:28s} | {c['observed_value']}")
    if overall == "failed":
        raise SystemExit(1)


def cmd_inspect() -> None:
    with get_connection() as conn, conn.cursor() as cur:
        tables = [
            "raw.sotkanet_regions",
            "raw.sotkanet_population",
            "raw.thl_clinical_cases",
            "raw.ref_wastewater_region_map",
            "raw.thl_wastewater",
            "raw.fmi_weather_daily",
            "staging.regions",
            "staging.clinical_weekly",
            "staging.wastewater_weekly",
            "staging.weather_weekly",
            "analytics.regional_weekly_metrics",
            "analytics.popometer_scores",
            "analytics.early_warning_alerts",
            "analytics.weather_context",
            "ops.pipeline_runs",
            "ops.quality_checks",
        ]
        print("=== Table / View Row Counts ===")
        for tbl in tables:
            cur.execute(f"SELECT COUNT(*) FROM {tbl}")
            cnt = cur.fetchone()[0]
            print(f"  {tbl:36s} {cnt:,}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="poporadar-cli", description="PöpöRadar ETL & DB CLI")
    parser.add_argument("command", choices=["init-db", "run-etl", "check-quality", "inspect"])
    args = parser.parse_args()

    if args.command == "init-db":
        cmd_init_db()
    elif args.command == "run-etl":
        cmd_run_etl()
    elif args.command == "check-quality":
        cmd_check_quality()
    elif args.command == "inspect":
        cmd_inspect()


if __name__ == "__main__":
    main()
