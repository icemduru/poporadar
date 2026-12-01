-- Analytics serving tables read by FastAPI

CREATE TABLE IF NOT EXISTS analytics.regional_weekly_metrics (
    region_code TEXT NOT NULL,
    pathogen_code TEXT NOT NULL,
    week_start_date DATE NOT NULL,
    iso_year INTEGER NOT NULL,
    iso_week INTEGER NOT NULL,
    case_count INTEGER NOT NULL,
    population INTEGER NOT NULL,
    incidence_per_100k NUMERIC(10, 2) NOT NULL,
    rolling_4w_incidence NUMERIC(10, 2) NOT NULL,
    wow_change_pct NUMERIC(10, 2),
    wastewater_rna NUMERIC(14, 2),
    wastewater_wow_pct NUMERIC(10, 2),
    wastewater_result TEXT,
    temp_avg_c NUMERIC(6, 2),
    rh_avg_pct NUMERIC(6, 2),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (region_code, pathogen_code, week_start_date)
);

ALTER TABLE analytics.regional_weekly_metrics
    ADD COLUMN IF NOT EXISTS wastewater_rna NUMERIC(14, 2),
    ADD COLUMN IF NOT EXISTS wastewater_wow_pct NUMERIC(10, 2),
    ADD COLUMN IF NOT EXISTS wastewater_result TEXT,
    ADD COLUMN IF NOT EXISTS temp_avg_c NUMERIC(6, 2),
    ADD COLUMN IF NOT EXISTS rh_avg_pct NUMERIC(6, 2);

CREATE INDEX IF NOT EXISTS idx_regional_weekly_metrics_pathogen_week
    ON analytics.regional_weekly_metrics (pathogen_code, week_start_date DESC);

CREATE TABLE IF NOT EXISTS analytics.popometer_scores (
    region_code TEXT NOT NULL,
    week_start_date DATE NOT NULL,
    iso_week TEXT NOT NULL,
    score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
    tier TEXT NOT NULL,
    wastewater_component NUMERIC(6, 2),
    clinical_component NUMERIC(6, 2) NOT NULL,
    momentum_component NUMERIC(6, 2) NOT NULL,
    has_wastewater_data BOOLEAN NOT NULL,
    dominant_pathogen TEXT,
    details_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (region_code, week_start_date)
);

CREATE TABLE IF NOT EXISTS analytics.early_warning_alerts (
    region_code TEXT NOT NULL,
    pathogen_code TEXT NOT NULL,
    week_start_date DATE NOT NULL,
    iso_week TEXT NOT NULL,
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    pct_change NUMERIC(10, 2) NOT NULL,
    message_en TEXT NOT NULL,
    message_fi TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (region_code, pathogen_code, week_start_date, alert_type)
);

CREATE TABLE IF NOT EXISTS analytics.weather_context (
    region_code TEXT NOT NULL,
    week_start_date DATE NOT NULL,
    iso_week TEXT NOT NULL,
    temp_avg_c NUMERIC(6, 2) NOT NULL,
    temp_min_c NUMERIC(6, 2),
    rh_avg_pct NUMERIC(6, 2),
    abs_humidity_g_m3 NUMERIC(6, 2),
    condition_key TEXT NOT NULL,
    badge_en TEXT NOT NULL,
    badge_fi TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (region_code, week_start_date)
);
