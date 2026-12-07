# WSU-DTS 206 MeterFlow | Practicals 6 to 9: run the pipeline on one file and show the counts
# Run from the project folder:  python -m tools.run_once data/inbox/readings_2027-02.csv [--fail-after N]
import argparse
import sys

from meterflow import config
from meterflow.ingest import read_meters
from meterflow.load import connect, init_db, load_meters
from meterflow.logs import new_run_id, setup_logging
from meterflow.pipeline import process_file


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--db", default=config.DB_PATH)
    ap.add_argument("--fail-after", type=int, default=None, help="simulate a crash after this many rows (P9)")
    args = ap.parse_args()
    run_id = new_run_id()
    setup_logging(config.LOG_PATH, run_id)
    conn = connect(args.db)
    init_db(conn)
    meters = read_meters(config.METERS_PATH)
    load_meters(conn, meters)
    for path in args.files:
        c = process_file(conn, path, meters, run_id=run_id, rejects_dir=config.REJECTS_DIR, fail_after=args.fail_after)
        print(c.summary())
    total = conn.execute("SELECT COUNT(*), ROUND(SUM(kwh), 1) FROM reading").fetchone()
    print(f"warehouse: {total[0]} readings, {total[1]} kWh in total")


if __name__ == "__main__":
    sys.exit(main())
