-- WSU-DTS 206 MeterFlow | schema.sql: the warehouse tables (Practical 6; load_log from Practical 7, run from Practical 9)
-- The constraints are the last line of defence: SQLite refuses a bad row whatever program sends it.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS meter (
    meter_id          TEXT PRIMARY KEY CHECK (meter_id GLOB '[A-Z][A-Z][A-Z]-[GDS][0-9]'),
    source            TEXT NOT NULL CHECK (source IN ('grid', 'generator', 'solar')),
    capacity_kw       REAL NOT NULL CHECK (capacity_kw > 0),
    installed         TEXT,
    location_building TEXT NOT NULL,
    location_zone     TEXT
);

CREATE TABLE IF NOT EXISTS reading (
    meter_id    TEXT NOT NULL REFERENCES meter (meter_id),
    ts          TEXT NOT NULL CHECK (ts GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9] [0-9][0-9]:00'),
    kwh         REAL NOT NULL CHECK (kwh >= 0),
    source_file TEXT NOT NULL,
    source_line INTEGER NOT NULL CHECK (source_line >= 2),
    run_id      TEXT,
    PRIMARY KEY (meter_id, ts)
);

CREATE TABLE IF NOT EXISTS reject (
    id          INTEGER PRIMARY KEY,
    source_file TEXT NOT NULL,
    source_line INTEGER,
    meter_id    TEXT,
    ts          TEXT,
    kwh         REAL,
    reason      TEXT NOT NULL,
    run_id      TEXT
);

CREATE TABLE IF NOT EXISTS load_log (
    sha256      TEXT PRIMARY KEY,
    source_file TEXT NOT NULL,
    rows_in     INTEGER NOT NULL,
    valid       INTEGER NOT NULL,
    rejected    INTEGER NOT NULL,
    written     INTEGER NOT NULL,
    run_id      TEXT,
    loaded_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS run (
    run_id      TEXT NOT NULL,
    source_file TEXT NOT NULL,
    sha256      TEXT,
    started_at  TEXT NOT NULL,
    finished_at TEXT,
    status      TEXT NOT NULL CHECK (status IN ('started', 'succeeded', 'failed')),
    message     TEXT,
    PRIMARY KEY (run_id, source_file)
);
