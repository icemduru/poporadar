"""Strict Pydantic v2 schemas for raw ingested records."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class SotkanetRegionRecord(BaseModel):
    region_id: int
    region_code: str = Field(min_length=1)
    category: str = Field(min_length=1)
    title_fi: str = Field(min_length=1)
    title_en: str = Field(min_length=1)


class SotkanetPopulationRecord(BaseModel):
    region_id: int
    year: int = Field(ge=2000, le=2100)
    population: int = Field(gt=0)


class ThlClinicalCaseRecord(BaseModel):
    hva_code: str = Field(min_length=1)
    region_label_en: str = Field(min_length=1)
    pathogen_code: str = Field(min_length=1)
    pathogen_name_en: str = Field(min_length=1)
    iso_year: int = Field(ge=2018, le=2100)
    iso_week: int = Field(ge=1, le=53)
    iso_week_label: str = Field(min_length=1)
    case_count: int = Field(ge=0)


class ThlWastewaterRecord(BaseModel):
    sample_date: date
    treatment_plant: str = Field(min_length=1)
    location: str | None = None
    residents: int | None = Field(default=None, ge=0)
    inflow: float | None = Field(default=None, ge=0)
    method: str | None = None
    uncertainties: str | None = None
    pathogen_code: str = Field(min_length=1)
    wastewater_result: str | None = None
    normalized_rna_count: float | None = Field(default=None, ge=0)


class FmiWeatherDailyRecord(BaseModel):
    region_code: str = Field(min_length=1)
    station_place: str = Field(min_length=1)
    obs_date: date
    temp_mean_c: float | None = None
    temp_min_c: float | None = None
    rh_mean_pct: float | None = Field(default=None, ge=0, le=100)
    sample_hours: int = Field(gt=0)
