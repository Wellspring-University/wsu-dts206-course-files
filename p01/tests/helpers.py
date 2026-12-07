# WSU-DTS 206 MeterFlow | helpers shared by the tests: small frames and a temporary folder
import os
import shutil
import tempfile

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
DATA = os.path.join(PROJECT, "data")


class TempDirMixin:
    """Gives each test self.tmp, a new empty folder that is deleted afterwards."""

    def setUp(self):
        super().setUp()
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        super().tearDown()

    def write(self, name, text):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return path


def meters():
    """A small meter register, shaped like read_meters() returns it."""
    return pd.DataFrame({"meter_id": ["ENG-G1", "ENG-D1", "LIB-S1"], "source": ["grid", "generator", "solar"],
                         "capacity_kw": [100, 150, 40], "installed": ["2023-05-15", "2024-01-15", "2024-03-15"],
                         "location_building": ["Engineering Block", "Engineering Block", "Library"],
                         "location_zone": ["North", "North", "Central"]})


def raw(rows):
    """Raw vendor-A text rows [(meter_id, timestamp, kwh), ...] as read_readings() would give them."""
    df = pd.DataFrame(rows, columns=["meter_id", "timestamp", "kwh"], dtype=str)
    df["source_line"] = range(2, len(df) + 2)
    return df
