-- Observability & data-quality tracking tables

CREATE TABLE IF NOT EXISTS ops.pipeline_runs (
    run_id BIGSERIAL PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    status TEXT NOT NULL,
    rows_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS ops.quality_checks (
    check_id BIGSERIAL PRIMARY KEY,
    run_id BIGINT REFERENCES ops.pipeline_runs (run_id) ON DELETE CASCADE,
    check_name TEXT NOT NULL,
    status TEXT NOT NULL,
    observed_value TEXT NOT NULL,
    details TEXT,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
