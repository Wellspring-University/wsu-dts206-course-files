# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  logs.py: what happened, when, in which run (stage() from Practical 6; logging from Practical 8)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""A pipeline runs when nobody is watching, so it must leave a record: one line per event, with the time, the
level, the run it belongs to and the stage. The log file is appended to, never overwritten."""
import logging
import time
from contextlib import contextmanager

log = logging.getLogger("meterflow")


@contextmanager
def stage(name):
    """Wrap one pipeline stage."""
    yield                                  # does nothing yet: Practical 8 makes every stage report itself
