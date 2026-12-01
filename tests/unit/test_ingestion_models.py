"""Unit tests for Pydantic schemas and offline fixture parsing (zero network calls)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.ingestion.fmi_weather import parse_fmi_hourly_xml
from src.ingestion.models import (
    FmiWeatherDailyRecord,
    SotkanetPopulationRecord,
    ThlClinicalCaseRecord,
)
from src.ingestion.thl_sampo import unpack_casesweek_slice
from src.ingestion.thl_wastewater import parse_wastewater_html

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_pydantic_rejects_invalid_population_and_week() -> None:
    with pytest.raises(ValidationError):
        SotkanetPopulationRecord(region_id=1, year=2025, population=0)

    with pytest.raises(ValidationError):
        ThlClinicalCaseRecord(
            hva_code="hva2",
            region_label_en="East Uusimaa",
            pathogen_code="influenza_a",
            pathogen_name_en="Influenza A",
            iso_year=2026,
            iso_week=55,
            iso_week_label="2026-W55",
            case_count=10,
        )

    with pytest.raises(ValidationError):
        FmiWeatherDailyRecord(
            region_code="90",
            station_place="Helsinki",
            obs_date=date(2026, 11, 28),
            temp_mean_c=-1.0,
            temp_min_c=-3.0,
            rh_mean_pct=120.0,
            sample_hours=24,
        )


def test_parse_fmi_hourly_xml_fixture() -> None:
    xml_bytes = (FIXTURES / "fmi_weather_sample.xml").read_bytes()
    records = parse_fmi_hourly_xml(xml_bytes, region_code="90", place="Helsinki")

    assert len(records) >= 3
    for rec in records:
        assert rec.region_code == "90"
        assert rec.station_place == "Helsinki"
        assert rec.sample_hours > 0
        assert rec.temp_mean_c is not None
        assert rec.rh_mean_pct is not None
        assert 0.0 <= rec.rh_mean_pct <= 100.0


def test_unpack_thl_casesweek_fixture() -> None:
    fixture = json.loads((FIXTURES / "thl_ttr_cases_sample.json").read_text(encoding="utf-8"))
    hva_sid_to_code = {str(h["sid"]): h["code"] for h in fixture["hvas"]}
    hva_sid_to_code["841988"] = "hva1"
    week_sid_to_code = {str(w["sid"]): w["code"] for w in fixture["latest_weeks"]}

    records = unpack_casesweek_slice(
        dataset=fixture["sample_slice"],
        pathogen_code="influenza_a",
        pathogen_name_en="Influenza A",
        hva_sid_to_code=hva_sid_to_code,
        week_sid_to_code=week_sid_to_code,
    )

    assert len(records) == 24 * 4
    assert all(r.case_count >= 0 for r in records)
    assert any(r.hva_code == "hva23" for r in records)


def test_parse_wastewater_html_handles_column_major_table() -> None:
    payload = {
        "x": {
            "container": "<table><thead><tr><th>Date of sample</th></tr></thead></table>",
            "data": [
                ["2026-11-23", "2026-11-23", "2026-11-23"],
                ["Viikinmäki", "Viikinmäki", "Aggregated"],
                ["Helsinki", "Helsinki", "Aggregated"],
                [910000, 910000, None],
                [403535, 403535, None],
                ["dPCR A", "dPCR A", "dPCR A"],
                [None, None, None],
                ["SARS-CoV-2", "Influenza A", "Unknown Virus"],
                ["Detected", "Detected (low volume)", None],
                [50834, None, 100],
            ],
        }
    }
    html = (
        f'<html><script type="application/json" data-for="w1">{json.dumps(payload)}</script></html>'
    )
    records = parse_wastewater_html(html)

    assert len(records) == 2
    assert records[0].pathogen_code == "sars_cov_2"
    assert records[0].normalized_rna_count == 50834.0
    assert records[1].pathogen_code == "influenza_a"
    assert records[1].normalized_rna_count is None
