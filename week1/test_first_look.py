# WSU-DTS 206 Week 1: a first test.  Run:  python -m unittest -v
import unittest

import pandas as pd

from first_look import daily_totals


class FirstLookTest(unittest.TestCase):
    def test_daily_totals(self):
        df = pd.DataFrame({"timestamp": ["2027-02-01 00:00", "2027-02-01 13:00", "2027-02-02 09:00"], "kwh": [1.5, 2.25, 4.0]})
        self.assertEqual(daily_totals(df).to_dict(), {"2027-02-01": 3.75, "2027-02-02": 4.0})

    def test_empty(self):
        self.assertEqual(len(daily_totals(pd.DataFrame({"timestamp": [], "kwh": []}))), 0)

    def test_sample_file(self):
        df = pd.read_csv("sample_readings.csv")
        self.assertEqual((len(df), df["meter_id"].nunique()), (32, 2))


if __name__ == "__main__":
    unittest.main()
