# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  monitor.py: is the data complete, fresh and clean enough to use? (Practical 11)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""Three measures and a rule book. Completeness: how many of the expected hourly readings each meter has.
Reject rate: what share of each file was refused. Freshness: how far each meter is behind the newest reading.
evaluate() turns the measures into alerts with a level (WARN or FAIL), so that people only look when it matters."""
from dataclasses import dataclass

import pandas as pd

EXPECTED_PER_DAY = {"grid": 24, "generator": 24, "solar": 13}   # vendor B exports solar hours 06:00 to 18:00 only
LIMITS = {"completeness_warn": 98.0, "completeness_fail": 90.0, "reject_warn": 0.5, "reject_fail": 5.0, "behind_fail_hours": 48}


@dataclass(frozen=True)
class Alert:
    level: str          # "WARN" or "FAIL"
    check: str          # "completeness", "reject_rate" or "freshness"
    subject: str        # a meter id or a file name
    value: float
    limit: float

    def __str__(self):
        return f"{self.level:4}  {self.check:12}  {self.subject:28}  {self.value:>8}  (limit {self.limit})"


def completeness(conn, start, end):
    """One row per meter: meter_id, source, expected, actual, pct (one decimal), for hours in [start, end).
    start and end are 'YYYY-MM-DD HH:00' strings; expected = days x EXPECTED_PER_DAY[source]."""
    days = (pd.Timestamp(end) - pd.Timestamp(start)).days
    # TODO (P11 Part A): one query: every meter (LEFT JOIN, so a silent meter shows 0) with COUNT(r.ts) of its
    # readings in [start, end), using ? placeholders (pd.read_sql_query(sql, conn, params=(start, end))). Then add
    # expected (source -> EXPECTED_PER_DAY, times days) and pct.
    return pd.DataFrame(columns=["meter_id", "source", "expected", "actual", "pct"])


def reject_rates(conn):
    df = pd.read_sql_query("SELECT source_file, rows_in, rejected FROM load_log ORDER BY source_file", conn)
    df["pct"] = (100 * df["rejected"] / df["rows_in"]).round(2)
    return df


def freshness(conn):
    """Hours each meter is behind the newest reading in the warehouse."""
    df = pd.read_sql_query("SELECT meter_id, MAX(ts) AS latest FROM reading GROUP BY meter_id ORDER BY meter_id", conn)
    newest = pd.to_datetime(df["latest"]).max()
    df["hours_behind"] = ((newest - pd.to_datetime(df["latest"])).dt.total_seconds() // 3600).astype(int)
    return df


def daily_by_source(conn):
    return pd.read_sql_query("SELECT substr(r.ts, 1, 10) AS day, m.source, ROUND(SUM(r.kwh), 1) AS kwh FROM reading r "
                             "JOIN meter m USING (meter_id) GROUP BY day, m.source ORDER BY day", conn) \
             .pivot(index="day", columns="source", values="kwh").fillna(0)


def evaluate(compl, rates, fresh, limits=LIMITS):
    """Alerts, FAIL before WARN, then by check and subject. Completeness below completeness_fail is FAIL, below
    completeness_warn WARN; reject rate above reject_fail FAIL, above reject_warn WARN; a meter more than
    behind_fail_hours behind is FAIL."""
    alerts = []
    for r in fresh.itertuples():
        if r.hours_behind > limits["behind_fail_hours"]:
            alerts.append(Alert("FAIL", "freshness", r.meter_id, r.hours_behind, limits["behind_fail_hours"]))
    # TODO (P11 Part B): the completeness and reject-rate rules, in the same style as freshness above.
    return sorted(alerts, key=lambda a: (a.level != "FAIL", a.check, a.subject))
