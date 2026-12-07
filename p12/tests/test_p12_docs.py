# WSU-DTS 206 MeterFlow | Practical 12 tests: data dictionary and lineage
import os
import unittest

from meterflow.docs import data_dictionary, data_dictionary_file, lineage, rule_text
from meterflow.ingest import read_meters
from meterflow.load import connect, init_db, load_meters
from meterflow.pipeline import process_file
from meterflow.schema import METER, READING
from tests.helpers import DATA, TempDirMixin


class DocsTest(TempDirMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.conn = connect(os.path.join(self.tmp, "w.db"))
        init_db(self.conn)
        meters = read_meters(os.path.join(DATA, "meters.json"))
        load_meters(self.conn, meters)
        process_file(self.conn, os.path.join(DATA, "inbox", "readings_2027-02.csv"), meters, run_id="RUN-A")

    def tearDown(self):
        self.conn.close()
        super().tearDown()

    def test_rule_text(self):
        self.assertEqual(rule_text(METER.fields[1]), "one of grid, generator, solar")
        self.assertEqual(rule_text(READING.fields[2]), ">= 0")

    def test_dictionary_rows(self):
        rows = {r[0]: r for r in data_dictionary(self.conn, READING, "reading")}
        self.assertEqual(list(rows), READING.names)
        self.assertEqual(rows["kwh"][:5], ["kwh", "REAL", "yes", ">= 0", 0])
        self.assertEqual(rows["meter_id"][5], "ADM-G1")
        self.assertEqual(rows["run_id"][4], 0)

    def test_dictionary_file(self):
        path = data_dictionary_file(self.conn, os.path.join(self.tmp, "docs", "DD.md"))
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("## Table `reading` (9972 rows)", text)
        self.assertIn("| location_zone | TEXT | no | one of North, Central, South |", text)

    def test_lineage(self):
        line = self.conn.execute("SELECT source_line FROM reading WHERE meter_id = 'ENG-G1' AND ts = '2027-02-03 14:00'").fetchone()[0]
        info = lineage(self.conn, " eng-g1", "2027-02-03 14:00")
        self.assertEqual((info["source_file"], info["source_line"], info["run_id"], info["run_status"]),
                         ("readings_2027-02.csv", line, "RUN-A", "succeeded"))
        self.assertEqual(len(info["sha256"]), 64)
        self.assertIsNotNone(info["loaded_at"])

    def test_lineage_of_nothing(self):
        self.assertIsNone(lineage(self.conn, "ENG-G1", "2030-01-01 00:00"))


if __name__ == "__main__":
    unittest.main()
