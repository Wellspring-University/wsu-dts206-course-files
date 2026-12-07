# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  logs.py: what happened, when, in which run (stage() from Practical 6; logging from Practical 8)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""A pipeline runs when nobody is watching, so it must leave a record: one line per event, with the time, the
level, the run it belongs to and the stage. The log file is appended to, never overwritten."""
import logging
import os
import secrets
import time
from contextlib import contextmanager
from datetime import datetime

log = logging.getLogger("meterflow")
FORMAT = "%(asctime)s %(levelname)-7s run=%(run_id)s %(message)s"


def new_run_id(now=None):
    """'20270302T081500-3fa1': when the run started, plus four random hex digits so two runs never share an id."""
    now = now or datetime.now()
    return now.strftime("%Y%m%dT%H%M%S") + "-" + secrets.token_hex(2)


class RunIdFilter(logging.Filter):
    """Adds run_id to every record, so that the format string can print it."""

    def __init__(self, run_id):
        super().__init__()
        self.run_id = run_id

    def filter(self, record):
        record.run_id = self.run_id
        return True


def setup_logging(log_path, run_id, console_level=logging.INFO):
    """Send the 'meterflow' logger to log_path (everything from DEBUG, appended, UTF-8) and to the console
    (from console_level), both in FORMAT and both with the run id. Calling it again replaces the handlers."""
    log.setLevel(logging.DEBUG)
    for h in list(log.handlers):
        log.removeHandler(h)
        h.close()
    if os.path.dirname(log_path):
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
    fmt = logging.Formatter(FORMAT, datefmt="%Y-%m-%d %H:%M:%S")
    to_file = logging.FileHandler(log_path, mode="a", encoding="utf-8")
    to_file.setLevel(logging.DEBUG)
    to_console = logging.StreamHandler()
    to_console.setLevel(console_level)
    for h in (to_file, to_console):
        h.setFormatter(fmt)
        h.addFilter(RunIdFilter(run_id))
        log.addHandler(h)
    log.propagate = False
    return log


@contextmanager
def stage(name):
    """Wrap one pipeline stage."""
    t0 = time.perf_counter()
    log.debug("stage %s: started", name)
    try:
        yield
    except Exception as e:
        log.error("stage %s: FAILED after %.2f s: %s: %s", name, time.perf_counter() - t0, type(e).__name__, e)
        raise
    log.info("stage %s: finished in %.2f s", name, time.perf_counter() - t0)
