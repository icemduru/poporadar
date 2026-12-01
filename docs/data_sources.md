# PöpöRadar — Verified Open Data Sources (Milestone 0 Discovery)

> **Verified on:** 2026-12-01  
> **Discovery Script:** [`scripts/explore_apis.py`](../scripts/explore_apis.py)  
> **Sample Fixtures:** `tests/fixtures/`  
> **License & Attribution:** All 4 sources are published under **CC-BY-4.0** (THL & Finnish Meteorological Institute). Every API response and frontend footer must credit **THL** and **FMI**.

---

## Important Cross-Cutting HTTP Finding
* **THL `User-Agent` requirement:** THL (`sampo.thl.fi` and `thl.fi/episeuranta/...`) rejects default Python client `User-Agent` headers (such as bare `python-httpx/...`) with **HTTP 403**. Always pass an explicit descriptive `User-Agent` header (e.g., `PopoRadar/0.1`).

---

## 1. THL Sotkanet REST API (Regions & Population Denominators)

* **Regions Endpoint:** `GET https://sotkanet.fi/rest/1.1/regions`
* **Population Endpoint:** `GET https://sotkanet.fi/rest/1.1/json?indicator=127&years=2023&years=2024&years=2025&genders=total`
* **Format:** JSON array
* **Verified Findings:**
  * Returns `540` total region objects across `15` categories (`HYVINVOINTIALUE`: `23`, `MAA`: `1`, `KUNTA`: `308`, etc.).
  * Each `HYVINVOINTIALUE` entry includes `id` (Sotkanet internal integer, e.g., `961`), `code` (string `'01'`..`'23'`/`'90'` etc.), and bilingual `title.fi` / `title.en`.
  * `MAA` (`id=658`, `code="358"`) represents `"Whole country"` / `"Koko maa"`.
  * Indicator `127` (*Population at year-end*) returns annual populations (`2023`, `2024`, `2025` verified; 24 rows/year covering all 23 `HYVINVOINTIALUE` + `MAA`).
* **Fixture:** `tests/fixtures/sotkanet_regions_sample.json`

---

## 2. THL Sampo — National Infectious Diseases Register (Weekly Clinical Cases)

* **Dimensions Metadata (JSONP):** `GET https://sampo.thl.fi/pivot/prod/en/ttr/casesweek/fact_ttr_casesweek.dimensions.json`
  * Wrapped in `thl.pivot.loadDimensions([...])` — strip JSONP wrapper to parse as JSON.
* **Data Slice Endpoint (JSON-stat 2.0):** `GET https://sampo.thl.fi/pivot/prod/en/ttr/casesweek/fact_ttr_casesweek.json`
  * Example weekly query: `?row=hva-841988L&column=yearweek-<sid1>.<sid2>...&filter=nidrreportgroup-<microbe_sid>`
* **Dimensions (`4`):**
  1. `nidrreportgroup` (25 reporting groups):
     * `877942` (`1140`): **Influenza A**
     * `877733` (`1150`): **Influenza B**
     * `877997` (`1170`): **RSV**
     * `877943` (`2801`): **Coronavirus SARS-CoV-2**
     * *(Also includes `Influenza` total `877719`, `Adenovirus`, `Rhinovirus`, `Mycoplasma`, `Metapneumovirus`, `Parainfluenza virus`, etc.)*
  2. `yearweek`: Years `2018` through `2026`, with ISO week leaf nodes (`code`: `"2026-W01"` .. `"2026-W49"`, verified up to `Year 2026 Week 49`).
  3. `hva`: Root `841988` (`hva1`, `"All Wellbeing services counties"`) + `23` county/area children (`hva2`..`hva24`, covering all 21 wellbeing counties + City of Helsinki + Åland).
  4. `measure`: `877837` (`Cases`), `931297` (`Incidence`), `433796` (`Population`).
* **Real-World Quirks Discovered:**
  * **Querying individual weeks:** Passing `yearweek-<year_sid>L` returns the 9 *year* totals; to fetch *weekly* rows, resolve the week `sid`s from `fact_ttr_casesweek.dimensions.json` and pass them dot-separated (`yearweek-1240004.1240342...`).
  * **No `<5` suppression in `casesweek`:** Small integer counts (`1`, `2`, `3`) appear directly in `dataset.value`! Omitted keys in the sparse `value` map represent zero/no reported cases.
  * **Region code mapping:** `hva` uses `hva2`..`hva24` (labels match Sotkanet bilingual names), so we map by normalized English/Finnish region name or explicit code mapping in `staging`.
* **Fixture:** `tests/fixtures/thl_ttr_cases_sample.json`

---

## 3. THL Wastewater Surveillance (Respiratory Viruses)

* **Source URL:** `GET https://www.thl.fi/episeuranta/jatevesi/wastewater_weekly_report.html`
* **Format:** Self-contained RMarkdown HTML (~14.2 MB) embedding `htmlwidget` JSON `<script type="application/json" data-for="...">` blocks (no standalone public JSON REST API exists for wastewater).
* **Structured Data Embedded Inside HTML:**
  * **Primary Sample Table (DT DataTable, `4,591` rows, updated `2026-11-23`):**
    * Columns: `['Date of sample', 'Treatment plant', 'Location of treatment plant', 'Number of residents', 'Inflow', 'Method', 'Uncertainties', 'Virus', 'Wastewater result from the sample', 'Normalized RNA count']`
    * **Viruses covered:** `Influenza A`, `Influenza B`, `SARS-CoV-2` (**Note:** `RSV` is tracked in THL clinical `casesweek`, not in the wastewater report).
    * **Detection categories:** `'Detected'`, `'Detected (low volume)'`, `'Not detected'`, `None`.
    * **Coverage:** `30` individual wastewater treatment plants across Finland (`Viikinmäki`/Helsinki, `Blominmäki` & `Suomenoja`/Espoo, `Kakolanmäki`/Turku, `Sulkavuori` & `Viinikanlahti`/Tampere, `Taskila`/Oulu, `Lehtoniemi`/Kuopio, `Nenäinniemi`/Jyväskylä, `Alakorkalo`/Rovaniemi, etc.) plus `'Aggregated'` national summary, spanning `2020-08-02` to `2026-11-23` (`415` sample dates).
  * **Secondary Estimate Table (`9,435` rows):**
    * Columns: `['Treatment plant', 'Date of reporting', 'Week of reporting', 'Virus', 'Cases, estimate']`.
* **Real-World Quirks Discovered:**
  * DT DataTable JSON stores `x.data` in **column-major** format (`data[col_idx][row_idx]`).
  * Treatment plants map to municipalities/catchments (not 1:1 with *hyvinvointialue* borders, and `Lotsbroverket` has `Location = None` → Åland/Mariehamn), requiring our explicit `raw.ref_wastewater_region_map` table in Milestone 2.
  * Some smaller *hyvinvointialueet* do not have a monitored treatment plant, so PöpöMeter must fall back cleanly to clinical + momentum weighting (`has_wastewater_data = false`).
* **Fixture:** `tests/fixtures/thl_wastewater_sample.json`

---

## 4. FMI Open Data WFS (Temperature & Relative Humidity)

* **Base URL:** `https://opendata.fmi.fi/wfs`
* **Format:** OGC WFS 2.0.0 XML (`BsWfs:BsWfsElement`)
* **Verified Stored Query:**
  * `storedquery_id=fmi::observations::weather::hourly::simple`
  * Parameters: `parameters=TA_PT1H_AVG,RH_PT1H_AVG` (hourly average air temperature in °C + hourly average relative humidity in %).
  * Example: `https://opendata.fmi.fi/wfs?service=WFS&version=2.0.0&request=getFeature&storedquery_id=fmi::observations::weather::hourly::simple&place=helsinki&starttime=...&endtime=...&parameters=TA_PT1H_AVG,RH_PT1H_AVG`
* **Real-World Quirks Discovered:**
  * `fmi::observations::weather::daily::simple` supports `tday`, `tmin`, `tmax`, `rrday`, but **rejects `rh` with HTTP 400**.
  * `fmi::observations::weather::simple` returns 10-minute intervals (~1.2 MB for 7 days in Helsinki).
  * **`fmi::observations::weather::hourly::simple`** returns both `TA_PT1H_AVG` and `RH_PT1H_AVG` cleanly in ~91 KB for 3 days, making it ideal for Milestone 3 ingestion and weekly aggregation.
* **Fixture:** `tests/fixtures/fmi_weather_sample.xml`
