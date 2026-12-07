# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  __main__.py: the command line (Practical 10; report P11; docs and trace P12)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""python -m meterflow run | env | report | docs | trace METER_ID "YYYY-MM-DD HH:00"   (add --help to any of them)"""
import argparse
import sys

from . import config
from .runner import environment_record, run


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m meterflow")
    sub = ap.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run", help="load every file in the inbox")
    r.add_argument("--db", default=config.DB_PATH)
    r.add_argument("--inbox", default=config.INBOX)
    r.add_argument("--meters", default=config.METERS_PATH)
    r.add_argument("--log", default=config.LOG_PATH)
    r.add_argument("--fail-after", type=int, default=None, help="simulate a crash after this many rows")
    sub.add_parser("env", help="write ENVIRONMENT.txt (Python, OS, package versions)")
    rep = sub.add_parser("report", help="write the monitoring report")
    rep.add_argument("--db", default=config.DB_PATH)
    d = sub.add_parser("docs", help="write docs/DATA_DICTIONARY.md from the contracts and the warehouse")
    d.add_argument("--db", default=config.DB_PATH)
    t = sub.add_parser("trace", help="show where one reading came from")
    t.add_argument("meter_id")
    t.add_argument("ts", help='"YYYY-MM-DD HH:00"')
    t.add_argument("--db", default=config.DB_PATH)
    args = ap.parse_args(argv)
    if args.command == "run":
        return run(args.db, args.inbox, args.meters, args.log, fail_after=args.fail_after)
    if args.command == "env":
        print("wrote", environment_record())
        return 0
    if args.command == "report":
        from .load import connect
        from .report import write_report
        print("wrote", write_report(connect(args.db), config.REPORT_DIR))
        return 0
    from .docs import data_dictionary_file, lineage
    from .load import connect
    if args.command == "docs":
        print("wrote", data_dictionary_file(connect(args.db)))
        return 0
    if args.command == "trace":
        info = lineage(connect(args.db), args.meter_id, args.ts)
        if info is None:
            print(f"no reading for {args.meter_id} at {args.ts}")
            return 1
        for k, v in info.items():
            print(f"{k:>14}: {v}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
