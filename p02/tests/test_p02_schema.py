# WSU-DTS 206 MeterFlow | Practical 2 tests: schema contracts
import os
import unittest

import pandas as pd

from meterflow.ingest import read_meters
from meterflow.schema import METER, RAW_READINGS, check_columns, check_values, summarise
from tests.helpers import DATA, raw


class ContractTest(unittest.TestCase):
    def test_columns_match(self):
        self.assertEqual(check_columns(raw([("ENG-G1", "2027-02-01 00:00", "1")]), RAW_READINGS), ([], []))

    def test_missing_and_extra_columns(self):
        df = pd.DataFrame({"Meter": ["x"], "timestamp": ["y"], "Energy": ["1"], "source_line": [2]})
        self.assertEqual(check_columns(df, RAW_READINGS), (["kwh", "meter_id"], ["Energy", "Meter"]))

    def test_required_value(self):
        v = check_values(raw([("", "2027-02-01 00:00", "1"), ("ENG-G1", "2027-02-01 00:00", "")]), RAW_READINGS)
        self.assertEqual([(x.line, x.column, x.rule) for x in v], [(2, "meter_id", "required")])

    def test_pattern(self):
        df = pd.DataFrame({"meter_id": ["ENG-G1", "eng-g1", "ENG-X1"], "source": ["grid"] * 3, "capacity_kw": ["1"] * 3,
                           "location_building": ["B"] * 3, "source_line": [2, 3, 4]})
        v = check_values(df, METER)
        self.assertEqual([(x.line, x.value, x.rule) for x in v], [(3, "eng-g1", "pattern"), (4, "ENG-X1", "pattern")])

    def test_allowed_values(self):
        df = pd.DataFrame({"meter_id": ["ENG-G1", "ENG-D1"], "source": ["grid", "diesel"], "capacity_kw": ["1", "2"],
                           "location_building": ["B", "B"], "location_zone": ["North", ""]})
        v = check_values(df, METER)
        self.assertEqual([(x.line, x.column, x.value, x.rule) for x in v], [(2, "source", "diesel", "allowed")])

    def test_register_meets_its_contract(self):
        m = read_meters(os.path.join(DATA, "meters.json")).astype(str)
        self.assertEqual(check_columns(m, METER)[0], [])
        self.assertEqual(check_values(m, METER), [])

    def test_summary_counts(self):
        v = check_values(raw([("", "", "1"), ("", "t", "2")]), RAW_READINGS)
        self.assertEqual(summarise(v), [(("meter_id", "required"), 2), (("timestamp", "required"), 1)])


if __name__ == "__main__":
    unittest.main()
