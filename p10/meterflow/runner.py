# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  runner.py: run the whole pipeline in the right order, from one command (Practical 10)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""A small orchestrator: named stages, each declaring the stages it needs; a topological order; retries for errors
that may go away (a locked database); one failed file does not stop the others; and an exit code that a scheduler
(Windows Task Scheduler or cron) can act on: 0 all done, 1 some files failed, 2 the run could not start."""
import glob
import logging
import os
import platform
import sqlite3
import subprocess
import sys
import time
from dataclasses import dataclass, field

from . import __version__, config
from .ingest import read_meters
from .load import connect, init_db, load_meters
from .logs import log, new_run_id, setup_logging
from .pipeline import process_file


@dataclass
class Stage:
    name: str
    func: object
    needs: tuple = ()


def order(stages):
    """The stages in an order where each comes after everything it needs. Stages with no order between them keep
    their listed order. Raises ValueError for an unknown dependency or a cycle."""
    # TODO (P10 Part A): check every name in needs exists (ValueError otherwise). Then repeat: pick the first
    # remaining stage whose needs are all done, append it, mark it done. If no remaining stage is ready, there is
    # a cycle: raise ValueError.
    return list(stages)


def retry(func, attempts=3, delay=0.5, on=(sqlite3.OperationalError,), sleep=time.sleep):
    """Call func(); if it raises one of `on`, log a warning, wait and try again, doubling the wait each time, up to
    `attempts` calls in all. Any other exception, or the last failure, is raised."""
    # TODO (P10 Part B): loop n = 1..attempts: return func() if it works; on an exception in `on`, raise it if
    # n == attempts, otherwise log a warning, sleep(delay) and double delay.
    return func()


def inbox_files(inbox):
    return sorted(glob.glob(os.path.join(inbox, "readings_*.csv")) + glob.glob(os.path.join(inbox, "solar_*.csv")))


def run(db=config.DB_PATH, inbox=config.INBOX, meters_path=config.METERS_PATH, log_path=config.LOG_PATH,
        rejects_dir=config.REJECTS_DIR, fail_after=None, console_level=logging.INFO):
    run_id = new_run_id()
    setup_logging(log_path, run_id, console_level)
    log.info("MeterFlow %s run started: db=%s inbox=%s", __version__, db, inbox)
    state = {"failed": []}

    def init(state):
        state["conn"] = connect(db)
        init_db(state["conn"])

    def meters(state):
        state["meters"] = read_meters(meters_path)
        log.info("meters: %d in the register", load_meters(state["conn"], state["meters"]))

    def process(state):
        files = inbox_files(inbox)
        log.info("inbox: %d file(s)", len(files))
        for path in files:
            try:
                retry(lambda: process_file(state["conn"], path, state["meters"], run_id, rejects_dir, fail_after))
            except Exception as e:
                log.error("FAILED %s: %s: %s", os.path.basename(path), type(e).__name__, e)
                state["failed"].append(os.path.basename(path))

    stages = [Stage("init_db", init), Stage("load_meters", meters, ("init_db",)),
              Stage("process_inbox", process, ("load_meters",))]
    try:
        for s in order(stages):
            s.func(state)
    except Exception as e:
        log.error("run stopped in a stage: %s: %s", type(e).__name__, e)
        return 2
    finally:
        if "conn" in state:
            state["conn"].close()
    if state["failed"]:
        log.error("run finished with %d failed file(s): %s", len(state["failed"]), ", ".join(state["failed"]))
        return 1
    log.info("run finished: all files done")
    return 0


def environment_record(path="ENVIRONMENT.txt"):
    """Write what this run depends on: Python, the operating system and the exact package versions."""
    freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True).stdout
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"MeterFlow {__version__}\nPython {platform.python_version()} on {platform.system()} {platform.release()}\n\n{freeze}")
    return path
