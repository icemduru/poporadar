"""Pipeline health & data-quality endpoint."""

from __future__ import annotations

import psycopg
from fastapi import APIRouter, Depends

from src.api.dependencies import get_db
from src.api.schemas import HealthResponse, QualityCheckItem

router = APIRouter(prefix="/health", tags=["Health"])


@router.get(
    "", response_model=HealthResponse, summary="Check API, database, and ETL pipeline health"
)
def get_health(conn: psycopg.Connection = Depends(get_db)) -> HealthResponse:
    """Return DB status, last pipeline sync timestamp, row summary, and automated quality checks."""
    with conn.cursor() as cur:
        cur.execute("SELECT 1")
        cur.execute(
            """
            SELECT run_id, started_at, finished_at, status, rows_summary
            FROM ops.pipeline_runs
            ORDER BY run_id DESC
            LIMIT 1
            """
        )
        run_row = cur.fetchone()

        if run_row is not None:
            run_id, _started_at, finished_at, run_status, rows_summary = run_row
            cur.execute(
                """
                SELECT check_name, status, observed_value, details
                FROM ops.quality_checks
                WHERE run_id = %s
                ORDER BY check_id
                """,
                (run_id,),
            )
            check_rows = cur.fetchall()
            if not check_rows:
                cur.execute(
                    """
                    SELECT check_name, status, observed_value, details
                    FROM ops.quality_checks
                    ORDER BY check_id DESC
                    LIMIT 7
                    """
                )
                check_rows = cur.fetchall()
        else:
            finished_at = None
            run_status = "no_runs_yet"
            rows_summary = {}
            cur.execute(
                """
                SELECT check_name, status, observed_value, details
                FROM ops.quality_checks
                ORDER BY check_id DESC
                LIMIT 7
                """
            )
            check_rows = cur.fetchall()

    checks = [
        QualityCheckItem(
            check_name=r[0],
            status=r[1],
            observed_value=r[2],
            details=r[3],
        )
        for r in check_rows
    ]
    overall = (
        "ok" if run_status == "success" else ("degraded" if run_status == "warning" else run_status)
    )

    return HealthResponse(
        status=overall,
        database="connected",
        last_sync_at=finished_at,
        pipeline_status=run_status,
        rows_summary=rows_summary or {},
        quality_checks=checks,
    )
