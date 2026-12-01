export interface RegionItem {
  region_code: string;
  category: string;
  name_fi: string;
  name_en: string;
  population: number;
  population_year: number;
}

export interface PopoMeterComponents {
  wastewater_score: number | null;
  clinical_score: number;
  momentum_score: number;
  has_wastewater_data: boolean;
}

export interface PathogenBreakdownItem {
  pathogen_code: string;
  case_count: number;
  incidence_per_100k: number;
  rolling_4w_incidence: number;
  clinical_wow_pct: number | null;
  wastewater_rna: number | null;
  wastewater_wow_pct: number | null;
  clinical_subscore: number;
  wastewater_subscore: number | null;
  momentum_subscore: number;
}

export interface RegionMeterDetails {
  weights?: {
    wastewater: number;
    clinical: number;
    momentum: number;
  };
  pathogen_breakdown?: PathogenBreakdownItem[];
}

export interface RegionMeterSummary {
  region_code: string;
  name_en: string;
  name_fi: string;
  score: number;
  tier: "all_clear" | "sniffle_watch" | "tea_wool_socks" | "peak_wave" | string;
  label_en: string;
  label_fi: string;
  description_en: string;
  description_fi: string;
  color: "green" | "yellow" | "orange" | "red" | string;
  dominant_pathogen: string | null;
  components: PopoMeterComponents;
  details: RegionMeterDetails;
}

export interface MeterResponse {
  as_of_week: string;
  week_start_date: string;
  national: RegionMeterSummary;
  regions: RegionMeterSummary[];
  attribution: string;
}

export interface WeatherContext {
  iso_week: string;
  temp_avg_c: number;
  temp_min_c: number | null;
  rh_avg_pct: number | null;
  abs_humidity_g_m3: number | null;
  condition_key: string;
  badge_en: string;
  badge_fi: string;
}

export interface AlertItem {
  region_code: string;
  region_name_en: string;
  region_name_fi: string;
  pathogen_code: string;
  iso_week: string;
  alert_type: string;
  severity: string;
  pct_change: number;
  message_en: string;
  message_fi: string;
  weather_badge_en: string | null;
  weather_badge_fi: string | null;
}

export interface AlertsResponse {
  count: number;
  as_of_week: string | null;
  alerts: AlertItem[];
  attribution: string;
}

export interface RegionPathogenSnapshot {
  pathogen_code: string;
  name_en: string;
  name_fi: string;
  case_count: number;
  incidence_per_100k: number;
  rolling_4w_incidence: number;
  wow_change_pct: number | null;
  wastewater_rna: number | null;
  wastewater_wow_pct: number | null;
  wastewater_result: string | null;
}

export interface RegionDetailResponse {
  region: RegionItem;
  as_of_week: string;
  popometer: RegionMeterSummary;
  weather: WeatherContext | null;
  top_pathogens: RegionPathogenSnapshot[];
  alerts: AlertItem[];
  attribution: string;
}

export interface QualityCheckItem {
  check_name: string;
  status: string;
  observed_value: string;
  details: string | null;
}

export interface HealthResponse {
  status: string;
  database: string;
  last_sync_at: string | null;
  pipeline_status: string;
  rows_summary: Record<string, number>;
  quality_checks: QualityCheckItem[];
  attribution: string;
}

export interface MethodologyTier {
  key: string;
  min_score: number;
  max_score: number;
  label_en: string;
  label_fi: string;
  description_en: string;
  description_fi: string;
  color: string;
}

export interface MethodologyResponse {
  version: string;
  evaluated_week_rule: string;
  weights_with_wastewater: Record<string, number>;
  weights_clinical_fallback: Record<string, number>;
  tiers: MethodologyTier[];
  formulas: Record<string, string>;
  weather_context_note: string;
  sources: Array<{
    name: string;
    url: string;
    license: string;
  }>;
  attribution: string;
}

export interface WeeklyTrendPoint {
  week_start_date: string;
  iso_week: string;
  case_count: number;
  incidence_per_100k: number;
  rolling_4w_incidence: number;
  wow_change_pct: number | null;
  wastewater_rna: number | null;
  wastewater_wow_pct: number | null;
  wastewater_result: string | null;
  temp_avg_c: number | null;
  rh_avg_pct: number | null;
}

export interface PathogenTrendsResponse {
  pathogen: {
    code: string;
    name_en: string;
    name_fi: string;
  };
  region: RegionItem;
  weeks_requested: number;
  series: WeeklyTrendPoint[];
  attribution: string;
}
