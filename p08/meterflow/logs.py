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
    # TODO (P8 Part A): set the logger's level to DEBUG and remove (and close) any old handlers. Make the log
    # folder if needed. Add a logging.FileHandler (mode "a", encoding "utf-8", level DEBUG) and a
    # logging.StreamHandler (level console_level); give both logging.Formatter(FORMAT) and RunIdFilter(run_id).
    # Set log.propagate = False and return log.
    return log


@contextmanager
def stage(name):
    """Wrap one pipeline stage."""
    # TODO (P8 Part B): note the time (time.perf_counter()), log "stage NAME: started" at DEBUG, then yield
    # inside try. If the block raises, log "stage NAME: FAILED after N s: Type: message" at ERROR and raise
    # again; otherwise log "stage NAME: finished in N s" at INFO (two decimals).
    yield
