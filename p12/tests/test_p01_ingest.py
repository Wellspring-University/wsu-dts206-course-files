# WSU-DTS 206 MeterFlow | Practical 1 tests: reading files as they are, and recording provenance
import csv
import os
import unittest
from datetime import datetime, timezone

from meterflow.ingest import append_manifest, file_sha256, provenance, read_meters, read_readings
from tests.helpers import DATA, TempDirMixin


class IngestTest(TempDirMixin, unittest.TestCase):
    def test_sha256_of_known_bytes(self):
        path = self.write("abc.txt", "abc")
        self.assertEqual(file_sha256(path), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_one_changed_byte_changes_the_fingerprint(self):
        a = self.write("a.csv", "meter_id,timestamp,kwh\nENG-G1,2027-02-01 00:00,10.5\n")
        b = self.write("b.csv", "meter_id,timestamp,kwh\nENG-G1,2027-02-01 00:00,10.6\n")
        self.assertNotEqual(file_sha256(a), file_sha256(b))
        self.assertEqual(file_sha256(a), file_sha256(a))

    def test_large_file_is_read_in_blocks(self):
        path = self.write("big.txt", "x" * 300_000)
        self.assertEqual(len(file_sha256(path)), 64)

    def test_values_arrive_as_text_unchanged(self):
        path = self.write("r.csv", "meter_id,timestamp,kwh\n007,2027-02-01 00:00,N/A\nENG-G1,2027-02-01 01:00,\"1,204.50\"\n")
        df = read_readings(path)
        self.assertEqual(list(df["meter_id"]), ["007", "ENG-G1"])
        self.assertEqual(list(df["kwh"]), ["N/A", "1,204.50"])
        self.assertEqual(list(df["source_line"]), [2, 3])

    def test_meter_register_is_flattened(self):
        m = read_meters(os.path.join(DATA, "meters.json"))
        self.assertEqual(len(m), 18)
        self.assertIn("location_building", m.columns)
        self.assertTrue(m["meter_id"].is_unique)

    def test_provenance_record(self):
        path = self.write("r.csv", "meter_id,timestamp,kwh\nENG-G1,2027-02-01 00:00,1\nENG-G1,2027-02-01 01:00,2\n")
        rec = provenance(path, read_readings(path), now=datetime(2027, 3, 2, 8, 0, tzinfo=timezone.utc))
        self.assertEqual((rec["source_file"], rec["rows"], rec["columns"], rec["bytes"]), ("r.csv", 2, "meter_id|timestamp|kwh", 75))
        self.assertEqual(rec["sha256"], file_sha256(path))
        self.assertEqual(rec["ingested_at"], "2027-03-02T08:00:00+00:00")

    def test_manifest_has_one_header(self):
        path = self.write("r.csv", "meter_id,timestamp,kwh\nENG-G1,2027-02-01 00:00,1\n")
        man = os.path.join(self.tmp, "manifest.csv")
        for _ in range(2):
            append_manifest(man, provenance(path, read_readings(path)))
        with open(man, encoding="utf-8") as f:
            rows = list(csv.reader(f))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0][0], "source_file")


if __name__ == "__main__":
    unittest.main()
