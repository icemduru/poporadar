# PöpöRadar — Project Specification & AI Agent Guide

> **Purpose:** Master specification and context document for an AI coding agent. Use this file to guide architecture, data pipelines, API design, UI/UX decisions, and milestone execution for **PöpöRadar**.

---

## 1. Vision & Career Objective

**PöpöRadar** is a modern, open-source, bilingual (EN/FI) public health surveillance and early-warning platform for Finland. Built by a bioinformatician (PhD, 10 years of HPC/Linux/Python/R experience) transitioning into the Finnish IT, Data Engineering, and Health-Tech sector, the project is designed to be both a genuinely useful public tool and a **portfolio-grade engineering showcase**.

### Skills Demonstrated to Finnish Tech Employers
* **Data Engineering:** Multi-source automated API ingestion (THL + FMI), strict schema validation (`pydantic`), and layered SQL modeling (`PostgreSQL`).
* **Software Engineering:** Modular Python 3.12+, type hints, unit/integration testing (`pytest`), linting (`ruff`), and a documented public REST API (`FastAPI`).
* **DevOps & Cloud/Self-Hosting:** `Docker`, `docker-compose`, `GitHub Actions` CI/CD, and live 24/7 deployment (e.g., Raspberry Pi or cloud VM behind `poporadar.duru.fi`).
* **Analytics & Product Craft:** Transparent statistical scoring, wastewater-to-clinical lead-time analysis, weather correlation, and a genuinely playful, memorable web UI.

---

## 2. Competitive Landscape & How PöpöRadar Differentiates

There is an existing Finnish site, **https://tautitutka.com/**, which displays daily clinical case counts, a disease burden index, and basic forecasts from THL. **PöpöRadar is intentionally designed to go far beyond it—better engineered, more valuable data, more transparent, and much more engaging:**

| Dimension | Tautitutka.com | **PöpöRadar** |
| :--- | :--- | :--- |
| **Data Depth** | Primarily clinical lab-confirmed cases (which lag behind real outbreaks since most people don't get tested). | **Multi-source fusion:** Combines **THL Wastewater Surveillance** (early biological signal) + **THL Clinical Register** + **FMI Weather Data** (temperature/humidity triggers) + **Sotkanet** population denominators. |
| **Openness & Transparency** | Closed-source, ad-supported website; no public API or inspectable math. | **100% Open-Source & Transparent:** Public GitHub repo, public `FastAPI` REST API (Swagger docs), open SQL/scoring formulas, and live pipeline health status. |
| **Language & Audience** | Finnish-only. | **Bilingual (English & Finnish):** Accessible to everyone living in Finland as well as international tech leads and recruiters. |
| **User Experience** | Static, news/portal feel with ads. | **Clean, fast, ad-free, and playful:** Interactive Finland map, "Sickness Meter", "Flu is Coming" early warnings, wastewater lead-time charts, and fun gamified touches. |

---

## 3. Open Data Sources (Free, CC-BY-4.0, Zero GDPR Risk)

All datasets are public, aggregated statistical data with no personal identifiers:

1. **THL Wastewater Surveillance Data (The Early-Warning Star):**
   * Viral load monitoring (SARS-CoV-2, Influenza A/B, RSV) across Finnish wastewater treatment plants. Acts as a 1–2 week leading indicator before clinical cases peak.
2. **THL Infectious Diseases Register (Sampo Cube API):**
   * Weekly and monthly confirmed case counts by pathogen, wellbeing services county (*hyvinvointialue*), age group, and sex.
3. **THL Sotkanet REST API (`https://sotkanet.fi/rest/1.1/...`):**
   * Official Finnish region metadata (`regions`) and regional population denominators (`indicators`) for accurate **per-100,000 incidence rates**.
4. **FMI (Finnish Meteorological Institute) Open Data API:**
   * Regional temperature and humidity data to correlate cold/dry winter spells with respiratory virus surges.

### Mandatory Attribution & Transparency
* Every page and API response must credit **THL** and **FMI** under **CC-BY-4.0**.
* No "black box" numbers: users can click **"Show the Math"** on any index or alert to see the exact formula, raw source timestamps, and API links.

---

## 4. Playful, Interactive & Gamified Web Features

PöpöRadar should feel like a modern Finnish public-utility app with real personality—informative, light-hearted, and fun to check every week—while staying 100% scientifically honest.

### A. The PöpöMeter (Sickness Index: 0–100)
A transparent, region-by-region and national score combining wastewater viral trends, per-100k clinical incidence, and week-over-week acceleration:
* **0–25 (Green):** *All Clear* — Normal baseline; enjoy the fresh air.
* **26–50 (Yellow):** *Sniffle Watch* — Mild seasonal uptick starting.
* **51–75 (Orange):** *Tea & Wool Socks* — Elevated viral activity; wash your hands.
* **76–100 (Red):** *Peak Wave* — High circulation across the region; extra caution advised.

### B. "Flu is Coming" Early-Warning Radar
* **Wastewater Lead-Time Alert:** Highlights when wastewater viral load is rising *before* clinical cases spike—e.g., *"Heads up, Uusimaa: Influenza A wastewater levels jumped +45% this week. Expect clinical cases to rise in ~1–2 weeks."*
* **Weather Context Badge:** Pairs the viral trend with FMI weather (e.g., *"Dry sub-zero air (-12°C) favors respiratory spread this week"*).
* **Short-Term Trend Forecast:** 2–4 week projected trend band with clear confidence intervals and a transparent statistical disclaimer.

### C. Gamification & Memorable Touches
* **Interactive Finland Map:** Click any wellbeing services county (*hyvinvointialue*) to inspect its live PöpöMeter, top 3 active pathogens, wastewater trend, and 12-week sparkline.
* **Weekly Regional Badges:** Fun, auto-generated weekly highlights such as *"Calmest Region This Week"*, *"Fastest Rising Trend"*, and *"Wastewater Watchlist"*.
* **Pathogen Spotlight:** A weekly card featuring the most active bug with a quick, plain-language note on its typical Finnish seasonality.
* **"Guess the Spike" Mini-Quiz (Optional Polish):** A small interactive widget using real historical THL data (e.g., *"Which winter had the sharpest RSV peak in Finland since 2018?"*) to make the site memorable for visitors and hiring managers.

### D. Live Engineering & Transparency Panel
* **Pipeline Health Indicator:** A sleek status bar showing *"Last THL/FMI sync: [timestamp]"*, total rows processed, and automated data-quality check status (green/yellow/red).
* **Open API Link:** Direct link to `/docs` (FastAPI Swagger UI) so technical visitors can test live endpoints in one click.

---

## 5. Technical Architecture & Repo Structure

### Tech Stack
* **Language:** Python 3.12+
* **Ingestion & Validation:** `httpx`, `pydantic` (or `pandera`)
* **Database:** PostgreSQL 16 (layered schemas: `raw`, `staging`, `analytics`)
* **Backend API:** `FastAPI` + `uvicorn` (auto-generated OpenAPI/Swagger docs)
* **Analytics / Modeling:** `pandas` / `polars`, `scipy` / `scikit-learn`
* **Frontend:** Fast, clean, mobile-friendly web UI (e.g., Vite/React, Next.js, or HTMX + Chart.js/Leaflet—prioritize crisp visual polish and simplicity)
* **DevOps:** `Docker`, `docker-compose`, `GitHub Actions` (`ruff`, `pytest`, Docker build)

### Target Repository Structure
```text
poporadar/
├── .github/workflows/ci.yml      # Linting (ruff), tests (pytest), Docker build
├── docker-compose.yml            # Postgres + Ingestion/ETL + API + Frontend
├── Dockerfile                    # Multi-stage Python container
├── pyproject.toml                # Dependencies, ruff & pytest config
├── .env.example                  # Environment variable template
├── README.md                     # Architecture diagram, setup, live link, attribution
├── src/
│   ├── ingestion/                # THL Wastewater, Sampo, Sotkanet & FMI extractors
│   ├── transforms/               # Layered SQL scripts (raw -> staging -> analytics)
│   ├── analytics/                # PöpöMeter scoring, wastewater lead-time & surge alerts
│   └── api/                      # FastAPI routes (/regions, /pathogens, /meter, /alerts)
├── frontend/                     # Interactive bilingual (EN/FI) dashboard
└── tests/                        # Unit & integration tests (pytest)
```

---

## 6. 4-Week MVP Timeline

| Week | Milestone | Concrete Deliverables |
| :--- | :--- | :--- |
| **Week 1** | **Foundation & Multi-Source Ingestion** | Initialize repo, `docker-compose.yml` (PostgreSQL), `pyproject.toml`. Build idempotent Python extractors + `pydantic` validation for THL Sotkanet (regions/pop), THL Sampo (clinical), and THL Wastewater into `raw` tables. |
| **Week 2** | **SQL Layer, Weather & PöpöMeter** | Add FMI weather extractor. Build `staging` and `analytics` SQL models (per-100k incidence, 4-week rolling averages, z-scores). Implement the transparent **PöpöMeter (0–100)** and **"Flu is Coming"** surge detector. |
| **Week 3** | **FastAPI, Tests & CI/CD** | Build documented REST endpoints (`/regions`, `/pathogens`, `/meter`, `/alerts`, `/methodology`, `/health`). Write `pytest` unit/integration tests and configure `GitHub Actions` (`ruff` + `pytest` + Docker build). |
| **Week 4** | **Playful UI, Deploy & Polish** | Build the bilingual EN/FI dashboard (Finland map, PöpöMeter, early-warning cards, transparency drawer, pipeline status). Deploy live (Raspberry Pi or cloud VM), write a sharp `README.md` with an architecture diagram, and publish. |

---

## 7. Post-MVP Evolution Roadmap

* **Phase 2 (ML Forecasting):** Train a `scikit-learn` / `LightGBM` model using historical wastewater + FMI weather features to predict clinical peaks 2 weeks ahead.
* **Phase 3 (Modern Data Stack):** Migrate SQL transforms to **`dbt Core`** with automated `dbt test` data-quality checks and lineage documentation.
* **Phase 4 (Cloud & Alerts):** Deploy to **Microsoft Azure** (Container Apps + Azure PostgreSQL) to showcase cloud architecture, and add an optional weekly **Telegram / Email digest** (*"Your weekly Uusimaa PöpöRadar"*).

---

## 8. Guidelines for the AI Coding Agent

1. **Engineering quality first:** Clean, typed, tested code with a working `docker compose up` always beats a bloated prototype.
2. **Idempotent pipelines:** Every ingestion and SQL transform must be safe to re-run without duplicating data (`UPSERT` / `ON CONFLICT` or clean staging rebuilds).
3. **Zero hardcoded secrets:** Use `.env` / environment variables with a committed `.env.example`.
4. **Meaningful tests:** Focus `pytest` on API payload validation, PöpöMeter edge cases (zero counts, missing weeks), and FastAPI endpoint contracts.
5. **Keep docs in sync:** Update `README.md` and FastAPI docstrings at every milestone.