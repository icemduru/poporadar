"""Integration tests against PostgreSQL and FastAPI endpoints."""

from __future__ import annotations

from datetime import date, timedelta

import psycopg
import pytest
from fastapi.testclient import TestClient

from src.analytics.early_warning import refresh_early_warning_alerts
from src.analytics.popometer import refresh_popometer_scores
from src.analytics.quality_checks import run_quality_checks
from src.analytics.weather_context import refresh_weather_context
from src.api.main import app
from src.config import settings
from src.db.migrations import apply_migrations
from src.transforms.runner import refresh_analytics_weekly_metrics


def _seed_ci_database(conn: psycopg.Connection) -> None:
    """Seed minimal deterministic data only when running against an empty DB (e.g. GitHub Actions CI)."""
    today = date.today()
    # Two complete ISO Mondays (14 days ago and 7 days ago)
    monday_curr = today - timedelta(days=today.weekday() + 7)
    monday_prev = monday_curr - timedelta(days=7)
    y_curr, w_curr, _ = monday_curr.isocalendar()
    y_prev, w_prev, _ = monday_prev.isocalendar()

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO raw.sotkanet_regions (region_id, region_code, category, title_fi, title_en)
            VALUES
                (658, '358', 'MAA', 'Koko maa', 'Whole country'),
                (960, '90', 'HYVINVOINTIALUE', 'Helsingin kaupunki', 'City of Helsinki')
            ON CONFLICT DO NOTHING
            """
        )
        cur.execute(
            """
            INSERT INTO raw.sotkanet_population (region_id, year, population)
            VALUES (658, 2025, 5652881), (960, 2025, 694392)
            ON CONFLICT DO NOTHING
            """
        )
        cur.execute(
            """
            INSERT INTO raw.ref_wastewater_region_map (treatment_plant, location, region_code)
            VALUES ('Aggregated', 'Aggregated', 'FI'), ('Viikinmäki', 'Helsinki', '90')
            ON CONFLICT DO NOTHING
            """
        )
        for hva_code, label, iso_y, iso_w, cnt in [
            ("hva1", "All Wellbeing services counties", y_prev, w_prev, 20),
            ("hva1", "All Wellbeing services counties", y_curr, w_curr, 45),
            ("hva23", "City of Helsinki", y_prev, w_prev, 8),
            ("hva23", "City of Helsinki", y_curr, w_curr, 22),
        ]:
            cur.execute(
                """
                INSERT INTO raw.thl_clinical_cases (
                    hva_code, region_label_en, pathogen_code, pathogen_name_en,
                    iso_year, iso_week, iso_week_label, case_count
                )
                VALUES (%s, %s, 'influenza_a', 'Influenza A', %s, %s, %s, %s)
                ON CONFLICT DO NOTHING
                """,
                (hva_code, label, iso_y, iso_w, f"{iso_y}-W{iso_w:02d}", cnt),
            )
        for d, plant, loc, rna in [
            (monday_prev, "Aggregated", "Aggregated", 1000.0),
            (monday_curr, "Aggregated", "Aggregated", 2500.0),
            (monday_prev, "Viikinmäki", "Helsinki", 1200.0),
            (monday_curr, "Viikinmäki", "Helsinki", 2400.0),
        ]:
            cur.execute(
                """
                INSERT INTO raw.thl_wastewater (
                    sample_date, treatment_plant, location, residents, pathogen_code,
                    wastewater_result, normalized_rna_count
                )
                VALUES (%s, %s, %s, 910000, 'influenza_a', 'Detected', %s)
                ON CONFLICT DO NOTHING
                """,
                (d, plant, loc, rna),
            )
        for d in [monday_prev, monday_curr]:
            cur.execute(
                """
                INSERT INTO raw.fmi_weather_daily (
                    region_code, station_place, obs_date, temp_mean_c, temp_min_c, rh_mean_pct, sample_hours
                )
                VALUES ('90', 'Helsinki', %s, -2.5, -5.0, 84.0, 24)
                ON CONFLICT DO NOTHING
                """,
                (d,),
            )
        cur.execute(
            "INSERT INTO ops.pipeline_runs (status, finished_at, rows_summary) VALUES ('success', NOW(), '{}'::jsonb) RETURNING run_id"
        )
        run_id = int(cur.fetchone()[0])
    conn.commit()

    refresh_analytics_weekly_metrics(conn)
    refresh_popometer_scores(conn)
    refresh_early_warning_alerts(conn)
    refresh_weather_context(conn)
    run_quality_checks(conn, run_id=run_id)


@pytest.fixture(scope="session")
def api_client() -> TestClient:
    try:
        conn = psycopg.connect(settings.database_url)
    except psycopg.OperationalError as exc:
        pytest.skip(f"PostgreSQL unavailable for integration tests: {exc}")

    with conn:
        apply_migrations(conn)
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM raw.sotkanet_regions")
            if cur.fetchone()[0] == 0:
                _seed_ci_database(conn)

    return TestClient(app)


def test_root_and_docs(api_client: TestClient) -> None:
    assert api_client.get("/").status_code == 200
    assert api_client.get("/docs").status_code == 200
    assert api_client.get("/openapi.json").status_code == 200


def test_health_endpoint(api_client: TestClient) -> None:
    resp = api_client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["database"] == "connected"
    assert len(data["quality_checks"]) >= 5


def test_regions_meter_alerts_methodology(api_client: TestClient) -> None:
    regions_resp = api_client.get("/api/v1/regions")
    assert regions_resp.status_code == 200
    assert regions_resp.json()["count"] >= 2

    meter_resp = api_client.get("/api/v1/meter")
    assert meter_resp.status_code == 200
    meter_data = meter_resp.json()
    assert 0 <= meter_data["national"]["score"] <= 100

    detail_resp = api_client.get("/api/v1/regions/90")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["weather"] is not None

    trends_resp = api_client.get("/api/v1/pathogens/influenza_a/trends?region=FI&weeks=4")
    assert trends_resp.status_code == 200
    assert len(trends_resp.json()["series"]) >= 1

    alerts_resp = api_client.get("/api/v1/alerts")
    assert alerts_resp.status_code == 200

    meth_resp = api_client.get("/api/v1/methodology")
    assert meth_resp.status_code == 200
    assert len(meth_resp.json()["sources"]) == 4


def test_not_found_errors(api_client: TestClient) -> None:
    assert api_client.get("/api/v1/regions/NOPE").status_code == 404
    assert api_client.get("/api/v1/pathogens/unknown_bug/trends").status_code == 404
