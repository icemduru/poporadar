# PöpöRadar — Master Implementation Plan & Step-by-Step Build Guide

> **Related Specification:** [p_p_radar_ai_agent_project_specification.md](./p_p_radar_ai_agent_project_specification.md)  
> **Scope:** v1.0 Full-Stack MVP (Sotkanet + THL Clinical + THL Wastewater + FMI Weather + FastAPI + PostgreSQL + Vite/React/TypeScript + Docker + CI/CD + Live Deployment)

---

## 1. Overview & Philosophy

**PöpöRadar** is an open-source, bilingual (English / Finnish) public health surveillance and early-warning platform for Finland. It combines real Finnish open data—wastewater viral loads, clinical lab-confirmed cases, official regional population denominators, and meteorological observations—into a fast, transparent, and genuinely enjoyable web application.

### Core Engineering Principles
1. **Thin Vertical Slice First:** Instead of writing four complex data extractors before seeing a single screen, we build end-to-end slices incrementally: first proving the real APIs work (Milestone 0), then shipping one clean pipeline from external API → PostgreSQL → FastAPI (Milestone 1), then layering Wastewater, Weather, Tests/CI, and the React UI step by step.
2. **Understand Every Line:** Because this project is both a portfolio centerpiece and a hands-on bridge from academic bioinformatics into industry software/data engineering, every milestone lists *what you will learn* alongside *what we build*. We avoid heavy magic frameworks where plain, readable Python, SQL, and TypeScript teach more and fail less.
3. **100% Zero-Cost Local Development Rule (Milestones 0–6):**
   * **Do NOT buy the €4.50/month VPS yet.**
   * All development, database storage, ETL ingestion, backend API serving, frontend UI development, automated `pytest` tests, and `docker compose` integration checks run **100% free on your Mac**.
   * You will only spend money (~€4.50/month for a Hetzner Helsinki VPS) at **Milestone 7**, once the entire app is built, tested, and verified locally and you are ready to put `poporadar.duru.fi` live on the internet.
4. **Offline Heavy Work, Instant Online Reads:** All API fetching, XML/JSON-stat parsing, joins, rolling averages, and scoring happen inside a scheduled batch ETL job. When a visitor loads the website or queries FastAPI, the API simply reads precomputed rows from PostgreSQL `analytics` tables in a few milliseconds.

---

## 2. Career & Engineering Positioning

Rather than locking you into a single narrow job title, PöpöRadar is intentionally architected so one repository credibly proves competence across the three main industry tracks open to a PhD bioinformatician in Finland:

| Target Role | Concrete Evidence in This Repository | Interview Talking Points |
| :--- | :--- | :--- |
| **Data Engineer / Analytics Engineer** | Automated multi-source API ingestion (`httpx`), strict `pydantic` v2 schema contracts, idempotent `UPSERT` loads, layered PostgreSQL schemas (`raw` → `staging` → `analytics` → `ops`), SQL window functions, automated data-quality checks. | How you handled real-world messy open data (privacy-suppressed `<5` counts, wastewater catchment vs. county border mismatches, WFS XML parsing, idempotent backfills). |
| **Python Backend / Software Engineer** | Modular Python 3.12+ managed with `uv`, full type hints, layered clean architecture, `FastAPI` REST API with OpenAPI/Swagger `/docs`, `pytest` unit & integration suites, `ruff` linting/formatting, `Docker`, `GitHub Actions` CI. | Separation of concerns between ingestion, SQL transforms, scoring domain logic, and HTTP transport; testability and reproducible containers. |
| **Data Scientist / Health-Tech Analyst** | Per-100,000 incidence normalization, 4-week rolling baselines, z-score anomaly detection, wastewater-to-clinical lead-time analysis, weather context correlation, and 100% inspectable "Show the Math" methodology. | Why wastewater leads clinical confirmations by 1–2 weeks, how you handle sparse regional counts without misleading users, and scientific honesty in public communication. |
| **Product / Full-Stack Awareness** | Crisp `Vite + React + TypeScript + Tailwind` UI, bilingual EN/FI UX, clickable Finland map, live Pipeline Health transparency bar, mobile responsiveness. | Building something real users actually enjoy checking—going beyond static Jupyter notebooks or plain Streamlit dashboards. |

---

## 3. Finalized Tech Stack & Rationale

| Layer | Choice | Why This Choice Over Alternatives |
| :--- | :--- | :--- |
| **Language & Packaging** | **Python 3.12+**, **`uv`** (`pyproject.toml`, `uv.lock`) | Modern, fast, deterministic dependency resolution. `uv` is rapidly becoming the industry standard for Python engineering teams. |
| **HTTP Client & Validation** | **`httpx`**, **`pydantic` v2** | `httpx` supports clean timeouts, retries, and async if needed; `pydantic` v2 enforces strict data contracts at ingestion and API boundaries. |
| **Database** | **PostgreSQL 16**, **`psycopg` v3** | Industry-standard relational DB. Using raw SQL files + `psycopg` v3 (instead of hiding behind a heavy ORM) lets you showcase genuine SQL skill (CTEs, window functions, `ON CONFLICT` upserts, schema layering). |
| **Backend API** | **`FastAPI`** + **`uvicorn`** | Automatic OpenAPI/Swagger UI at `/docs`, native `pydantic` integration, fast, minimal boilerplate, heavily used in Finnish Python shops. |
| **Analytics & XML** | **`pandas`** or **`polars`** (lightweight use), **`lxml`** (for FMI WFS XML) | SQL handles aggregations cleanly; Python handles statistical scoring and FMI GML/XML parsing cleanly without bloated ML dependencies in v1.0. |
| **Frontend** | **`Vite` + `React` + `TypeScript` + `Tailwind CSS`** | **Why Vite+React instead of Next.js:** FastAPI is already our backend API, so we don't need Next.js's extra Node SSR server. Vite+React builds a lightning-fast static SPA that deploys to Vercel in 2 minutes, gives you genuine TypeScript/React CV credibility, and stays modular and easy to understand. |
| **Charts & Maps** | **`Recharts`** (or `ECharts`) + **GeoJSON/SVG Finland Map** | Clean declarative React components for 12-week trend sparklines and interactive *hyvinvointialue* choropleth map with zero clunky iframes. |
| **Testing & Quality** | **`pytest`**, **`ruff`** (lint + format), **GitHub Actions** | Fast feedback loop locally and automated green checks on every push/PR. |
| **Local Containers** | **`Docker`** & **`docker-compose`** | Guarantees PostgreSQL 16 + Python backend behave identically on your Mac and on the Linux VPS. |
| **Production Hosting (M7)** | **Vercel** (Free, Frontend) + **Hetzner Helsinki VPS** (~€4.50/mo, Backend + DB + Caddy) | Zero cold starts, data center in Helsinki, full Linux/Docker ownership for backend/ETL, and free global CDN/HTTPS for React on Vercel. |

---

## 4. System Architecture & Data Flow

### High-Level Architecture

```text
+-------------------------------------------------------------------------+
|                    EXTERNAL OPEN DATA APIS (CC-BY-4.0)                  |
|  [1] THL Sotkanet REST    [2] THL Sampo Cube    [3] THL Wastewater      |
|  [4] FMI Open Data WFS (Temperature & Relative Humidity)                |
+------------------------------------+------------------------------------+
                                     |
                      Scheduled Batch ETL (Daily Cron / CLI)
                      (httpx + pydantic validation + retries)
                                     v
+-------------------------------------------------------------------------+
|                      POSTGRESQL 16 (Layered Schemas)                    |
|                                                                         |
|  raw.*        --> Exact ingested payloads & API snapshots (idempotent)  |
|  staging.*    --> Cleaned types, ISO weeks, region/catchment mappings   |
|  analytics.*  --> Per-100k rates, rolling z-scores, PöpöMeter, Alerts   |
|  ops.*        --> Pipeline run logs, row counts, data-quality checks    |
+------------------------------------+------------------------------------+
                                     |
                         Fast Reads (SQL via psycopg3)
                                     v
+-------------------------------------------------------------------------+
|                       FASTAPI REST API (/api/v1/*)                      |
|  - /regions, /meter, /pathogens, /alerts, /methodology, /health         |
|  - Auto-generated OpenAPI / Swagger UI at /docs                         |
|  - CORS configured for localhost (dev) & poporadar.duru.fi (prod)       |
+------------------------------------+------------------------------------+
                                     |
                              HTTPS JSON (CORS)
                                     v
+-------------------------------------------------------------------------+
|               FRONTEND SPA (Vite + React + TypeScript + Tailwind)       |
|  - Bilingual EN / FI UI                                                 |
|  - Interactive Finland Map (hyvinvointialueet)                          |
|  - PöpöMeter (0-100), "Flu is Coming" Radar, Weather Context Badges     |
|  - 12-week Pathogen Trend Charts & "Show the Math" Transparency Drawer  |
+-------------------------------------------------------------------------+
```

### Environment Comparison: Local Dev (€0) vs. Production (~€4.50/mo)

Because all secrets, DB URLs, and API URLs live in environment variables, **your application code stays 100% hosting-agnostic**:

| Component | Milestones 0–6: Local on Your Mac (€0) | Milestone 7: Production (~€4.50/mo) |
| :--- | :--- | :--- |
| **PostgreSQL 16** | Docker container (`localhost:5432`) via `docker-compose.yml` | Docker container inside Hetzner VPS (`db:5432` internal network) |
| **ETL Pipeline** | Run manually via `uv run python -m src.cli run-etl` | Run daily via systemd timer or cron inside Hetzner VPS |
| **FastAPI Backend** | `uv run uvicorn src.api.main:app --reload` (`http://localhost:8000`) | Docker container behind **Caddy** auto-HTTPS (`https://api.poporadar.duru.fi`) |
| **React Frontend** | `npm run dev` (`http://localhost:5173`) | **Vercel** free hosting (`https://poporadar.duru.fi`) |
| **Config Variables** | `.env` (`DATABASE_URL`, `ALLOWED_ORIGINS=http://localhost:5173`) + `frontend/.env` (`VITE_API_URL=http://localhost:8000`) | Server `.env` (`ALLOWED_ORIGINS=https://poporadar.duru.fi`) + Vercel Env (`VITE_API_URL=https://api.poporadar.duru.fi`) |

---

## 5. Target Repository Structure

```text
poporadar/
├── .github/
│   └── workflows/
│       └── ci.yml                      # GitHub Actions: ruff + pytest + frontend build + Docker build
├── docs/
│   ├── data_sources.md                 # Exact API URLs, schemas, quirks & findings from Milestone 0
│   └── architecture.md                 # System & DB schema reference
├── scripts/
│   └── explore_apis.py                 # Throwaway/spike script used in Milestone 0 (optional to keep)
├── src/
│   ├── __init__.py
│   ├── config.py                       # pydantic-settings config (.env loading)
│   ├── cli.py                          # CLI entrypoint: init-db, run-etl, check-quality
│   ├── db/
│   │   ├── __init__.py
│   │   ├── connection.py               # psycopg3 connection pool / context manager
│   │   └── migrations.py               # Ordered SQL schema & migration runner
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── sotkanet.py                 # Regions (hyvinvointialueet) + annual population denominators
│   │   ├── thl_sampo.py                # Clinical infectious disease case counts
│   │   ├── thl_wastewater.py           # Wastewater viral load surveillance
│   │   ├── fmi_weather.py              # FMI WFS regional temperature & humidity
│   │   └── models.py                   # Pydantic v2 validation schemas for all raw payloads
│   ├── transforms/
│   │   ├── sql/
│   │   │   ├── 001_schemas.sql         # Create raw, staging, analytics, ops schemas
│   │   │   ├── 010_raw_tables.sql      # Raw landing tables
│   │   │   ├── 020_staging_views.sql   # Cleaned types, ISO weeks, region & catchment joins
│   │   │   ├── 030_analytics_tables.sql# Final precomputed tables served by FastAPI
│   │   │   └── 040_ops_tables.sql      # Pipeline runs & data-quality check results
│   │   └── runner.py                   # Executes staging -> analytics SQL transforms transactionally
│   ├── analytics/
│   │   ├── __init__.py
│   │   ├── popometer.py                # Transparent PöpöMeter (0-100) + tier classification
│   │   ├── early_warning.py            # "Flu is Coming" wastewater-vs-clinical surge detector
│   │   ├── weather_context.py          # Cold/dry air environmental context classification
│   │   └── quality_checks.py           # Automated assertions (freshness, non-negative, row drops)
│   └── api/
│       ├── __init__.py
│       ├── main.py                     # FastAPI app, CORS, metadata, /docs configuration
│       ├── dependencies.py             # DB dependency injection
│       ├── schemas.py                  # Pydantic response models (OpenAPI contract)
│       └── routes/
│           ├── health.py               # /api/v1/health (pipeline freshness & quality status)
│           ├── regions.py              # /api/v1/regions, /api/v1/regions/{code}
│           ├── meter.py                # /api/v1/meter (national + regional PöpöMeter)
│           ├── pathogens.py            # /api/v1/pathogens, /trends
│           ├── alerts.py               # /api/v1/alerts ("Flu is Coming" + weather badges)
│           └── methodology.py          # /api/v1/methodology ("Show the Math" formulas & sources)
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── tailwind.config.ts
│   ├── index.html
│   ├── public/
│   │   └── data/
│   │       └── finland_regions.geojson # Lightweight GeoJSON for hyvinvointialueet
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── api/
│       │   ├── client.ts               # Typed fetch wrapper using VITE_API_URL
│       │   └── types.ts                # TypeScript interfaces matching FastAPI schemas
│       ├── i18n/
│       │   ├── en.json                 # English copy
│       │   ├── fi.json                 # Finnish copy
│       │   └── useTranslation.ts       # Simple lightweight EN/FI hook
│       ├── components/
│       │   ├── Header.tsx              # Branding, EN/FI toggle, API Docs link
│       │   ├── PipelineStatusBar.tsx   # Last sync, row counts, data quality status pill
│       │   ├── PopoMeterCard.tsx       # 0-100 gauge, tier badge, "Show the Math" button
│       │   ├── EarlyWarningBanner.tsx  # "Flu is Coming" alerts + FMI weather badges
│       │   ├── FinlandMap.tsx          # Interactive choropleth map (click region to inspect)
│       │   ├── PathogenTrendChart.tsx  # 12-week dual clinical/wastewater + weather chart
│       │   ├── RegionDetailPanel.tsx   # Selected county breakdown (top pathogens, sparklines)
│       │   ├── MethodologyDrawer.tsx   # "Show the Math" modal/drawer with raw timestamps
│       │   └── AttributionFooter.tsx   # Mandatory THL + FMI CC-BY-4.0 attribution
│       └── pages/
│           └── Dashboard.tsx
├── tests/
│   ├── conftest.py
│   ├── fixtures/                       # Saved sample JSON/XML responses for offline unit tests!
│   ├── unit/
│   │   ├── test_ingestion_models.py
│   │   ├── test_popometer.py
│   │   ├── test_early_warning.py
│   │   └── test_weather_context.py
│   └── integration/
│       ├── test_etl_pipeline.py
│       └── test_api_endpoints.py
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml                  # Local dev: Postgres 16 (+ optional API service)
├── docker-compose.prod.yml             # Milestone 7 VPS: Postgres + API + Caddy HTTPS
├── pyproject.toml
├── uv.lock
├── p_p_radar_ai_agent_project_specification.md
├── IMPLEMENTATION_PLAN.md
└── README.md
```

---

## 6. Layered Database Architecture (`PostgreSQL 16`)

Separating PostgreSQL into four explicit schemas is one of the strongest Data Engineering practices you can demonstrate. Every transform is traceable and safe to re-run (`idempotent`).

### Schema 1: `raw` (Immutable / Upserted Source Landing Zone)
Stores validated source records close to their original granularity, tagged with `ingested_at` and `source_url`.
* `raw.sotkanet_regions`: `region_id`, `region_code`, `category` (e.g., `HYVINVOINTIALUE`, `KUNTA`, `MAA`), `title_fi`, `title_en`, `ingested_at`.
* `raw.sotkanet_population`: `region_id`, `year`, `population`, `ingested_at` — `PRIMARY KEY (region_id, year)`.
* `raw.thl_clinical_cases`: `source_region_key`, `pathogen_code`, `iso_year`, `iso_week`, `case_count_raw` (nullable if `<5` suppressed), `is_suppressed` (`BOOLEAN`), `ingested_at` — `PRIMARY KEY (source_region_key, pathogen_code, iso_year, iso_week)`.
* `raw.thl_wastewater`: `plant_id`, `plant_name`, `pathogen_code`, `sample_date`, `viral_load_value`, `unit`, `ingested_at` — `PRIMARY KEY (plant_id, pathogen_code, sample_date)`.
* `raw.fmi_weather_daily`: `station_id`, `station_name`, `region_code`, `obs_date`, `temp_mean_c`, `temp_min_c`, `rh_mean_pct`, `ingested_at` — `PRIMARY KEY (station_id, obs_date)`.
* `raw.ref_wastewater_region_map`: Curated mapping table linking each wastewater treatment plant (`plant_id`) to its primary `region_code` (*hyvinvointialue*) and population share weight (verified in Milestone 0).

### Schema 2: `staging` (Cleaned, Normalized, Weekly-Aligned)
Standardizes every source onto two shared keys: **`region_code`** (Finnish *hyvinvointialue* + national `FI`) and **`week_start_date` / `(iso_year, iso_week)`**.
* `staging.regions`: Canonical list of the ~22 Finnish wellbeing services counties + Helsinki + Åland + `FI` national total, with EN/FI names and latest population.
* `staging.clinical_weekly`: Clean weekly counts joined with population denominators → calculates `incidence_per_100k` and flags suppressed weeks cleanly.
* `staging.wastewater_weekly`: Aggregates plant samples to weekly regional/catchment viral load (`log10` normalized or normalized copies/person/day depending on Milestone 0 findings) and week-over-week % change.
* `staging.weather_weekly`: Weekly regional average temperature (°C), minimum temperature (°C), and relative humidity (%).

### Schema 3: `analytics` (Application-Ready Serving Tables)
Precomputed tables read directly by FastAPI with sub-10ms latency:
* `analytics.regional_weekly_metrics`: One row per `(region_code, pathogen_code, week_start_date)` with `case_count`, `incidence_per_100k`, `rolling_4w_incidence`, `clinical_zscore`, `wastewater_load`, `wastewater_wow_pct`, `temp_avg_c`, `rh_avg_pct`.
* `analytics.popometer_scores`: Latest + historical weekly PöpöMeter `(0–100)` per region and national `FI`, including `tier` (`all_clear`, `sniffle_watch`, `tea_wool_socks`, `peak_wave`), component sub-scores (`clinical_component`, `wastewater_component`, `momentum_component`), and `has_wastewater_data` flag.
* `analytics.early_warning_alerts`: Active regional/pathogen alerts triggered by wastewater spikes or rapid week-over-week acceleration, paired with FMI weather context badges.

### Schema 4: `ops` (Observability & Data Quality)
Powers the live **Pipeline Health Indicator** in the UI and catches silent upstream breakages:
* `ops.pipeline_runs`: `run_id`, `started_at`, `finished_at`, `status` (`success` / `warning` / `failed`), `rows_upserted_json`, `error_message`.
* `ops.quality_checks`: `run_id`, `check_name` (e.g., `sotkanet_regions_count`, `thl_freshness_days`, `popometer_bounds_0_100`, `fmi_stations_non_empty`), `status` (`pass` / `warn` / `fail`), `observed_value`, `checked_at`.

### Real-World Data Quirks We Explicitly Solve (Not Ignore)
1. **Privacy Suppression (`<5` cases):** THL often suppresses cells with 1–4 cases in smaller counties. We store `is_suppressed = TRUE` explicitly instead of blindly turning missing values into `0`, and handle it transparently in z-scores and "Show the Math".
2. **Wastewater Catchment vs. County Borders:** Wastewater treatment plants serve cities/catchments (e.g., Viikinmäki in Helsinki/HUS), and not every county has a monitored plant. We build an explicit `ref_wastewater_region_map` and let the PöpöMeter gracefully fall back to clinical + momentum weighting where wastewater data is absent, marking `has_wastewater_data = false` in the API.
3. **ISO Week Alignment:** Clinical data is ISO-weekly, wastewater is sample-date based, and FMI weather is hourly/daily. All staging tables map timestamps into PostgreSQL `DATE_TRUNC('week', ...)` (ISO Monday–Sunday) so joins never misalign across year boundaries (Week 52/53 → Week 1).
4. **FMI WFS XML Complexity:** FMI serves OGC WFS XML/GML rather than JSON. We map 1–2 representative FMI weather stations per *hyvinvointialue* and parse them cleanly in `src/ingestion/fmi_weather.py`.
5. **Mandatory Attribution:** Every API response metadata block and frontend footer credits **THL** and **FMI** under **CC-BY-4.0**.

---

## 7. Analytics, PöpöMeter & Transparency Design

### A. PöpöMeter (0–100) — Transparent Composite Index
Every score must be reproducible by a visitor clicking **"Show the Math"**:

1. **Clinical Intensity Component (`0–100` normalized):**
   * Compare current week's `incidence_per_100k` against the region's historical baseline (rolling 52-week or multi-season mean & standard deviation, converted via bounded z-score / percentile into `0–100`).
2. **Wastewater Signal Component (`0–100` normalized):**
   * Combines current wastewater viral load relative to its plant's historical range + week-over-week growth rate.
3. **Momentum / Acceleration Component (`0–100` normalized):**
   * Measures whether the 2-week trajectory is rising sharply, flat, or declining.

**Weighted Combination:**
* When regional wastewater data is available:
  $$\text{PöpöMeter} = \text{clamp}\big(0,\ 100,\ 0.45 \cdot S_{\text{wastewater}} + 0.35 \cdot S_{\text{clinical}} + 0.20 \cdot S_{\text{momentum}}\big)$$
* When a county has no active wastewater plant coverage (transparent fallback):
  $$\text{PöpöMeter} = \text{clamp}\big(0,\ 100,\ 0.65 \cdot S_{\text{clinical}} + 0.35 \cdot S_{\text{momentum}}\big)$$

*(Exact scaling constants will be calibrated against real historical THL distributions during Milestone 2 and exposed verbatim via `/api/v1/methodology`.)*

**4 Playful & Honest Tiers:**
| Score | Tier Key | English Label | Finnish Label | Color |
| :--- | :--- | :--- | :--- | :--- |
| `0–25` | `all_clear` | **All Clear** — Normal baseline; enjoy the fresh air. | **Rauhallista** — Perustaso; nauti raittiista ilmasta. | Green |
| `26–50` | `sniffle_watch` | **Sniffle Watch** — Mild seasonal uptick starting. | **Niiskutusvahti** — Lievää kausinousua havaittavissa. | Yellow |
| `51–75` | `tea_wool_socks` | **Tea & Wool Socks** — Elevated viral activity; wash your hands. | **Teetä ja villasukkia** — Virusaktiivisuus koholla; pese kädet. | Orange |
| `76–100` | `peak_wave` | **Peak Wave** — High circulation across the region; extra caution advised. | **Huippuaalto** — Korkea levinneisyys alueella; noudata varovaisuutta. | Red |

### B. "Flu is Coming" Early-Warning Radar
* **Trigger Logic:** Fires an early-warning alert when:
  1. Regional wastewater viral load rises by $\ge +25\%$ week-over-week (for 1–2 consecutive weeks above minimum noise floor), **AND**
  2. Clinical incidence in that region has not yet spiked proportionally (leading indicator gap).
* **Also supports Clinical Acceleration Alerts** when clinical per-100k incidence jumps sharply week-over-week even without wastewater coverage.
* **Output:** Plain-language EN & FI message templates populated with real metrics (e.g., *"Heads up, Uusimaa: Influenza A wastewater levels rose +42% over the past week while confirmed cases remain moderate."*).

### C. FMI Weather Context Badge (Scientifically Honest Framing)
* Cold and low-humidity indoor/outdoor winter air correlates with respiratory virus stability and indoor crowding—but weather does not *cause* a virus on its own.
* We display FMI weather strictly as **Environmental Context** alongside viral alerts:
  * **Cold & Dry (`temp_avg_c < 0` and `rh_avg_pct < 75` or low absolute humidity):** *"Cold, dry winter air (-9°C) favors respiratory virus transmission."*
  * **Mild / Wet:** *"Mild conditions (+4°C); weather stress low."*
* Using absolute humidity (derived transparently from temperature + relative humidity) alongside temperature makes a great bioinformatics/physics detail!

### D. "Show the Math" Contract
Clicking **"Show the Math"** on any card opens a drawer powered directly by `/api/v1/methodology` + the current region's `analytics.popometer_scores` breakdown:
* Exact sub-scores (`S_wastewater`, `S_clinical`, `S_momentum`) and weights used.
* Raw underlying values (`cases_this_week`, `population`, `incidence_per_100k`, `wastewater_wow_pct`, `temp_avg_c`).
* Direct clickable URLs to THL Sotkanet, THL Open Data, and FMI Open Data, plus latest sync timestamps.

---

## 8. REST API Contract (`FastAPI`)

All routes live under `/api/v1` with automatic interactive documentation at `/docs` (Swagger UI) and `/redoc`.

| Method & Path | Purpose | Key Response Fields |
| :--- | :--- | :--- |
| `GET /api/v1/health` | Pipeline health & freshness status | `status`, `last_sync_at`, `source_freshness` (`sotkanet`, `clinical`, `wastewater`, `fmi`), `quality_checks[]`, `total_rows` |
| `GET /api/v1/meter` | National + all regions' latest PöpöMeter | `as_of_week`, `national` (score, tier, breakdown), `regions[]` (summary per *hyvinvointialue*), `attribution` |
| `GET /api/v1/regions` | Canonical region directory + populations | `regions[]`: `region_code`, `name_en`, `name_fi`, `population`, `has_wastewater_data` |
| `GET /api/v1/regions/{region_code}` | Full detail for one region | `region`, `popometer` (with sub-score breakdown), `top_pathogens[]`, `weekly_series[]` (last 12–26 weeks), `weather_latest`, `alerts[]` |
| `GET /api/v1/pathogens` | Tracked pathogens list | `pathogens[]`: `code` (`sars_cov_2`, `influenza_a`, `influenza_b`, `rsv`), `name_en`, `name_fi`, `latest_national_trend` |
| `GET /api/v1/pathogens/{code}/trends` | Time series for a pathogen (`?region=FI&weeks=26`) | `pathogen`, `region_code`, `series[]`: `week_start_date`, `case_count`, `incidence_per_100k`, `wastewater_load`, `temp_avg_c` |
| `GET /api/v1/alerts` | Active "Flu is Coming" & surge warnings | `alerts[]`: `region_code`, `pathogen_code`, `alert_type`, `severity`, `pct_change`, `message_en`, `message_fi`, `weather_badge_en`, `weather_badge_fi` |
| `GET /api/v1/methodology` | Machine & human-readable formulas | `version`, `weights`, `tiers[]`, `formulas`, `sources[]` (CC-BY-4.0 links & licenses) |

**Example Response (`GET /api/v1/meter` snippet):**
```json
{
  "as_of_week": "2026-W48",
  "national": {
    "region_code": "FI",
    "score": 58,
    "tier": "tea_wool_socks",
    "label_en": "Tea & Wool Socks",
    "label_fi": "Teetä ja villasukkia",
    "components": {
      "wastewater_score": 66.4,
      "clinical_score": 49.2,
      "momentum_score": 54.5,
      "has_wastewater_data": true
    }
  },
  "attribution": "Data sources: THL & Finnish Meteorological Institute (FMI), CC-BY-4.0"
}
```

---

## 9. Frontend Architecture & UX Plan (`Vite + React + TypeScript + Tailwind`)

### Visual & UX Philosophy
* **Nordic Clean & Crisp:** Light, airy palette inspired by modern Finnish civic utilities (clean white/slate cards, subtle borders, crisp typography, color-coded PöpöMeter status accents).
* **Zero Bloat React:** Plain functional components + React `useState`/`useEffect` + custom hooks (`useDashboardData`, `useTranslation`)—no Redux, no GraphQL, no complex state libraries so you can read and understand 100% of the code.
* **Full Bilingual Support (EN / FI):** One-click toggle in the top bar swaps every label, tier description, pathogen name, alert message, and methodology note between English and Finnish instantly.

### Single-Screen Dashboard Flow (Desktop & Mobile)
1. **Top Header:** PöpöRadar logo + subtitle, **EN / FI** language switch, **"API Docs (`/docs`)"** link, **GitHub** link.
2. **Pipeline Health Bar:** Slim status pill showing *"Last THL/FMI sync: X hours ago • All 8 data checks passed"* (links to `/api/v1/health`).
3. **Hero Row (2 Columns on Desktop):**
   * **Left — National / Selected Region PöpöMeter Card:** Big `0–100` visual gauge, playful tier message (*"Tea & Wool Socks"*), FMI Weather Context badge (*"-7°C • Cold & dry air"*), and **"Show the Math"** button.
   * **Right — Interactive Finland Map (`hyvinvointialueet`):** Choropleth colored by each region's PöpöMeter score (Green / Yellow / Orange / Red). Hover shows tooltip; click locks the dashboard onto that region (with a quick *"Back to All Finland"* reset).
4. **"Flu is Coming" Radar Strip:** Highlight cards for active early-warning alerts (wastewater lead-time spikes & top rising region).
5. **12-Week Trend & Pathogen Explorer:** Pathogen selector tabs (`All / Combined`, `Influenza A`, `Influenza B`, `RSV`, `SARS-CoV-2`) rendering a responsive dual-axis chart comparing **Wastewater Viral Load** vs. **Clinical Incidence per 100k** (with optional temperature overlay).
6. **Footer:** Mandatory **THL** and **FMI** CC-BY-4.0 attribution, disclaimer (*informational surveillance tool, not medical advice*), and open-source MIT license note.

---

## 10. Detailed Step-by-Step Milestones (M0 – M7)

> **Reminder:** Milestones **0 through 6** run **100% free on your Mac**. Do **not** purchase the VPS until Milestone 7.

---

### Milestone 0: Local Environment Check & Live Data Discovery Spike
* **Goal:** Verify your local macOS dev tools and inspect the *actual* live responses from all 4 external APIs before designing a single database column.
* **What You Will Learn:**
  * Installing/using `uv` for fast Python environments.
  * Inspecting real REST, JSON-stat (THL Cube), and OGC WFS XML (FMI) APIs using `httpx`.
  * Why real data engineering always starts with upstream schema discovery.
* **Concrete Tasks:**
  1. Check local installations of `python3`, `uv`, `docker`, `node`/`npm`, and `git` (install anything missing via Homebrew/official installers).
  2. Write a small exploratory script `scripts/explore_apis.py` to query:
     * **THL Sotkanet:** `https://sotkanet.fi/rest/1.1/regions` (find *hyvinvointialue* codes) and population indicator IDs.
     * **THL Sampo / Open Data Cube:** Verify current Infectious Diseases Register endpoints, available pathogens (Influenza A/B, RSV, SARS-CoV-2), region granularity, and `<5` suppression format.
     * **THL Wastewater Surveillance:** Verify current published CSV/API endpoint, wastewater treatment plants list, units, and update cadence.
     * **FMI Open Data WFS:** Query daily weather observations (`fmi::observations::weather::daily::simple` or `timevaluepair`) for a sample Finnish station (e.g., Helsinki Kaisaniemi).
  3. Save small sample responses to `tests/fixtures/` (these will later double as offline test fixtures!) and write **`docs/data_sources.md`** documenting exact URLs, column meanings, and quirks discovered.
* **Key Files:** `pyproject.toml` (minimal initial setup), `scripts/explore_apis.py`, `docs/data_sources.md`, `tests/fixtures/*`.
* **Verification (Local, €0):** `uv run python scripts/explore_apis.py` prints real live data summaries from all 4 sources without errors, and `docs/data_sources.md` records every confirmed endpoint and quirk.

---

### Milestone 1: Repo Scaffold & Thin Vertical Slice (Sotkanet + THL Clinical → Postgres → FastAPI)
* **Goal:** Get your first end-to-end working pipeline running locally in Docker: real THL data flowing into layered PostgreSQL schemas and served by FastAPI.
* **What You Will Learn:**
  * Running PostgreSQL 16 cleanly with `docker-compose.yml`.
  * Writing `pydantic` v2 models for strict API ingestion validation.
  * Implementing idempotent SQL `UPSERT` (`INSERT ... ON CONFLICT DO UPDATE`) in `psycopg` v3.
  * Structuring a layered SQL warehouse (`raw` → `staging` → `analytics`) and exposing it via FastAPI `/docs`.
* **Concrete Tasks:**
  1. Initialize clean repo structure: `pyproject.toml`, `.env.example`, `.gitignore`, `docker-compose.yml` (Postgres 16 service with persistent local volume), `src/config.py`.
  2. Create SQL schema files (`001_schemas.sql`, `010_raw_tables.sql`, `020_staging_views.sql`, `030_analytics_tables.sql`) and `src/db/migrations.py`.
  3. Build `src/ingestion/sotkanet.py` (regions + populations) and `src/ingestion/thl_sampo.py` (clinical cases for our target pathogens) with `pydantic` validation.
  4. Build `src/transforms/runner.py` to compute `staging.clinical_weekly` and initial `analytics.regional_weekly_metrics` (cases + per-100k incidence).
  5. Build `src/cli.py` (`init-db`, `run-etl`) and minimal `src/api/main.py` with `GET /api/v1/regions` and `GET /api/v1/pathogens/{code}/trends`.
* **Key Files:** `docker-compose.yml`, `pyproject.toml`, `src/config.py`, `src/db/*`, `src/ingestion/sotkanet.py`, `src/ingestion/thl_sampo.py`, `src/transforms/*`, `src/api/main.py`, `src/api/routes/regions.py`, `src/api/routes/pathogens.py`.
* **Verification (Local, €0):**
  * `docker compose up -d postgres` succeeds.
  * `uv run python -m src.cli init-db` & `run-etl` populates `raw`, `staging`, and `analytics` with real THL data; running `run-etl` a **second time** produces zero duplicate rows.
  * `uv run uvicorn src.api.main:app --reload` serves live JSON at `http://localhost:8000/docs`.

---

### Milestone 2: THL Wastewater, Catchment Mapping, PöpöMeter & Early-Warning Engine
* **Goal:** Add PöpöRadar's signature differentiator—wastewater viral load, transparent PöpöMeter (0–100), "Flu is Coming" alerts, and "Show the Math".
* **What You Will Learn:**
  * Joining disparate geographic granularities (treatment plant catchments → *hyvinvointialueet*) safely with fallback logic.
  * Writing clean, testable domain analytics in Python/SQL (rolling baselines, z-scores, week-over-week acceleration).
  * Designing transparent, inspectable API methodology contracts.
* **Concrete Tasks:**
  1. Build `src/ingestion/thl_wastewater.py` + `raw.ref_wastewater_region_map` mapping plants to *hyvinvointialueet*.
  2. Update `staging.wastewater_weekly` and `analytics.regional_weekly_metrics` to align wastewater and clinical weeks side-by-side.
  3. Implement `src/analytics/popometer.py` (0–100 score, 4 tiers, wastewater-present vs. clinical-only fallback weights, sub-score breakdown).
  4. Implement `src/analytics/early_warning.py` ("Flu is Coming" alert generator producing bilingual EN/FI messages).
  5. Expose `GET /api/v1/meter`, `GET /api/v1/regions/{region_code}`, `GET /api/v1/alerts`, and `GET /api/v1/methodology`.
* **Key Files:** `src/ingestion/thl_wastewater.py`, `src/analytics/popometer.py`, `src/analytics/early_warning.py`, `src/api/routes/meter.py`, `src/api/routes/alerts.py`, `src/api/routes/methodology.py`.
* **Verification (Local, €0):**
  * `GET /api/v1/meter` returns realistic 0–100 scores for all Finnish regions + national `FI` with component sub-scores.
  * `GET /api/v1/methodology` accurately reflects all weights, tier boundaries, and CC-BY-4.0 sources.

---

### Milestone 3: FMI Open Data Weather Integration & Environmental Context Badges
* **Goal:** Integrate live Finnish Meteorological Institute (FMI) weather data into v1.0 so viral trends appear alongside temperature and humidity context.
* **What You Will Learn:**
  * Parsing OGC WFS XML/GML responses cleanly in Python (`lxml`).
  * Handling daily meteorological time series → ISO weekly regional aggregates.
  * Computing derived environmental indicators (e.g., absolute humidity from temp + RH) and communicating correlation responsibly.
* **Concrete Tasks:**
  1. Build station-to-region reference mapping (1–2 reliable FMI synoptic stations per *hyvinvointialue*).
  2. Build `src/ingestion/fmi_weather.py` to fetch daily temperature (mean/min) and relative humidity for the past N weeks idempotently into `raw.fmi_weather_daily`.
  3. Add `staging.weather_weekly` and integrate `temp_avg_c` / `rh_avg_pct` into `analytics.regional_weekly_metrics`.
  4. Implement `src/analytics/weather_context.py` generating bilingual environmental context badges attached to `/api/v1/regions/{code}` and `/api/v1/alerts`.
* **Key Files:** `src/ingestion/fmi_weather.py`, `src/analytics/weather_context.py`, updated SQL transforms & API response schemas.
* **Verification (Local, €0):**
  * ETL pulls live FMI observations into Postgres without errors.
  * `/api/v1/regions/01` (or Uusimaa code) and `/api/v1/alerts` include accurate latest temperature, humidity, and bilingual weather context badge.

---

### Milestone 4: Observability (`ops`), Comprehensive `pytest` Suite, `ruff` & GitHub Actions CI
* **Goal:** Harden the backend into true production-grade software engineering before building the React UI.
* **What You Will Learn:**
  * Writing fast, deterministic unit tests using saved fixtures (no flaky network calls in CI).
  * Writing integration tests against a real PostgreSQL container.
  * Configuring `ruff` and **GitHub Actions** CI/CD pipelines.
* **Concrete Tasks:**
  1. Add `ops.pipeline_runs` and `ops.quality_checks` (`src/analytics/quality_checks.py`): verify source freshness, expected ~22 regions, `0 <= score <= 100`, non-negative cases, and non-empty FMI rows.
  2. Build `GET /api/v1/health` returning live pipeline health and check statuses.
  3. Write unit tests (`tests/unit/`): Pydantic model parsing on saved fixtures (including `<5` suppression), PöpöMeter edge cases (missing wastewater, zero counts, extreme spikes), early-warning triggers, weather badge classification.
  4. Write integration tests (`tests/integration/`): ETL idempotency against Postgres + FastAPI endpoint contract tests via `TestClient`.
  5. Create `Dockerfile` (multi-stage Python image) and `.github/workflows/ci.yml` (runs `ruff check`, `ruff format --check`, `pytest` with Postgres service container, and `docker build`).
* **Key Files:** `src/analytics/quality_checks.py`, `src/api/routes/health.py`, `tests/**`, `Dockerfile`, `.github/workflows/ci.yml`.
* **Verification (Local, €0):**
  * `uv run ruff check .` and `uv run ruff format --check .` pass with 0 warnings.
  * `uv run pytest` passes 100% locally.
  * Pushing to GitHub turns the Actions CI badge green.

---

### Milestone 5: React Frontend Foundation (Vite + TypeScript + Tailwind + Core Views)
* **Goal:** Build a crisp, bilingual React application connected to your local FastAPI backend.
* **What You Will Learn:**
  * Scaffolding a modern `Vite + React + TypeScript + Tailwind CSS` project.
  * Writing a strictly typed API client (`fetch` + TypeScript interfaces matching FastAPI OpenAPI schemas).
  * Implementing clean, lightweight EN/FI internationalization (`i18n`) without heavy frameworks.
* **Concrete Tasks:**
  1. Initialize `frontend/` with Vite (`react-ts`), install Tailwind CSS, and configure `frontend/.env.example` (`VITE_API_URL=http://localhost:8000`).
  2. Build `src/api/types.ts` and `src/api/client.ts`.
  3. Implement `src/i18n/en.json`, `src/i18n/fi.json`, and `useTranslation` hook + Header EN/FI toggle.
  4. Build `Header`, `PipelineStatusBar` (wired to `/api/v1/health`), `PopoMeterCard` (0–100 gauge + tier + FMI weather badge), `EarlyWarningBanner`, `MethodologyDrawer` ("Show the Math"), and `AttributionFooter` (THL + FMI CC-BY-4.0).
* **Key Files:** `frontend/package.json`, `frontend/src/api/*`, `frontend/src/i18n/*`, `frontend/src/components/{Header,PipelineStatusBar,PopoMeterCard,EarlyWarningBanner,MethodologyDrawer,AttributionFooter}.tsx`.
* **Verification (Local, €0):**
  * `npm run dev` renders the dashboard at `http://localhost:5173` powered by live local FastAPI data.
  * Switching EN ↔ FI translates all UI strings and alert messages cleanly.
  * `npm run build` and `tsc --noEmit` succeed with zero TypeScript errors.

---

### Milestone 6: Interactive Finland Map, 12-Week Trend Charts & UI Polish
* **Goal:** Make the dashboard genuinely memorable, playful, and smooth across desktop and mobile.
* **What You Will Learn:**
  * Rendering interactive geographic GeoJSON/SVG choropleth maps in React without heavy mapping overhead.
  * Building responsive multi-series data visualizations (wastewater vs. clinical + temperature context) with clear scientific legends.
  * Responsive Tailwind layout polish and frontend CI integration.
* **Concrete Tasks:**
  1. Source/prepare a clean, lightweight GeoJSON of Finland's *hyvinvointialueet* (`frontend/public/data/finland_regions.geojson`) with matching `region_code` keys.
  2. Build `FinlandMap.tsx`: color-coded by live PöpöMeter tier, hover tooltip (region name, score, tier), click-to-select region (updates `PopoMeterCard`, `PathogenTrendChart`, and `RegionDetailPanel`), plus *"Reset to All Finland"* button.
  3. Build `PathogenTrendChart.tsx` using `Recharts` (or `ECharts`): pathogen tabs (`Influenza A`, `Influenza B`, `RSV`, `SARS-CoV-2`), dual series showing **Wastewater Viral Load** vs. **Clinical Incidence per 100k**, plus subtle visual markers for `<5` suppressed clinical weeks and weekly temperature.
  4. Build `RegionDetailPanel.tsx`: top active pathogens in selected county, 12-week trend summary, and regional weather context.
  5. Add frontend typecheck & `npm run build` step to `.github/workflows/ci.yml`.
* **Key Files:** `frontend/public/data/finland_regions.geojson`, `frontend/src/components/{FinlandMap,PathogenTrendChart,RegionDetailPanel}.tsx`, `frontend/src/pages/Dashboard.tsx`, `.github/workflows/ci.yml`.
* **Verification (Local, €0):**
  * Clicking any county on the Finland map updates the score gauge, weather badge, active alerts, and 12-week chart smoothly.
  * Mobile viewport check (e.g., 375px width in browser DevTools) shows zero horizontal overflow or overlapping labels.
  * Full local end-to-end smoke test passes (`docker compose` Postgres + FastAPI + Vite build).

---

### Milestone 7: Production Deployment (Hetzner VPS + Vercel) & Portfolio README
* **Goal:** Ship PöpöRadar live at `https://poporadar.duru.fi` with automated HTTPS, daily ETL updates, and a recruiter-ready `README.md`.
* **What You Will Learn:**
  * Provisioning and securing an Ubuntu Linux cloud VM (SSH keys, UFW firewall, Docker).
  * Configuring **Caddy** as a zero-config automatic HTTPS reverse proxy (`api.poporadar.duru.fi`).
  * Scheduling reliable production ETL jobs with logging and deploying React SPAs on Vercel with custom DNS.
* **Concrete Tasks:**
  1. **Now (and only now)** provision a ~€4.50/month **Hetzner Cloud VPS** in **Helsinki (`hel1`)**.
  2. Configure DNS records on `duru.fi`:
     * `poporadar.duru.fi` → Vercel
     * `api.poporadar.duru.fi` → Hetzner VPS IPv4
  3. Deploy backend stack via `docker-compose.prod.yml` (`postgres` + `api` + `caddy` for automatic Let's Encrypt TLS) and configure a daily cron / systemd timer running `run-etl`.
  4. Deploy `frontend/` to **Vercel** pointing `VITE_API_URL=https://api.poporadar.duru.fi`, and verify CORS (`ALLOWED_ORIGINS=https://poporadar.duru.fi`).
  5. Write a sharp, portfolio-grade **`README.md`**: live site badge, architecture diagram, tech stack summary, local 1-command quickstart, methodology overview, and THL/FMI CC-BY-4.0 attribution.
* **Key Files:** `docker-compose.prod.yml`, `Caddyfile`, `README.md`.
* **Verification (Live):**
  * `https://poporadar.duru.fi` loads fast over HTTPS with live Finnish data and working map/charts.
  * `https://api.poporadar.duru.fi/docs` displays interactive OpenAPI documentation.
  * `https://api.poporadar.duru.fi/api/v1/health` reports `status: "ok"` and recent sync timestamp.

---

## 11. Post-MVP Roadmap (v1.1+ — Great for Ongoing GitHub Activity)

Once v1.0 is live on the internet, you can add high-value upgrades in small, clean PRs while actively applying for jobs:

1. **`dbt Core` Migration:** Convert `src/transforms/sql/` into a `dbt` project (`models/staging/`, `models/marts/`, `schema.yml` tests) to add explicit Analytics Engineering / `dbt` lineage docs to your CV.
2. **Short-Term Forecasting (2-Week Horizon):** Train a transparent statistical/ML model (`scikit-learn` / `LightGBM`) using lagged wastewater viral load + FMI temperature/humidity to project clinical trends with 80%/95% confidence bands.
3. **Weekly Regional Badges & Gamification:** Auto-generated weekly badges (*"Calmest Region This Week"*, *"Fastest Rising Trend"*, *"Wastewater Watchlist"*) and the optional **"Guess the Spike"** historical THL mini-quiz.
4. **Weekly Digest Bot:** Optional Telegram or Email weekly summary (*"Your Uusimaa PöpöRadar Weekly Briefing"*).

---

## 12. Step-by-Step Working Agreement

To make sure you genuinely understand and own every piece of this codebase:
1. **One milestone (or sub-step) at a time:** We explain *why* a tool or pattern is used before writing it, then verify it together locally.
2. **Small, meaningful git commits:** Every working sub-step gets a clean commit (`feat(ingestion): add sotkanet region extractor`, etc.) so your GitHub commit history looks like a disciplined professional engineer's repo.
3. **Real data checks early:** We never guess an API schema—Milestone 0 inspects the live payloads first, and Milestone 4 freezes representative fixtures for fast offline testing.
