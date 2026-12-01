"""Pydantic v2 response schemas defining the public OpenAPI contract."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel

ATTRIBUTION_TEXT = "Data sources: THL & Finnish Meteorological Institute (FMI), CC-BY-4.0"


class RegionItem(BaseModel):
    region_code: str
    category: str
    name_fi: str
    name_en: str
    population: int
    population_year: int


class RegionsResponse(BaseModel):
    count: int
    regions: list[RegionItem]
    attribution: str = ATTRIBUTION_TEXT


class PathogenInfo(BaseModel):
    code: str
    name_en: str
    name_fi: str


class PathogensResponse(BaseModel):
    count: int
    pathogens: list[PathogenInfo]
    attribution: str = ATTRIBUTION_TEXT


class WeeklyTrendPoint(BaseModel):
    week_start_date: date
    iso_week: str
    case_count: int
    incidence_per_100k: float
    rolling_4w_incidence: float
    wow_change_pct: float | None = None
    wastewater_rna: float | None = None
    wastewater_wow_pct: float | None = None
    wastewater_result: str | None = None
    temp_avg_c: float | None = None
    rh_avg_pct: float | None = None


class PathogenTrendsResponse(BaseModel):
    pathogen: PathogenInfo
    region: RegionItem
    weeks_requested: int
    series: list[WeeklyTrendPoint]
    attribution: str = ATTRIBUTION_TEXT


class PopoMeterComponents(BaseModel):
    wastewater_score: float | None = None
    clinical_score: float
    momentum_score: float
    has_wastewater_data: bool


class RegionMeterSummary(BaseModel):
    region_code: str
    name_en: str
    name_fi: str
    score: int
    tier: str
    label_en: str
    label_fi: str
    description_en: str
    description_fi: str
    color: str
    dominant_pathogen: str | None = None
    components: PopoMeterComponents
    details: dict = {}


class MeterResponse(BaseModel):
    as_of_week: str
    week_start_date: date
    national: RegionMeterSummary
    regions: list[RegionMeterSummary]
    attribution: str = ATTRIBUTION_TEXT


class WeatherContext(BaseModel):
    iso_week: str
    temp_avg_c: float
    temp_min_c: float | None = None
    rh_avg_pct: float | None = None
    abs_humidity_g_m3: float | None = None
    condition_key: str
    badge_en: str
    badge_fi: str


class AlertItem(BaseModel):
    region_code: str
    region_name_en: str
    region_name_fi: str
    pathogen_code: str
    iso_week: str
    alert_type: str
    severity: str
    pct_change: float
    message_en: str
    message_fi: str
    weather_badge_en: str | None = None
    weather_badge_fi: str | None = None


class AlertsResponse(BaseModel):
    count: int
    as_of_week: str | None = None
    alerts: list[AlertItem]
    attribution: str = ATTRIBUTION_TEXT


class RegionPathogenSnapshot(BaseModel):
    pathogen_code: str
    name_en: str
    name_fi: str
    case_count: int
    incidence_per_100k: float
    rolling_4w_incidence: float
    wow_change_pct: float | None = None
    wastewater_rna: float | None = None
    wastewater_wow_pct: float | None = None
    wastewater_result: str | None = None


class RegionDetailResponse(BaseModel):
    region: RegionItem
    as_of_week: str
    popometer: RegionMeterSummary
    weather: WeatherContext | None = None
    top_pathogens: list[RegionPathogenSnapshot]
    alerts: list[AlertItem]
    attribution: str = ATTRIBUTION_TEXT


class MethodologyResponse(BaseModel):
    version: str
    evaluated_week_rule: str
    weights_with_wastewater: dict[str, float]
    weights_clinical_fallback: dict[str, float]
    tiers: list[dict]
    formulas: dict[str, str]
    weather_context_note: str
    sources: list[dict[str, str]]
    attribution: str = ATTRIBUTION_TEXT


class QualityCheckItem(BaseModel):
    check_name: str
    status: str
    observed_value: str
    details: str | None = None


class HealthResponse(BaseModel):
    status: str
    database: str
    last_sync_at: datetime | None = None
    pipeline_status: str
    rows_summary: dict = {}
    quality_checks: list[QualityCheckItem]
    attribution: str = ATTRIBUTION_TEXT
