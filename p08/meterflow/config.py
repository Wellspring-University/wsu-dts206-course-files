# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  config.py: the settings every stage shares (Practical 6)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""Settings live in one place, not scattered through the code. Paths are relative to the project folder."""
from datetime import datetime

DB_PATH = "warehouse.db"
METERS_PATH = "data/meters.json"
INBOX = "data/inbox"
REJECTS_DIR = "rejects"
LOG_PATH = "logs/meterflow.log"
REPORT_DIR = "reports"

# The pilot covers February and March 2027: readings outside this window are rejected (out_of_window).
PERIOD_START = datetime(2027, 2, 1)
PERIOD_END = datetime(2027, 4, 1)
