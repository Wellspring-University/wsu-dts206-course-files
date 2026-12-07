# WSU-DTS 206 MeterFlow | Practical 4 tests: duplicate keys and missing values
import unittest

import pandas as pd

from meterflow.clean import clean_readings
from meterflow.dedupe import missing_by_meter, split_duplicates
from tests.helpers import raw


def frame(rows):
    return clean_readings(raw(rows), "f.csv")


class DedupeTest(unittest.TestCase):
    def test_no_duplicates(self):
        df = frame([("ENG-G1", "2027-02-01 00:00", "1"), ("ENG-G1", "2027-02-01 01:00", "1")])
        kept, exact, conflicts = split_duplicates(df)
        self.assertEqual((len(kept), len(exact), len(conflicts)), (2, 0, 0))

    def test_exact_copies_are_dropped_once(self):
        df = frame([("ENG-G1", "2027-02-01 00:00", "1"), ("ENG-G1", "2027-02-01 00:00", "1"), ("ENG-G1", "2027-02-01 00:00", "1")])
        kept, exact, conflicts = split_duplicates(df)
        self.assertEqual((len(kept), len(exact), len(conflicts)), (1, 2, 0))
        self.assertEqual(int(kept["source_line"].iloc[0]), 2, "the first copy is kept")

    def test_same_key_different_value_is_a_conflict(self):
        df = frame([("ENG-G1", "2027-02-01 00:00", "1"), ("ENG-G1", "2027-02-01 00:00", "4"), ("ENG-D1", "2027-02-01 00:00", "1")])
        kept, exact, conflicts = split_duplicates(df)
        self.assertEqual(sorted(conflicts["source_line"]), [2, 3])
        self.assertEqual(list(kept["meter_id"]), ["ENG-D1"])

    def test_copies_inside_a_conflict(self):
        df = frame([("ENG-G1", "2027-02-01 00:00", "1"), ("ENG-G1", "2027-02-01 00:00", "1"), ("ENG-G1", "2027-02-01 00:00", "2")])
        kept, exact, conflicts = split_duplicates(df)
        self.assertEqual((len(kept), len(exact), len(conflicts)), (0, 1, 2))

    def test_every_row_is_accounted_for(self):
        df = frame([("A", "2027-02-01 00:00", "1"), ("A", "2027-02-01 00:00", "1"), ("A", "2027-02-01 01:00", "1"),
                    ("A", "2027-02-01 01:00", "2"), ("B", "2027-02-01 00:00", "")])
        kept, exact, conflicts = split_duplicates(df)
        self.assertEqual(len(kept) + len(exact) + len(conflicts), len(df))

    def test_missing_by_meter(self):
        df = frame([("ENG-G1", "2027-02-01 00:00", ""), ("ENG-G1", "2027-02-01 01:00", "1"), ("LIB-G1", "2027-02-01 00:00", "N/A"),
                    ("LIB-G1", "2027-02-01 01:00", "-"), ("ADM-G1", "2027-02-01 00:00", "1")])
        m = missing_by_meter(df)
        self.assertEqual(m.values.tolist(), [["LIB-G1", 2, 2, 100.0], ["ENG-G1", 2, 1, 50.0]])


if __name__ == "__main__":
    unittest.main()
