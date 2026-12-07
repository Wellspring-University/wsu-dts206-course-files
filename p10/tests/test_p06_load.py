# WSU-DTS 206 MeterFlow | Practical 6 tests: loading into SQLite, and counts that reconcile
import os
import sqlite3
import unittest

from meterflow.ingest import read_meters
from meterflow.load import connect, init_db, load_meters
from meterflow.pipeline import ContractError, process_file
from tests.helpers import DATA, TempDirMixin

GOOD = "meter_id,timestamp,kwh\n" + "".join(f"ENG-G1,2027-02-01 {h:02d}:00,{h + 0.5}\n" for h in range(5))


class LoadTest(TempDirMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.conn = connect(os.path.join(self.tmp, "w.db"))
        init_db(self.conn)
        self.meters = read_meters(os.path.join(DATA, "meters.json"))
        load_meters(self.conn, self.meters)

    def tearDown(self):
        self.conn.close()
        super().tearDown()

    def count(self, table="reading"):
        return self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def test_meters_loaded(self):
        self.assertEqual(self.count("meter"), 18)

    def test_small_file(self):
        c = process_file(self.conn, self.write("readings_t.csv", GOOD), self.meters)
        self.assertEqual((c.rows_in, c.valid, c.written), (5, 5, 5))
        self.assertEqual(self.count(), 5)
        row = self.conn.execute("SELECT * FROM reading WHERE ts = '2027-02-01 03:00'").fetchone()
        self.assertEqual((row["kwh"], row["source_file"], row["source_line"]), (3.5, "readings_t.csv", 5))

    def test_rejects_are_stored(self):
        c = process_file(self.conn, self.write("readings_t.csv", GOOD + "XYZ-G1,2027-02-01 00:00,1\nENG-G1,2027-02-02 00:00,-1\n"), self.meters)
        self.assertEqual((c.valid, c.rejected), (5, 2))
        self.assertEqual(sorted(r[0] for r in self.conn.execute("SELECT reason FROM reject")), ["negative_kwh", "unknown_meter"])

    def test_the_constraints_protect_the_table(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO reading VALUES ('ENG-G1', '2027-02-01 00:00', -1, 'x', 2, NULL)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO reading VALUES ('NOPE-1', '2027-02-01 00:00', 1, 'x', 2, NULL)")

    def test_wrong_columns_refuse_the_file(self):
        with self.assertRaises(ContractError):
            process_file(self.conn, self.write("readings_bad.csv", "Meter,Time,Energy\nENG-G1,2027-02-01 00:00,1\n"), self.meters)
        self.assertEqual(self.count(), 0)

    def test_the_real_file_reconciles(self):
        c = process_file(self.conn, os.path.join(DATA, "inbox", "readings_2027-02.csv"), self.meters)
        self.assertTrue(c.reconciles())
        self.assertEqual((c.rows_in, c.valid, c.rejected, c.exact_duplicates), (10086, 9972, 74, 40))
        self.assertEqual(self.count(), 9972)


if __name__ == "__main__":
    unittest.main()
