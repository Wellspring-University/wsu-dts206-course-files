# WSU-DTS 206 MeterFlow | Practical 9 tests: a failed load leaves nothing behind, and a rerun recovers
import os
import unittest

from meterflow.ingest import read_meters
from meterflow.load import SimulatedFailure, connect, init_db, load_meters, transaction, unfinished_runs
from meterflow.pipeline import process_file
from tests.helpers import DATA, TempDirMixin

REAL = os.path.join(DATA, "inbox", "readings_2027-02.csv")


class RecoveryTest(TempDirMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.conn = connect(os.path.join(self.tmp, "w.db"))
        init_db(self.conn)
        self.meters = read_meters(os.path.join(DATA, "meters.json"))
        load_meters(self.conn, self.meters)

    def tearDown(self):
        self.conn.close()
        super().tearDown()

    def count(self, table):
        return self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def test_transaction_commits(self):
        with transaction(self.conn):
            self.conn.execute("INSERT INTO reading VALUES ('ENG-G1', '2027-02-01 00:00', 1, 'x', 2, NULL)")
        self.assertEqual(self.count("reading"), 1)

    def test_transaction_rolls_back(self):
        with self.assertRaises(RuntimeError):
            with transaction(self.conn):
                self.conn.execute("INSERT INTO reading VALUES ('ENG-G1', '2027-02-01 00:00', 1, 'x', 2, NULL)")
                raise RuntimeError("half-way")
        self.assertEqual(self.count("reading"), 0)

    def test_failed_load_leaves_nothing(self):
        with self.assertRaises(SimulatedFailure):
            process_file(self.conn, REAL, self.meters, run_id="R1", fail_after=5000)
        self.assertEqual((self.count("reading"), self.count("reject"), self.count("load_log")), (0, 0, 0))
        runs = unfinished_runs(self.conn)
        self.assertEqual([(r["run_id"], r["status"]) for r in runs], [("R1", "failed")])
        self.assertIn("SimulatedFailure", runs[0]["message"])

    def test_rerun_after_failure_loads_everything_once(self):
        with self.assertRaises(SimulatedFailure):
            process_file(self.conn, REAL, self.meters, run_id="R1", fail_after=5000)
        c = process_file(self.conn, REAL, self.meters, run_id="R2")
        self.assertEqual((c.written, self.count("reading"), self.count("reject")), (9972, 9972, 74))
        status = dict(self.conn.execute("SELECT run_id, status FROM run").fetchall())
        self.assertEqual(status, {"R1": "failed", "R2": "succeeded"})

    def test_unfinished_runs_lists_only_problems(self):
        process_file(self.conn, REAL, self.meters, run_id="OK")
        self.assertEqual(unfinished_runs(self.conn), [])


if __name__ == "__main__":
    unittest.main()
