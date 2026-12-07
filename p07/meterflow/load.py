# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  load.py: write validated data into the SQLite warehouse (Practical 6; safe reruns P7; failures P9)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""Every value is passed with ? placeholders, never pasted into the SQL. Rows go in batches with executemany."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

TS_FORMAT = "%Y-%m-%d %H:%M"
BATCH = 1000

INSERT_SQL = ('INSERT INTO reading (meter_id, ts, kwh, source_file, source_line, run_id) '
              'VALUES (?, ?, ?, ?, ?, ?)')
# TODO (P7 Part A): an "upsert": INSERT_SQL followed by ON CONFLICT (meter_id, ts) DO UPDATE SET ... that copies
# kwh, source_file, source_line and run_id from `excluded`, only WHERE reading.kwh IS NOT excluded.kwh
# (so that an unchanged value is not written again).
UPSERT_SQL = INSERT_SQL


class SimulatedFailure(RuntimeError):
    """Raised on purpose part-way through a load, to practise recovery (Practical 9)."""


def connect(path):
    if os.path.dirname(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn):
    with open(os.path.join(os.path.dirname(__file__), "schema.sql"), encoding="utf-8") as f:
        conn.executescript(f.read())


def load_meters(conn, meters):
    """Insert or update every meter in the register (the register is small and always loaded whole)."""
    cols = ["meter_id", "source", "capacity_kw", "installed", "location_building", "location_zone"]
    rows = [tuple(None if (isinstance(v, float) and v != v) else v for v in r) for r in meters.reindex(columns=cols).itertuples(index=False)]
    sql = (f"INSERT INTO meter ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))}) ON CONFLICT (meter_id) DO UPDATE SET "
           + ", ".join(f"{c} = excluded.{c}" for c in cols[1:]))
    with conn:
        conn.executemany(sql, rows)
    return len(rows)


def reading_rows(df, run_id=None):
    for r in df.itertuples(index=False):
        yield (r.meter_id, r.ts.strftime(TS_FORMAT), float(r.kwh), r.source_file, int(r.source_line), run_id)


def load_readings(conn, df, run_id=None, fail_after=None):
    """Write valid readings in batches of BATCH; return the number of rows written (new or changed).
    fail_after=N raises SimulatedFailure before the batch that would pass N rows."""
    rows = list(reading_rows(df, run_id))
    before = conn.total_changes
    for i in range(0, len(rows), BATCH):
        batch = rows[i:i + BATCH]
        if fail_after is not None and i + len(batch) > fail_after:
            raise SimulatedFailure(f"simulated failure after {i} of {len(rows)} rows")
        sql = UPSERT_SQL
        with conn:                         # one commit per batch
            conn.executemany(sql, batch)
    return conn.total_changes - before


def load_rejects(conn, rejected, run_id=None):
    rows = [(r.source_file, int(r.source_line), r.meter_id, None if r.ts is None or r.ts != r.ts else r.ts.strftime(TS_FORMAT),
             None if r.kwh != r.kwh else float(r.kwh), r.reason, run_id) for r in rejected.itertuples(index=False)]
    sql = "INSERT INTO reject (source_file, source_line, meter_id, ts, kwh, reason, run_id) VALUES (?, ?, ?, ?, ?, ?, ?)"
    with conn:
        conn.executemany(sql, rows)
    return len(rows)


def already_loaded(conn, sha256):
    """True if a file with exactly these bytes has been loaded successfully before."""
    # TODO (P7 Part B): look the fingerprint up in load_log with a parameterised SELECT.
    return False


def record_load(conn, prov, counts, run_id=None):
    sql = "INSERT OR REPLACE INTO load_log VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
    values = (prov["sha256"], prov["source_file"], counts.rows_in, counts.valid, counts.rejected, counts.written, run_id,
              datetime.now().astimezone().isoformat(timespec="seconds"))
    with conn:
        conn.execute(sql, values)
