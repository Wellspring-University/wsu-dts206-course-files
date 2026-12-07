# WSU-DTS 206 MeterFlow | Practical 10 tests: order, retries and the whole run
import logging
import os
import shutil
import sqlite3
import unittest

from meterflow.logs import log
from meterflow.runner import Stage, order, retry, run
from tests.helpers import DATA, TempDirMixin


def names(stages):
    return [s.name for s in stages]


class OrderTest(unittest.TestCase):
    def test_dependencies_come_first(self):
        s = [Stage("report", None, ("load",)), Stage("load", None, ("init",)), Stage("init", None)]
        self.assertEqual(names(order(s)), ["init", "load", "report"])

    def test_listed_order_kept_when_free(self):
        s = [Stage("a", None), Stage("b", None), Stage("c", None, ("a",))]
        self.assertEqual(names(order(s)), ["a", "b", "c"])

    def test_unknown_dependency(self):
        self.assertRaises(ValueError, order, [Stage("a", None, ("zzz",))])

    def test_cycle(self):
        self.assertRaises(ValueError, order, [Stage("a", None, ("b",)), Stage("b", None, ("a",))])


class RetryTest(unittest.TestCase):
    def test_succeeds_after_transient_errors(self):
        calls, waits = [], []

        def flaky():
            calls.append(1)
            if len(calls) < 3:
                raise sqlite3.OperationalError("database is locked")
            return "ok"
        with self.assertLogs("meterflow", "WARNING"):
            self.assertEqual(retry(flaky, attempts=3, delay=0.5, sleep=waits.append), "ok")
        self.assertEqual(waits, [0.5, 1.0])

    def test_gives_up(self):
        def locked():
            raise sqlite3.OperationalError("database is locked")
        with self.assertLogs("meterflow", "WARNING"):
            self.assertRaises(sqlite3.OperationalError, retry, locked, attempts=2, sleep=lambda s: None)

    def test_other_errors_are_not_retried(self):
        calls = []

        def broken():
            calls.append(1)
            raise ValueError("bad data")
        self.assertRaises(ValueError, retry, broken, sleep=lambda s: None)
        self.assertEqual(len(calls), 1)


class RunTest(TempDirMixin, unittest.TestCase):
    def tearDown(self):
        for h in list(log.handlers):
            log.removeHandler(h)
            h.close()
        super().tearDown()

    def go(self, inbox):
        return run(os.path.join(self.tmp, "w.db"), inbox, os.path.join(DATA, "meters.json"), os.path.join(self.tmp, "m.log"),
                   os.path.join(self.tmp, "rejects"), console_level=logging.CRITICAL)

    def test_whole_inbox_twice(self):
        inbox = os.path.join(self.tmp, "inbox")
        shutil.copytree(os.path.join(DATA, "inbox"), inbox)
        self.assertEqual(self.go(inbox), 0)
        self.assertEqual(self.go(inbox), 0)
        conn = sqlite3.connect(os.path.join(self.tmp, "w.db"))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM reading").fetchone()[0], 9972 + 1088)
        conn.close()

    def test_bad_file_does_not_stop_the_others(self):
        inbox = os.path.join(self.tmp, "inbox")
        shutil.copytree(os.path.join(DATA, "inbox"), inbox)
        shutil.copy(os.path.join(DATA, "extra", "readings_2027-03_broken.csv"), inbox)
        self.assertEqual(self.go(inbox), 1)
        conn = sqlite3.connect(os.path.join(self.tmp, "w.db"))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM load_log").fetchone()[0], 2)
        conn.close()

    def test_missing_register_stops_the_run(self):
        self.assertEqual(run(os.path.join(self.tmp, "w.db"), self.tmp, os.path.join(self.tmp, "nope.json"),
                             os.path.join(self.tmp, "m.log"), console_level=logging.CRITICAL), 2)


if __name__ == "__main__":
    unittest.main()
