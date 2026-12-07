# WSU-DTS 206 MeterFlow | Practical 1: a first look at a raw file before any cleaning
# Run from the project folder:  python -m tools.profile data/inbox/readings_2027-02.csv
import sys
from collections import Counter

from meterflow.ingest import file_sha256, read_readings


def main(path, sep=","):
    df = read_readings(path, sep=sep)
    print(f"file: {path}")
    print(f"sha256: {file_sha256(path)[:16]}...   rows: {len(df)}   columns: {[c for c in df.columns if c != 'source_line']}")
    for col in [c for c in df.columns if c != "source_line"]:
        values = df[col]
        shapes = Counter("".join("9" if ch.isdigit() else ("a" if ch.isalpha() else ch) for ch in v) for v in values)
        print(f"\n{col}: {values.nunique()} distinct, {int((values.str.strip() == '').sum())} empty")
        print("  most common shapes (9 = digit, a = letter):")
        for shape, n in shapes.most_common(6):
            example = next(v for v in values if "".join("9" if ch.isdigit() else ("a" if ch.isalpha() else ch) for ch in v) == shape)
            print(f"    {n:6d}  {shape!r:24}  e.g. {example!r}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ",")
