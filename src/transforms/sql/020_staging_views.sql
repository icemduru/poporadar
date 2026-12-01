-- Staging views: normalized region keys, latest population, ISO week dates, wastewater & weather

CREATE OR REPLACE VIEW staging.regions AS
WITH latest_pop AS (
    SELECT DISTINCT ON (region_id)
        region_id,
        year AS population_year,
        population
    FROM raw.sotkanet_population
    ORDER BY region_id, year DESC
)
SELECT
    CASE
        WHEN r.category = 'MAA' THEN 'FI'
        ELSE r.region_code
    END AS region_code,
    r.region_id AS sotkanet_id,
    r.category,
    r.title_fi AS name_fi,
    r.title_en AS name_en,
    p.population,
    p.population_year
FROM raw.sotkanet_regions r
JOIN latest_pop p ON p.region_id = r.region_id
WHERE r.category IN ('HYVINVOINTIALUE', 'MAA');

CREATE OR REPLACE VIEW staging.clinical_weekly AS
SELECT
    r.region_code,
    r.name_en AS region_name_en,
    r.name_fi AS region_name_fi,
    c.pathogen_code,
    c.pathogen_name_en,
    c.iso_year,
    c.iso_week,
    TO_DATE(
        c.iso_year::text || '-' || LPAD(c.iso_week::text, 2, '0') || '-1',
        'IYYY-IW-ID'
    ) AS week_start_date,
    c.case_count,
    r.population,
    ROUND((c.case_count::numeric / r.population) * 100000, 2) AS incidence_per_100k
FROM raw.thl_clinical_cases c
JOIN staging.regions r
    ON (c.hva_code = 'hva1' AND r.region_code = 'FI')
    OR (c.hva_code <> 'hva1' AND LOWER(TRIM(c.region_label_en)) = LOWER(TRIM(r.name_en)));

CREATE OR REPLACE VIEW staging.wastewater_weekly AS
WITH ranked AS (
    SELECT
        m.region_code,
        w.pathogen_code,
        DATE_TRUNC('week', w.sample_date)::date AS week_start_date,
        EXTRACT(ISOYEAR FROM w.sample_date)::integer AS iso_year,
        EXTRACT(WEEK FROM w.sample_date)::integer AS iso_week,
        w.normalized_rna_count,
        COALESCE(w.residents, 1) AS weight,
        CASE w.wastewater_result
            WHEN 'Detected' THEN 3
            WHEN 'Detected (low volume)' THEN 2
            WHEN 'Not detected' THEN 1
            ELSE 0
        END AS result_rank
    FROM raw.thl_wastewater w
    JOIN raw.ref_wastewater_region_map m
        ON m.treatment_plant = w.treatment_plant
)
SELECT
    region_code,
    pathogen_code,
    week_start_date,
    iso_year,
    iso_week,
    ROUND(
        SUM(normalized_rna_count * weight) FILTER (WHERE normalized_rna_count IS NOT NULL)
        / NULLIF(SUM(weight) FILTER (WHERE normalized_rna_count IS NOT NULL), 0),
        2
    ) AS wastewater_rna,
    CASE MAX(result_rank)
        WHEN 3 THEN 'Detected'
        WHEN 2 THEN 'Detected (low volume)'
        WHEN 1 THEN 'Not detected'
        ELSE NULL
    END AS wastewater_result,
    COUNT(*) AS sample_count
FROM ranked
GROUP BY region_code, pathogen_code, week_start_date, iso_year, iso_week;

CREATE OR REPLACE VIEW staging.weather_weekly AS
WITH regional_weekly AS (
    SELECT
        f.region_code,
        DATE_TRUNC('week', f.obs_date)::date AS week_start_date,
        EXTRACT(ISOYEAR FROM f.obs_date)::integer AS iso_year,
        EXTRACT(WEEK FROM f.obs_date)::integer AS iso_week,
        ROUND(AVG(f.temp_mean_c), 2) AS temp_avg_c,
        ROUND(MIN(f.temp_min_c), 2) AS temp_min_c,
        ROUND(AVG(f.rh_mean_pct), 2) AS rh_avg_pct
    FROM raw.fmi_weather_daily f
    GROUP BY
        f.region_code,
        DATE_TRUNC('week', f.obs_date)::date,
        EXTRACT(ISOYEAR FROM f.obs_date)::integer,
        EXTRACT(WEEK FROM f.obs_date)::integer
),
national_weekly AS (
    SELECT
        'FI'::text AS region_code,
        rw.week_start_date,
        rw.iso_year,
        rw.iso_week,
        ROUND(
            SUM(rw.temp_avg_c * r.population) FILTER (WHERE rw.temp_avg_c IS NOT NULL)
            / NULLIF(SUM(r.population) FILTER (WHERE rw.temp_avg_c IS NOT NULL), 0),
            2
        ) AS temp_avg_c,
        ROUND(MIN(rw.temp_min_c), 2) AS temp_min_c,
        ROUND(
            SUM(rw.rh_avg_pct * r.population) FILTER (WHERE rw.rh_avg_pct IS NOT NULL)
            / NULLIF(SUM(r.population) FILTER (WHERE rw.rh_avg_pct IS NOT NULL), 0),
            2
        ) AS rh_avg_pct
    FROM regional_weekly rw
    JOIN staging.regions r ON r.region_code = rw.region_code
    WHERE r.region_code <> 'FI'
    GROUP BY rw.week_start_date, rw.iso_year, rw.iso_week
)
SELECT * FROM regional_weekly
UNION ALL
SELECT * FROM national_weekly;
