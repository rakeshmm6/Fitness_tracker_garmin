-- ═══════════════════════════════════════════════════════════
-- VitalPulse Database Schema
-- PostgreSQL 15+
-- ═══════════════════════════════════════════════════════════

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ───────────────────────────────────────
-- USERS
-- ───────────────────────────────────────
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    google_id       VARCHAR(255) NOT NULL UNIQUE,
    email           VARCHAR(320) NOT NULL UNIQUE,
    display_name    VARCHAR(255),
    avatar_url      TEXT,

    -- OAuth tokens (encrypted at rest via app-level encryption)
    access_token    TEXT,
    refresh_token   TEXT,
    token_expires_at TIMESTAMPTZ,

    -- App metadata
    timezone        VARCHAR(64) DEFAULT 'UTC',
    onboarded_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_users_google_id ON users(google_id);
CREATE INDEX idx_users_email ON users(email);

-- ───────────────────────────────────────
-- DAILY HEALTH METRICS (raw synced data)
-- ───────────────────────────────────────
CREATE TABLE daily_health_metrics (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date            DATE NOT NULL,

    -- Activity
    steps           INTEGER,
    calories_burned REAL,           -- total kcal
    active_minutes  INTEGER,

    -- Heart Rate
    resting_hr      REAL,           -- bpm
    average_hr      REAL,           -- bpm

    -- Sleep
    sleep_minutes   REAL,           -- total sleep duration
    deep_sleep_pct  REAL,           -- 0.0–1.0 (percentage as decimal)
    rem_sleep_pct   REAL,           -- 0.0–1.0
    light_sleep_pct REAL,           -- 0.0–1.0

    -- Sync metadata
    data_quality    VARCHAR(20) DEFAULT 'full',   -- 'full', 'partial', 'missing'
    synced_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    raw_payload     JSONB,          -- store original Google Fit response for debugging

    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_user_date UNIQUE (user_id, date)
);

CREATE INDEX idx_metrics_user_date ON daily_health_metrics(user_id, date DESC);
CREATE INDEX idx_metrics_date ON daily_health_metrics(date DESC);

-- ───────────────────────────────────────
-- READINESS SCORES (computed)
-- ───────────────────────────────────────
CREATE TABLE readiness_scores (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date                DATE NOT NULL,

    -- Final score
    score               REAL NOT NULL,              -- 0–100 (after EMA smoothing)
    raw_score           REAL NOT NULL,              -- 0–100 (before smoothing)

    -- Component breakdown (for UI drill-down)
    sleep_recovery      REAL NOT NULL DEFAULT 0,    -- 0–45
    baseline_bonus      REAL NOT NULL DEFAULT 0,    -- 0–10
    activity_penalty    REAL NOT NULL DEFAULT 0,    -- 0–30
    stress_penalty      REAL NOT NULL DEFAULT 0,    -- 0–15

    -- Baselines used (for audit / debugging)
    baseline_rhr_7d     REAL,
    baseline_sleep_7d   REAL,
    baseline_steps_14d  REAL,
    baseline_cal_14d    REAL,

    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_readiness_user_date UNIQUE (user_id, date)
);

CREATE INDEX idx_readiness_user_date ON readiness_scores(user_id, date DESC);

-- ───────────────────────────────────────
-- BODY BATTERY STATE
-- ───────────────────────────────────────
CREATE TABLE battery_state (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    date            DATE NOT NULL,

    -- Battery values
    battery_start   REAL NOT NULL DEFAULT 50,   -- start-of-day value
    battery_end     REAL NOT NULL DEFAULT 50,   -- end-of-day value
    recharge_amount REAL NOT NULL DEFAULT 0,    -- sleep recharge
    drain_amount    REAL NOT NULL DEFAULT 0,    -- activity drain

    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_battery_user_date UNIQUE (user_id, date)
);

CREATE INDEX idx_battery_user_date ON battery_state(user_id, date DESC);

-- ───────────────────────────────────────
-- SYNC LOG (optional, for debugging)
-- ───────────────────────────────────────
CREATE TABLE sync_log (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    sync_type       VARCHAR(50) NOT NULL,       -- 'manual', 'background', 'app_open'
    status          VARCHAR(20) NOT NULL,       -- 'success', 'partial', 'failed'
    days_synced     INTEGER DEFAULT 0,
    error_message   TEXT,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMPTZ
);

CREATE INDEX idx_sync_log_user ON sync_log(user_id, started_at DESC);

-- ───────────────────────────────────────
-- UPDATED_AT TRIGGER
-- ───────────────────────────────────────
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_metrics_updated_at
    BEFORE UPDATE ON daily_health_metrics
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_readiness_updated_at
    BEFORE UPDATE ON readiness_scores
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_battery_updated_at
    BEFORE UPDATE ON battery_state
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
