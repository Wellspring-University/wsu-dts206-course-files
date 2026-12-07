# WSU-DTS 206 MeterFlow | Practical 7 tests: a rerun must change nothing; a corrected file must change only what changed
import os
import unittest

from meterflow.ingest import read_meters
from meterflow.load import already_loaded, connect, init_db, load_meters
from meterflow.pipeline import process_file
from tests.helpers import DATA, TempDirMixin

FIRST = "meter_id,timestamp,kwh\n" + "".join(f"ENG-G1,2027-02-01 {h:02d}:00,{h + 0.5}\n" for h in range(6))


class RerunTest(TempDirMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.conn = connect(os.path.join(self.tmp, "w.db"))
        init_db(self.conn)
        self.meters = read_meters(os.path.join(DATA, "meters.json"))
        load_meters(self.conn, self.meters)

    def tearDown(self):
        self.conn.close()
        super().tearDown()

    def total(self):
        return tuple(self.conn.execute("SELECT COUNT(*), ROUND(SUM(kwh), 2) FROM reading").fetchone())

    def test_same_file_twice_is_skipped(self):
        path = self.write("readings_a.csv", FIRST)
        process_file(self.conn, path, self.meters)
        before = self.total()
        c = process_file(self.conn, path, self.meters)
        self.assertTrue(c.skipped)
        self.assertEqual(self.total(), before)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM reject").fetchone()[0], 0)

    def test_already_loaded(self):
        path = self.write("readings_a.csv", FIRST)
        c = process_file(self.conn, path, self.meters)
        row = self.conn.execute("SELECT sha256 FROM load_log").fetchone()
        self.assertTrue(already_loaded(self.conn, row[0]))
        self.assertFalse(already_loaded(self.conn, "0" * 64))

    def test_same_rows_in_a_new_file_write_nothing(self):
        process_file(self.conn, self.write("readings_a.csv", FIRST), self.meters)
        c = process_file(self.conn, self.write("readings_a_copy.csv", FIRST.replace("\n", "\r\n")), self.meters)
        self.assertEqual((c.valid, c.written), (6, 0))
        self.assertEqual(self.total(), (6, 18.0))

    def test_correction_updates_only_changed_rows(self):
        process_file(self.conn, self.write("readings_a.csv", FIRST), self.meters)
        fixed = FIRST.replace("2027-02-01 02:00,2.5", "2027-02-01 02:00,4.0") + "ENG-G1,2027-02-01 06:00,7.0\n"
        c = process_file(self.conn, self.write("readings_b.csv", fixed), self.meters)
        self.assertEqual(c.written, 2)
        self.assertEqual(self.total(), (7, 26.5))
        row = self.conn.execute("SELECT kwh, source_file FROM reading WHERE ts = '2027-02-01 02:00'").fetchone()
        self.assertEqual(tuple(row), (4.0, "readings_b.csv"))

    def test_reexport_of_the_real_data(self):
        process_file(self.conn, os.path.join(DATA, "inbox", "readings_2027-02.csv"), self.meters)
        c = process_file(self.conn, os.path.join(DATA, "extra", "readings_2027-02-27_reexport.csv"), self.meters)
        self.assertEqual(c.written, 3)


if __name__ == "__main__":
    unittest.main()
