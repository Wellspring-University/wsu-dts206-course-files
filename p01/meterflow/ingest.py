# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  ingest.py: read the source files exactly as they are, and record where they came from (Practical 1)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""Ingestion changes nothing. Every value is read as text so that '007', 'N/A' and '1,204.50' arrive exactly as the
vendor wrote them; cleaning comes later, in code you can test. Each file gets a provenance record: its name, a
SHA-256 fingerprint of its bytes, its size, its rows and columns, and when it was read."""
import csv
import hashlib
import json
import os
from datetime import datetime

import pandas as pd

CHUNK = 64 * 1024        # read files in 64 KB blocks, so even a huge file needs little memory
MANIFEST_FIELDS = ["source_file", "sha256", "bytes", "rows", "columns", "ingested_at"]


def file_sha256(path):
    """The SHA-256 fingerprint of a file's bytes, as 64 hexadecimal digits."""
    # TODO (P1 Part B): open the file in binary mode ("rb"), read it in blocks of CHUNK bytes, feed each block
    # to a hashlib.sha256() object with update(), and return its hexdigest().
    return ""


def read_readings(path, sep=","):
    """A vendor export as a DataFrame of text. `source_line` is the line number in the file (the header is line 1)."""
    df = pd.read_csv(path, sep=sep, dtype=str, keep_default_na=False, encoding="utf-8")
    df.columns = [c.strip() for c in df.columns]
    df["source_line"] = range(2, len(df) + 2)
    return df


def read_meters(path):
    """The meter register (JSON with a nested 'location') as a flat DataFrame: location.building -> location_building."""
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    return pd.json_normalize(doc["meters"], sep="_")


def provenance(path, df, now=None):
    """A provenance record for a file that has just been read into df."""
    now = now or datetime.now().astimezone()
    record = {"source_file": os.path.basename(path), "sha256": file_sha256(path), "bytes": os.path.getsize(path)}
    # TODO (P1 Part B): add "rows" (the number of data rows) and "columns" (the column names joined with "|",
    # leaving out the source_line column that read_readings added).
    record["ingested_at"] = now.isoformat(timespec="seconds")
    return record


def append_manifest(manifest_path, record):
    """Add one provenance record to a CSV manifest, writing the header only when the file is new."""
    new = not os.path.exists(manifest_path) or os.path.getsize(manifest_path) == 0
    with open(manifest_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: record.get(k, "") for k in MANIFEST_FIELDS})
