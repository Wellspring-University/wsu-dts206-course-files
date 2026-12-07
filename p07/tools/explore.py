# WSU-DTS 206 MeterFlow | Practicals 2 to 5: what each stage finds in a raw file, before anything is loaded
# Run from the project folder:  python -m tools.explore data/inbox/readings_2027-02.csv
import os
import sys

import pandas as pd

from meterflow.ingest import read_meters, read_readings
from meterflow.schema import METER, METER_ID, RAW_READINGS, READING, Contract, check_columns, check_values, summarise
from meterflow.clean import clean_readings, from_solar_export
from meterflow.dedupe import missing_by_meter, split_duplicates
from meterflow import config
from meterflow.validate import Context, apply_rules, write_rejects

pd.set_option("display.width", 120)


def main(path):
    name = os.path.basename(path)
    raw = read_readings(path, sep=";" if name.startswith("solar_") else ",")
    if name.startswith("solar_"):
        raw = from_solar_export(raw)
    print(f"== contract: {RAW_READINGS.name}")
    missing, extra = check_columns(raw, RAW_READINGS)
    print(f"missing columns: {missing or 'none'}   extra columns: {extra or 'none'}")
    found = summarise(check_values(raw, RAW_READINGS))
    for (col, rule), n in found:
        print(f"  {n:5d}  {col}: {rule}")
    if not found:
        print("value checks: no violations")
    ids = Contract("meter_id as the warehouse needs it", [f for f in READING.fields if f.name == "meter_id"])
    bad = check_values(raw, ids)
    print(f"\n== meter_id against the warehouse pattern {METER_ID}\n{len(bad)} values do not match, for example:")
    for v in bad[:4]:
        print(f"  line {v.line:>5}: {v.value!r}")
    meters = read_meters(os.path.join("data", "meters.json")).astype(str)
    print(f"\n== meter register: {len(meters)} meters, {len(check_values(meters, METER))} violations of {METER.name}")
    df = clean_readings(raw, name)
    print("\n== clean")
    print(df["problem"].replace("", "(clean)").value_counts().to_string())
    changed = raw["meter_id"].str.strip() != df["meter_id"]
    print("\nexamples of rows that needed converting:")
    pick = pd.concat([raw[changed].head(2), raw[raw["timestamp"].str.contains("/")].head(1),
                      raw[raw["timestamp"].str.endswith("Z")].head(1)])
    for i in pick.index:
        print(f"  line {raw.loc[i, 'source_line']:>5}: {raw.loc[i, 'meter_id']!r:>10} {raw.loc[i, 'timestamp']!r:>24} {raw.loc[i, 'kwh']!r:>11}"
              f"  ->  {df.loc[i, 'meter_id']} {df.loc[i, 'ts']} {df.loc[i, 'kwh']}")
    ok = df[df["problem"] == ""]
    kept, exact, conflicts = split_duplicates(ok)
    print(f"\n== dedupe\nexact duplicates dropped: {len(exact)}   rows in conflicting keys: {len(conflicts)}   kept: {len(kept)}")
    print(conflicts.sort_values(["meter_id", "ts"])[["source_line", "meter_id", "ts", "kwh"]].head(6).to_string(index=False))
    print("\nmissing values by meter:")
    print(missing_by_meter(df).head(8).to_string(index=False))
    df = pd.concat([kept, conflicts.assign(problem="conflicting_duplicate"), df[df["problem"] != ""]])
    ctx = Context(read_meters(config.METERS_PATH), pd.Timestamp(config.PERIOD_START), pd.Timestamp(config.PERIOD_END))
    valid, rejected = apply_rules(df, ctx)
    os.makedirs(config.REJECTS_DIR, exist_ok=True)
    out = os.path.join(config.REJECTS_DIR, name.replace(".csv", ".rejects.csv"))
    write_rejects(rejected, out)
    print(f"\n== validate\nvalid: {len(valid)}   rejected: {len(rejected)}   (written to {out})")
    print(rejected["reason"].value_counts().to_string())
    print(f"\nreconcile: {len(raw)} in = {len(valid)} valid + {len(rejected)} rejected + {len(exact)} exact duplicates "
          f"-> {'OK' if len(raw) == len(valid) + len(rejected) + len(exact) else 'DOES NOT ADD UP'}")


if __name__ == "__main__":
    main(sys.argv[1])
