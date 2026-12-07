# WSU-DTS 206 MeterFlow | Practical 3 tests: types, formats and units
import unittest
from datetime import datetime

import pandas as pd

from meterflow.clean import clean_readings, from_solar_export, normalise_meter_id, parse_number, parse_timestamp
from tests.helpers import raw


class CleanTest(unittest.TestCase):
    def test_meter_ids(self):
        self.assertEqual([normalise_meter_id(x) for x in [" eng-g1", "ENG_G1 ", "Eng-G1"]], ["ENG-G1"] * 3)

    def test_numbers(self):
        self.assertEqual(parse_number("12.5"), 12.5)
        self.assertEqual(parse_number("1,204.50"), 1204.5)
        self.assertEqual(parse_number(" 0 "), 0.0)
        self.assertEqual(parse_number("1.204,5", decimal=","), 1204.5)

    def test_missing_tokens(self):
        for t in ["", "N/A", "-", "null", "  na "]:
            with self.subTest(token=t):
                self.assertIsNone(parse_number(t))

    def test_not_a_number(self):
        for t in ["err", "12.5.1", "#VALUE!"]:
            with self.subTest(token=t):
                self.assertRaises(ValueError, parse_number, t)

    def test_timestamp_formats(self):
        want = datetime(2027, 2, 20, 8, 0)
        for t in ["2027-02-20 08:00", "20/02/2027 08:00", "2027-02-20T07:00:00Z", "2027-02-20T08:00:00+01:00"]:
            with self.subTest(text=t):
                self.assertEqual(parse_timestamp(t), want)

    def test_impossible_timestamps(self):
        for t in ["2027-02-30 10:00", "2027-02-14 25:00", "14 Feb 2027"]:
            with self.subTest(text=t):
                self.assertRaises(ValueError, parse_timestamp, t)

    def test_clean_readings(self):
        df = clean_readings(raw([(" eng-g1", "01/02/2027 09:00", "1,204.50"), ("ENG-G1", "2027-02-30 10:00", "5"),
                                 ("ENG-G1", "2027-02-01 11:00", "N/A"), ("ENG-G1", "2027-02-01 12:00", "err")]), "f.csv")
        self.assertEqual(list(df["problem"]), ["", "bad_timestamp", "missing_value", "bad_number"])
        self.assertEqual(df.loc[0, "meter_id"], "ENG-G1")
        self.assertEqual(df.loc[0, "kwh"], 1204.5)
        self.assertEqual(df.loc[0, "ts"], pd.Timestamp("2027-02-01 09:00"))
        self.assertEqual(list(df["source_line"]), [2, 3, 4, 5])

    def test_solar_export_maps_to_the_raw_contract(self):
        s = pd.DataFrame({"Inverter": ["eng-s1", "eng-s1"], "Datum": ["01.02.2027", "01.02.2027"], "Stunde": ["6", "13"],
                          "Energie_Wh": ["1770,0", ""], "source_line": [2, 3]})
        out = from_solar_export(s)
        self.assertEqual(list(out.columns), ["meter_id", "timestamp", "kwh", "source_line"])
        self.assertEqual(list(out["timestamp"]), ["2027-02-01 06:00", "2027-02-01 13:00"])
        self.assertEqual(list(out["kwh"]), ["1.7700", ""])
        self.assertEqual(list(clean_readings(out, "solar.csv")["problem"]), ["", "missing_value"])


if __name__ == "__main__":
    unittest.main()
