# PöpöRadar — Finland Public Health & Wastewater Early-Warning Radar

[![CI](https://github.com/icemduru/poporadar/actions/workflows/ci.yml/badge.svg)](https://github.com/icemduru/poporadar/actions/workflows/ci.yml)
[![Daily ETL](https://github.com/icemduru/poporadar/actions/workflows/etl.yml/badge.svg)](https://github.com/icemduru/poporadar/actions/workflows/etl.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-OpenAPI-009688)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-336791)
![React + TypeScript](https://img.shields.io/badge/React-TypeScript%20%2B%20Vite-61dafb)
![License: MIT](https://img.shields.io/badge/License-MIT-slate)

**PöpöRadar** is an open-source, bilingual (**English / Finnish**) public health surveillance and early-warning platform for Finland. It fuses **THL wastewater viral surveillance** (a 1–2 week leading biological signal), **THL weekly clinical infectious disease cases**, **Sotkanet regional population denominators**, and **FMI weather observations** into a transparent, interactive web application and public REST API.

* **Live App:** `https://poporadar.duru.fi` *(launching via Vercel + Neon)*
* **Interactive API Docs:** `https://poporadar.duru.fi/docs`

---

## Architecture

```text
THL Sotkanet (JSON)   THL Sampo (JSON-stat)   THL Wastewater (HTML/DT)   FMI WFS (XML)
         \                     |                        |                     /
          +--------------------+------------------------+--------------------+
                               |
                Scheduled Batch ETL (Python 3.12 + httpx + Pydantic v2)
                Daily via GitHub Actions (.github/workflows/etl.yml)
                               |
                               v
              PostgreSQL 16 Layered Warehouse (Docker local / Neon prod)
                ├── raw.*        Idempotent UPSERT landing tables
                ├── staging.*    Canonical 24 regions, ISO weeks, per-100k rates
                ├── analytics.*  Rolling 4w averages, PöpöMeter (0-100), Alerts, Weather
                └── ops.*        Pipeline run history & 7 automated quality checks
                               |
                               v
                   FastAPI REST API (/api/v1/* + /docs)
                               |
                               v
            Vite + React + TypeScript + Tailwind + Recharts SPA
              ├── Interactive 23-region Finland Choropleth Map (Statistics Finland)
              ├── Plain-language Sickness Radar (PöpöMeter 0–100) + "Show the Math"
              ├── Dual-axis 12W / 26W Wastewater vs. Confirmed Cases Charts
              └── Early-Warning Radar & Bilingual EN/FI Toggle
```

---

## Key Engineering Highlights

* **Multi-Source Data Engineering:** Automated, idempotent ingestion (`ON CONFLICT DO UPDATE`) across 4 distinct upstream formats—REST JSON (Sotkanet), JSON-stat 2.0 cubes + JSONP metadata (THL Sampo `casesweek`), embedded HTML DataTables (THL Wastewater), and OGC WFS 2.0 XML (FMI hourly temperature & humidity).
* **Layered SQL Warehouse (`raw` → `staging` → `analytics` → `ops`):** Clean SQL views and PostgreSQL window functions (`AVG(...) OVER`, `LAG(...)`, `PERCENTILE_CONT(0.95)`) compute per-100k incidence, 4-week rolling averages, and week-over-week trends offline so the API serves precomputed rows in milliseconds.
* **Epidemiological Rigor & Transparency:**
  * Evaluates the latest **complete** ISO week to prevent partial-week reporting drops.
  * Per-pathogen `ln(1 + RNA)` normalization across SARS-CoV-2, Influenza A, and Influenza B, with graceful clinical-only fallback in regions without an active sentinel wastewater plant.
  * Magnus-Tetens absolute humidity ($\text{g/m}^3$) computed from FMI weather and framed strictly as non-causal environmental context.
  * Every PöpöMeter score is inspectable via **`/api/v1/methodology`** and the **"Show the Math"** drawer.
* **Testing, Linting & CI/CD:** Offline unit tests using frozen API fixtures (`tests/fixtures/`), PostgreSQL + FastAPI integration tests (`pytest`), `ruff` linting/formatting, TypeScript strict checking (`tsc --noEmit`), and Docker image builds automated in GitHub Actions.

---

## Local Quickstart (100% Free with Docker)

### Prerequisites
* [uv](https://docs.astral.sh/uv/) (Python 3.12+)
* Docker (e.g., [OrbStack](https://orbstack.dev/) or Docker Desktop)
* Node.js 22+

### 1. Start PostgreSQL 16 & Run the ETL Pipeline
```bash
cp .env.example .env
docker compose up -d postgres

uv sync
uv run python -m src.cli init-db
uv run python -m src.cli run-etl
uv run python -m src.cli inspect
```

### 2. Start the Backend API & Frontend
```bash
# Terminal 1: FastAPI (http://localhost:8000/docs)
uv run uvicorn src.api.main:app --reload

# Terminal 2: React Frontend (http://localhost:5173)
cd frontend && npm install && npm run dev
```

### 3. Run Quality Checks & Tests
```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -v
cd frontend && npm run typecheck && npm run build
```

---

## Public API Endpoints

| Endpoint | Description |
| :--- | :--- |
| `GET /api/v1/health` | Database connectivity, latest ETL sync timestamp, and 7 automated data-quality checks |
| `GET /api/v1/meter` | National (`FI`) and all 23 regions' latest PöpöMeter (`0–100`) scores |
| `GET /api/v1/regions` | Canonical Finnish wellbeing services counties + latest Sotkanet populations |
| `GET /api/v1/regions/{code}` | Full regional detail: PöpöMeter breakdown, FMI weather context, active viruses, and alerts |
| `GET /api/v1/pathogens/{code}/trends` | 12–156 week time series (clinical incidence, 4w rolling avg, wastewater RNA, temperature) |
| `GET /api/v1/alerts` | Active wastewater lead-time spikes and clinical surges (EN/FI) |
| `GET /api/v1/methodology` | Exact formulas, weights, tier boundaries, and source links |
| `GET /docs` | Interactive OpenAPI / Swagger UI |

---

## Open Data Sources & Attribution (CC-BY-4.0)

All datasets used by PöpöRadar are aggregated public open data with zero personal identifiers:
* **THL (Finnish Institute for Health and Welfare):** Sotkanet REST API, National Infectious Diseases Register (Sampo Weekly Cube), and Wastewater Surveillance Weekly Report — **CC-BY-4.0**.
* **FMI (Finnish Meteorological Institute):** Open Data WFS Hourly Weather Observations — **CC-BY-4.0**.
* **Statistics Finland (Tilastokeskus):** Wellbeing Services County Boundaries (`hyvinvointialue4500k`) — **CC-BY-4.0**.

*Disclaimer: PöpöRadar is an informational open-data visualization project and does not provide medical advice.*
