-- MPLAD Insight PostgreSQL Schema
-- Run against database: mplad_insight

CREATE TABLE IF NOT EXISTS works (
    work_id              VARCHAR(64)    PRIMARY KEY,
    state                VARCHAR(100)   NULL,
    district             VARCHAR(100)   NULL,
    constituency         VARCHAR(150)   NULL,
    mp_name              VARCHAR(150)   NULL,
    house                VARCHAR(32)    NULL,
    financial_year       VARCHAR(16)    NULL,
    work_category        VARCHAR(120)   NULL,
    work_description     TEXT           NULL,
    implementing_agency  VARCHAR(200)   NULL,
    recommended_amount   NUMERIC(16,2)  NULL,
    sanctioned_amount    NUMERIC(16,2)  NULL,
    expenditure          NUMERIC(16,2)  NULL,
    remaining_amount     NUMERIC(16,2)  NULL,
    expenditure_pct      NUMERIC(8,2)   NULL,
    recommendation_date  DATE           NULL,
    sanction_date        DATE           NULL,
    completion_date      DATE           NULL,
    days_since_sanction  INTEGER        NULL,
    status               VARCHAR(32)    NULL,
    entry_error          BOOLEAN        NOT NULL DEFAULT FALSE,
    entry_error_reason   TEXT           NULL,
    data_source          VARCHAR(32)    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_works_state    ON works (state);
CREATE INDEX IF NOT EXISTS idx_works_district ON works (district);
CREATE INDEX IF NOT EXISTS idx_works_fy       ON works (financial_year);
CREATE INDEX IF NOT EXISTS idx_works_category ON works (work_category);
CREATE INDEX IF NOT EXISTS idx_works_status   ON works (status);

CREATE TABLE IF NOT EXISTS flagged_records (
    flag_id            BIGSERIAL      PRIMARY KEY,
    work_id            VARCHAR(64)    NOT NULL REFERENCES works(work_id) ON DELETE CASCADE,
    state              VARCHAR(100)   NULL,
    district           VARCHAR(100)   NULL,
    category           VARCHAR(120)   NULL,
    status             VARCHAR(32)    NULL,
    sanctioned_amount  NUMERIC(16,2)  NULL,
    expenditure        NUMERIC(16,2)  NULL,
    rule_id            VARCHAR(40)    NOT NULL,
    reason             TEXT           NOT NULL,
    supporting_values  TEXT           NULL,
    severity           INTEGER        NOT NULL DEFAULT 1,
    reviewer_note      TEXT           NULL,
    data_source        VARCHAR(32)    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_flagged_work  ON flagged_records (work_id);
CREATE INDEX IF NOT EXISTS idx_flagged_rule  ON flagged_records (rule_id);
CREATE INDEX IF NOT EXISTS idx_flagged_state ON flagged_records (state);
