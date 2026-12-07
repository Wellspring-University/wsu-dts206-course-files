# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  clean.py: turn the vendors' text into typed values in one standard form (Practical 3)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""Cleaning never guesses. A value is either converted exactly, or marked with a problem code and kept for the
reject file, so that someone can fix the source. Every time is converted to local time (WAT, UTC+1); WAT has no
daylight saving, so a fixed offset is exact and needs no time-zone database."""
from datetime import datetime, timedelta, timezone

import pandas as pd

WAT = timezone(timedelta(hours=1), "WAT")
MISSING = {"", "na", "n/a", "-", "null", "none"}
FORMATS = ["%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%dT%H:%M:%S%z"]


def normalise_meter_id(text):
    """' eng_g1 ' -> 'ENG-G1'."""
    return str(text).strip().upper().replace("_", "-").replace(" ", "")


def parse_number(text, decimal="."):
    """'1,204.50' -> 1204.5; missing tokens -> None; anything else that is not a number raises ValueError.
    With decimal=',' the comma is the decimal point and '.' separates thousands ('1.204,5' -> 1204.5)."""
    t = str(text).strip()
    if t.lower() in MISSING:
        return None
    if decimal == ",":
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", "")
    return float(t)


def parse_timestamp(text):
    """A local (WAT) datetime without tzinfo, from any of FORMATS; 'Z' means UTC. Raises ValueError if none fits."""
    t = str(text).strip().replace("Z", "+00:00")
    for fmt in FORMATS:
        try:
            ts = datetime.strptime(t, fmt)
        except ValueError:
            continue
        if ts.tzinfo is not None:
            ts = ts.astimezone(WAT).replace(tzinfo=None)
        return ts
    raise ValueError(f"unrecognised timestamp {text!r}")


def clean_readings(raw, source_file):
    """Raw vendor A text -> meter_id, ts, kwh, source_file, source_line, problem ('' when the row is clean)."""
    ids, stamps, values, problems = [], [], [], []
    for mid, ts, kwh in zip(raw["meter_id"], raw["timestamp"], raw["kwh"]):
        problem = ""
        try:
            t = parse_timestamp(ts)
        except ValueError:
            t, problem = None, "bad_timestamp"
        try:
            v = parse_number(kwh)
        except ValueError:
            v, problem = None, problem or "bad_number"
        if v is None and not problem:
            problem = "missing_value"
        ids.append(normalise_meter_id(mid))
        stamps.append(t)
        values.append(v)
        problems.append(problem)
    return pd.DataFrame({"meter_id": ids, "ts": pd.to_datetime(pd.Series(stamps, dtype="object")),
                         "kwh": pd.Series(values, dtype="float64"), "source_file": source_file,
                         "source_line": raw["source_line"].to_numpy(), "problem": problems})


def from_solar_export(raw):
    """Map the vendor B (solar) export onto the vendor A raw contract, still as text:
    Inverter -> meter_id; Datum (dd.mm.yyyy) + Stunde (hour) -> timestamp 'YYYY-MM-DD HH:00'; Energie_Wh (decimal
    comma, watt-hours) -> kwh (decimal point, kilowatt-hours). An unreadable date or number stays as it is so that
    clean_readings marks it."""
    out = pd.DataFrame({"meter_id": raw["Inverter"], "source_line": raw["source_line"]})
    stamps = []
    for d, h in zip(raw["Datum"], raw["Stunde"]):
        try:
            stamps.append(datetime.strptime(d.strip(), "%d.%m.%Y").replace(hour=int(h)).strftime("%Y-%m-%d %H:%M"))
        except ValueError:
            stamps.append(f"{d} {h}")
    kwh = []
    for e in raw["Energie_Wh"]:
        try:
            v = parse_number(e, decimal=",")
            kwh.append("" if v is None else f"{v / 1000:.4f}")
        except ValueError:
            kwh.append(e)
    out["timestamp"], out["kwh"] = stamps, kwh
    return out[["meter_id", "timestamp", "kwh", "source_line"]]
