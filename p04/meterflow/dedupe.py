# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  dedupe.py: duplicate keys and missing values (Practical 4)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""The key of a reading is (meter_id, ts): a meter measures one value per hour. A row repeated exactly is harmless
and is dropped (but counted). Two rows with the same key and different values cannot both be true, and the
pipeline cannot know which is right, so every row of that key is rejected for someone to resolve. Missing values
are reported, never invented: imputation is an analysis decision, not a loading one."""
import pandas as pd

KEY = ["meter_id", "ts"]


def split_duplicates(df, key=KEY, value="kwh"):
    """(kept, exact, conflicts). exact: the second and later copies of rows whose key AND value repeat.
    conflicts: every row of a key that appears with more than one distinct value. kept: everything else, one row
    per key. Rows keep their original columns and order."""
    # TODO (P4 Part A): 1. mark exact copies with df.duplicated(subset=key + [value], keep="first") (a missing
    # value is NaN, and NaN never equals NaN: fill it first, e.g. with -1, in a temporary column).
    # 2. Among the remaining rows, a key is in conflict if it has more than one distinct value: use
    # groupby(key)[...].transform("nunique") > 1. Return the three DataFrames.
    return df, df.iloc[0:0], df.iloc[0:0]


def missing_by_meter(df, value="kwh"):
    """A DataFrame with one row per meter that has missing values: meter_id, rows, missing, pct_missing (one
    decimal), most missing first."""
    # TODO (P4 Part B): group by meter_id; count rows and missing values (isna) per meter; keep meters with at
    # least one missing value; add pct_missing; sort by missing (descending) then meter_id.
    return pd.DataFrame(columns=["meter_id", "rows", "missing", "pct_missing"])
