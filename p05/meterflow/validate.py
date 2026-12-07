# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  validate.py: business rules, and a reject file for every row that breaks one (Practical 5)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""A rule is a function that returns a boolean Series: True where a row breaks it. Rules are checked in order and a
rejected row records the FIRST rule it broke, as a short reason code that people and programs can count. Nothing
is silently dropped: rows in = rows loaded + rows rejected + exact duplicates dropped."""
from dataclasses import dataclass

import pandas as pd

TOLERANCE = 1.05          # a meter may read up to 5% above its rated capacity for one hour


@dataclass
class Context:
    meters: pd.DataFrame  # the meter register (meter_id, capacity_kw, ...)
    start: pd.Timestamp   # first hour this file may contain
    end: pd.Timestamp     # first hour it may not contain


def unknown_meter(df, ctx):
    return ~df["meter_id"].isin(ctx.meters["meter_id"])


def negative_kwh(df, ctx):
    return df["kwh"] < 0


def above_capacity(df, ctx):
    # TODO (P5 Part A): look up each row's capacity_kw from ctx.meters (Series.map with a meter_id index) and
    # return True where kwh is more than capacity_kw * TOLERANCE (one hour at full power gives capacity_kw kWh).
    return pd.Series(False, index=df.index)


def out_of_window(df, ctx):
    return (df["ts"] < ctx.start) | (df["ts"] >= ctx.end)


RULES = [("unknown_meter", unknown_meter), ("out_of_window", out_of_window),
         ("negative_kwh", negative_kwh), ("above_capacity", above_capacity)]


def apply_rules(df, ctx, rules=RULES):
    """(valid, rejected). Rows that already have a cleaning problem are rejected with that problem as the reason;
    the other rows are checked against `rules` in order and rejected with the code of the first rule broken.
    valid has no 'reason' column; rejected has one. The two together hold every input row exactly once."""
    reason = df["problem"].where(df["problem"] != "", None) if "problem" in df.columns else pd.Series(None, index=df.index, dtype="object")
    # TODO (P5 Part B): for each (code, rule) in order, apply the rule only to rows that have no reason yet and
    # set reason = code where it returns True. Then split: rejected = rows with a reason (add the reason column),
    # valid = the rest.
    valid, rejected = df, df.iloc[0:0].assign(reason="")
    if "problem" in valid.columns:
        valid = valid.drop(columns="problem")
    if "problem" in rejected.columns:
        rejected = rejected.drop(columns="problem")
    return valid, rejected


def write_rejects(rejected, path):
    """The reject file: everything needed to find and fix each row in its source file."""
    cols = ["source_file", "source_line", "meter_id", "ts", "kwh", "reason"]
    rejected.reindex(columns=cols).sort_values(["source_file", "source_line"]).to_csv(path, index=False)
    return len(rejected)
