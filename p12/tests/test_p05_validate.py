# WSU-DTS 206 MeterFlow | Practical 5 tests: rules and the reject file
import os
import unittest

import pandas as pd

from meterflow.clean import clean_readings
from meterflow.validate import Context, above_capacity, apply_rules, write_rejects
from tests.helpers import TempDirMixin, meters, raw

CTX = Context(meters(), pd.Timestamp("2027-02-01"), pd.Timestamp("2027-04-01"))


def frame(rows):
    return clean_readings(raw(rows), "f.csv")


class ValidateTest(TempDirMixin, unittest.TestCase):
    def test_above_capacity(self):
        df = frame([("ENG-G1", "2027-02-01 00:00", "105"), ("ENG-G1", "2027-02-01 01:00", "105.1"), ("LIB-S1", "2027-02-01 12:00", "43")])
        self.assertEqual(list(above_capacity(df, CTX)), [False, True, True])

    def test_each_rule_has_a_reason(self):
        df = frame([("ENG-G1", "2027-02-01 00:00", "10"), ("NOPE-1", "2027-02-01 00:00", "1"), ("ENG-G1", "2027-01-31 23:00", "1"),
                    ("ENG-G1", "2027-02-01 02:00", "-3"), ("ENG-G1", "2027-02-01 03:00", "900"), ("ENG-G1", "2027-02-01 04:00", "")])
        valid, rejected = apply_rules(df, CTX)
        self.assertEqual(list(valid["source_line"]), [2])
        self.assertEqual(dict(zip(rejected["source_line"], rejected["reason"])),
                         {3: "unknown_meter", 4: "out_of_window", 5: "negative_kwh", 6: "above_capacity", 7: "missing_value"})

    def test_first_rule_broken_wins(self):
        valid, rejected = apply_rules(frame([("NOPE-1", "2026-01-01 00:00", "-5")]), CTX)
        self.assertEqual(list(rejected["reason"]), ["unknown_meter"])

    def test_nothing_is_lost(self):
        df = frame([("ENG-G1", f"2027-02-01 {h:02d}:00", v) for h, v in enumerate(["1", "-1", "", "x", "999", "2"])])
        valid, rejected = apply_rules(df, CTX)
        self.assertEqual(len(valid) + len(rejected), len(df))
        self.assertNotIn("reason", valid.columns)
        self.assertNotIn("problem", valid.columns)

    def test_reject_file(self):
        valid, rejected = apply_rules(frame([("NOPE-1", "2027-02-01 00:00", "1"), ("ENG-G1", "2027-02-01 00:00", "-1")]), CTX)
        path = os.path.join(self.tmp, "r.csv")
        self.assertEqual(write_rejects(rejected, path), 2)
        out = pd.read_csv(path)
        self.assertEqual(list(out.columns), ["source_file", "source_line", "meter_id", "ts", "kwh", "reason"])
        self.assertEqual(list(out["reason"]), ["unknown_meter", "negative_kwh"])


if __name__ == "__main__":
    unittest.main()
