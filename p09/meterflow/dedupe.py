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
    probe = df.assign(_v=df[value].fillna(-1.0))
    exact_mask = probe.duplicated(subset=key + ["_v"], keep="first")
    exact = df[exact_mask]
    rest = probe[~exact_mask]
    n_values = rest.groupby(key, dropna=False)["_v"].transform("nunique")
    conflict_mask = n_values > 1
    conflicts = df.loc[rest.index[conflict_mask]]
    kept = df.loc[rest.index[~conflict_mask]]
    return kept, exact, conflicts


def missing_by_meter(df, value="kwh"):
    """A DataFrame with one row per meter that has missing values: meter_id, rows, missing, pct_missing (one
    decimal), most missing first."""
    g = df.groupby("meter_id")[value]
    out = pd.DataFrame({"rows": g.size(), "missing": g.apply(lambda s: int(s.isna().sum()))}).reset_index()
    out = out[out["missing"] > 0].copy()
    out["pct_missing"] = (100 * out["missing"] / out["rows"]).round(1)
    return out.sort_values(["missing", "meter_id"], ascending=[False, True]).reset_index(drop=True)
