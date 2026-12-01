-- Raw landing tables (idempotent via primary keys + UPSERT)

CREATE TABLE IF NOT EXISTS raw.sotkanet_regions (
    region_id INTEGER PRIMARY KEY,
    region_code TEXT NOT NULL,
    category TEXT NOT NULL,
    title_fi TEXT NOT NULL,
    title_en TEXT NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.sotkanet_population (
    region_id INTEGER NOT NULL REFERENCES raw.sotkanet_regions (region_id),
    year INTEGER NOT NULL,
    population INTEGER NOT NULL CHECK (population > 0),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (region_id, year)
);

CREATE TABLE IF NOT EXISTS raw.thl_clinical_cases (
    hva_code TEXT NOT NULL,
    region_label_en TEXT NOT NULL,
    pathogen_code TEXT NOT NULL,
    pathogen_name_en TEXT NOT NULL,
    iso_year INTEGER NOT NULL,
    iso_week INTEGER NOT NULL CHECK (iso_week BETWEEN 1 AND 53),
    iso_week_label TEXT NOT NULL,
    case_count INTEGER NOT NULL CHECK (case_count >= 0),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (hva_code, pathogen_code, iso_year, iso_week)
);

CREATE TABLE IF NOT EXISTS raw.ref_wastewater_region_map (
    treatment_plant TEXT PRIMARY KEY,
    location TEXT,
    region_code TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.thl_wastewater (
    sample_date DATE NOT NULL,
    treatment_plant TEXT NOT NULL,
    location TEXT,
    residents INTEGER,
    inflow NUMERIC(14, 2),
    method TEXT,
    uncertainties TEXT,
    pathogen_code TEXT NOT NULL,
    wastewater_result TEXT,
    normalized_rna_count NUMERIC(16, 2),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (sample_date, treatment_plant, pathogen_code)
);

CREATE TABLE IF NOT EXISTS raw.fmi_weather_daily (
    region_code TEXT NOT NULL,
    station_place TEXT NOT NULL,
    obs_date DATE NOT NULL,
    temp_mean_c NUMERIC(6, 2),
    temp_min_c NUMERIC(6, 2),
    rh_mean_pct NUMERIC(6, 2),
    sample_hours INTEGER NOT NULL CHECK (sample_hours > 0),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (region_code, obs_date)
);
