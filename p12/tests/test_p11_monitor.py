# WSU-DTS 206 MeterFlow | Practical 11 tests: completeness, alerts and the report
import os
import unittest

import pandas as pd

from meterflow.ingest import read_meters
from meterflow.load import connect, init_db, load_meters
from meterflow.monitor import Alert, completeness, evaluate, freshness, reject_rates
from meterflow.pipeline import process_file
from meterflow.report import write_report
from tests.helpers import DATA, TempDirMixin


class MonitorTest(TempDirMixin, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tempfile
        cls.dir = tempfile.mkdtemp()
        cls.conn = connect(os.path.join(cls.dir, "w.db"))
        init_db(cls.conn)
        meters = read_meters(os.path.join(DATA, "meters.json"))
        load_meters(cls.conn, meters)
        for f in ("readings_2027-02.csv", "solar_2027-02.csv"):
            process_file(cls.conn, os.path.join(DATA, "inbox", f), meters)

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()
        import shutil
        shutil.rmtree(cls.dir, ignore_errors=True)

    def compl(self):
        return completeness(self.conn, "2027-02-01 00:00", "2027-03-01 00:00").set_index("meter_id")

    def test_completeness_counts(self):
        c = self.compl()
        self.assertEqual(len(c), 18)
        self.assertEqual(tuple(c.loc["HOS-D1", ["expected", "actual", "pct"]]), (672, 621, 92.4))
        self.assertEqual(c.loc["LIB-S1", "expected"], 364)

    def test_silent_meter_shows_zero(self):
        c = completeness(self.conn, "2027-03-05 00:00", "2027-03-06 00:00")
        self.assertEqual(set(c["actual"]), {0})
        self.assertEqual(set(c["pct"]), {0.0})

    def test_alert_rules(self):
        compl = pd.DataFrame({"meter_id": ["A", "B", "C"], "pct": [99.0, 95.0, 50.0]})
        rates = pd.DataFrame({"source_file": ["f1", "f2", "f3"], "pct": [0.1, 0.8, 7.0]})
        fresh = pd.DataFrame({"meter_id": ["A"], "hours_behind": [72]})
        got = [(a.level, a.check, a.subject) for a in evaluate(compl, rates, fresh)]
        self.assertEqual(got, [("FAIL", "completeness", "C"), ("FAIL", "freshness", "A"), ("FAIL", "reject_rate", "f3"),
                               ("WARN", "completeness", "B"), ("WARN", "reject_rate", "f2")])

    def test_alerts_on_the_real_data(self):
        alerts = evaluate(self.compl().reset_index(), reject_rates(self.conn), freshness(self.conn))
        self.assertEqual([(a.level, a.check, a.subject) for a in alerts],
                         [("WARN", "completeness", "HOS-D1"), ("WARN", "reject_rate", "readings_2027-02.csv")])

    def test_report_written(self):
        path = write_report(self.conn, os.path.join(self.tmp, "rep"))
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("0 FAIL, 2 WARN", text)
        self.assertTrue(os.path.getsize(os.path.join(self.tmp, "rep", "daily_energy.png")) > 10_000)


if __name__ == "__main__":
    unittest.main()
