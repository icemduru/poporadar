# PöpöRadar — €0/month Production Deployment Guide (Milestone 7B)

This guide deploys **PöpöRadar** live at **`https://poporadar.duru.fi`** for **€0/month** using:
* **Vercel (Free Hobby):** Hosts both the Vite/React frontend (`/`) and the FastAPI backend (`/api/v1/*`, `/docs`) on the same domain.
* **Neon (Free Tier):** Hosts PostgreSQL 16 in Europe (`eu-central-1` Frankfurt, 500 MB free).
* **GitHub Actions (Free for Public Repos):** Runs the daily THL + FMI ETL pipeline (`Daily ETL Sync`).

---

## Step 1: Create the GitHub Repository & Push

1. Go to **https://github.com/new** and create a new **public** repository named **`poporadar`** under `icemduru` (do **not** initialize with a README or `.gitignore`—we already have them locally).
2. From `/Users/iduru/Documents/cem_tools/poporadar`, push your local commit:
   ```bash
   git remote add origin https://github.com/icemduru/poporadar.git
   git push -u origin main
   ```
3. Open **https://github.com/icemduru/poporadar/actions** and watch the **CI** workflow (`backend-ci` + `frontend-ci`) turn green!

---

## Step 2: Create a Free Neon PostgreSQL 16 Database

1. Sign up / log in at **https://neon.tech** (free, no credit card required).
2. Create a project named `poporadar`:
   * **Postgres version:** `16`
   * **Region:** `AWS Europe (Frankfurt) — eu-central-1`
3. Copy the **Connection string** (`DATABASE_URL`), which looks like:
   ```text
   postgresql://neondb_owner:...@ep-xxxx.eu-central-1.aws.neon.tech/neondb?sslmode=require
   ```

---

## Step 3: Populate Neon via GitHub Actions (`Daily ETL Sync`)

1. In your GitHub repo (`icemduru/poporadar`), go to **Settings → Secrets and variables → Actions → New repository secret**.
2. Add a secret named **`DATABASE_URL`** with your Neon connection string.
3. Go to the **Actions** tab → select **Daily ETL Sync** → click **Run workflow** (`main`).
4. In ~25 seconds, GitHub Actions will create all 4 schemas (`raw`, `staging`, `analytics`, `ops`), ingest live THL + Sotkanet + Wastewater + FMI data, and verify all 7 quality checks. From now on, it will automatically run every morning at `06:00 UTC`.

---

## Step 4: Deploy to Vercel & Connect `poporadar.duru.fi`

1. Go to **https://vercel.com/new** and import **`icemduru/poporadar`**.
2. Keep the Root Directory as `.` (the root [`vercel.json`](../vercel.json) automatically builds `frontend/` and routes `/api/*` + `/docs` to `api/index.py`).
3. Under **Environment Variables**, add:
   * `DATABASE_URL` = your Neon connection string
   *(Note: do **not** set `VITE_API_URL`—in production builds the frontend automatically calls same-origin `/api/v1/*`!)*
4. Click **Deploy**.
5. Once deployed, verify:
   * `https://<your-vercel-url>/` (interactive Finland map & dashboard)
   * `https://<your-vercel-url>/docs` (live FastAPI Swagger UI)
   * `https://<your-vercel-url>/api/v1/health` (`status: "ok"`)
6. In Vercel **Project Settings → Domains**, add **`poporadar.duru.fi`** and add the `CNAME` record Vercel shows to your `duru.fi` DNS settings.
