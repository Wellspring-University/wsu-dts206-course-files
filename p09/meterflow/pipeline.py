# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  pipeline.py: one file through every stage, with counts that must reconcile (Practical 6 onwards)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""ingest -> contract -> clean -> dedupe -> validate -> load. Each stage is a function you have already tested;
this module only joins them, counts what happened and checks that the counts add up."""
import os
from dataclasses import asdict, dataclass

import pandas as pd

from . import config
from .clean import clean_readings, from_solar_export
from .dedupe import split_duplicates
from .ingest import provenance, read_readings
from .load import already_loaded, finish_run, load_readings, load_rejects, record_load, start_run, transaction
from .logs import log, stage
from .schema import RAW_READINGS, check_columns
from .validate import Context, apply_rules, write_rejects
from .logs import new_run_id


class ContractError(ValueError):
    """The file does not have the columns its contract requires: refuse the whole file."""


@dataclass
class Counts:
    source_file: str
    rows_in: int = 0
    problems: int = 0
    exact_duplicates: int = 0
    conflicts: int = 0
    rejected: int = 0
    valid: int = 0
    written: int = 0
    skipped: bool = False

    def reconciles(self):
        return self.rows_in == self.valid + self.rejected + self.exact_duplicates

    def summary(self):
        if self.skipped:
            return f"{self.source_file}: already loaded, skipped"
        return (f"{self.source_file}: {self.rows_in} in = {self.valid} valid + {self.rejected} rejected + "
                f"{self.exact_duplicates} exact duplicates; {self.written} rows written")


def read_source(path):
    """Read a vendor file and map it onto the raw contract (vendor B files start with 'solar_')."""
    name = os.path.basename(path)
    raw = from_solar_export(read_readings(path, sep=";")) if name.startswith("solar_") else read_readings(path)
    missing, extra = check_columns(raw, RAW_READINGS)
    if missing:
        raise ContractError(f"{name}: missing column(s) {missing}; found {extra}")
    return raw


def process_file(conn, path, meters, run_id=None, rejects_dir=None, fail_after=None):
    """Run one file through the pipeline and load it. Returns Counts."""
    name = os.path.basename(path)
    run_id = run_id or new_run_id()
    with stage("ingest"):
        raw = read_source(path)
        prov = provenance(path, raw)
        c = Counts(name, rows_in=len(raw))
        log.info("ingest: %d rows from %s (sha256 %s...)", len(raw), name, prov["sha256"][:12])
    if already_loaded(conn, prov["sha256"]):
        log.warning("%s has been loaded before (same sha256): skipped", name)
        c.skipped = True
        return c
    with stage("clean"):
        df = clean_readings(raw, name)
        c.problems = int((df["problem"] != "").sum())
        log.info("clean: %d rows with problems %s", c.problems, df.loc[df["problem"] != "", "problem"].value_counts().to_dict())
    with stage("dedupe"):
        ok, bad = df[df["problem"] == ""], df[df["problem"] != ""]
        kept, exact, conflicts = split_duplicates(ok)
        c.exact_duplicates, c.conflicts = len(exact), len(conflicts)
        conflicts = conflicts.assign(problem="conflicting_duplicate")
        df = pd.concat([kept, conflicts, bad]).sort_values("source_line")
        log.info("dedupe: %d exact duplicates dropped; %d rows in conflicting keys", len(exact), len(conflicts))
    with stage("validate"):
        ctx = Context(meters, pd.Timestamp(config.PERIOD_START), pd.Timestamp(config.PERIOD_END))
        valid, rejected = apply_rules(df, ctx)
        c.valid, c.rejected = len(valid), len(rejected)
        log.info("validate: %d valid, %d rejected %s", c.valid, c.rejected, rejected["reason"].value_counts().to_dict())
        if rejects_dir:
            os.makedirs(rejects_dir, exist_ok=True)
            write_rejects(rejected, os.path.join(rejects_dir, name.replace(".csv", ".rejects.csv")))
    if not c.reconciles():
        raise AssertionError("counts do not reconcile: " + str(asdict(c)))
    start_run(conn, run_id, prov)
    try:
        with stage("load"), transaction(conn):
            c.written = load_readings(conn, valid, run_id, fail_after)
            load_rejects(conn, rejected, run_id)
            record_load(conn, prov, c, run_id)
    except Exception as e:
        finish_run(conn, run_id, name, "failed", f"{type(e).__name__}: {e}")
        raise
    finish_run(conn, run_id, name, "succeeded", c.summary())
    log.info("load: %s", c.summary())
    return c
