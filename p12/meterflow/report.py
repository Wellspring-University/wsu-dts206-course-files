# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  report.py: a monitoring report anyone can read after a run (Practical 11)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
import os

import matplotlib
matplotlib.use("Agg")                      # draw to files only: no window, works on a server
import matplotlib.pyplot as plt  # noqa: E402

from . import config  # noqa: E402
from .monitor import completeness, daily_by_source, evaluate, freshness, reject_rates  # noqa: E402

COLOURS = {"grid": "#2E74B5", "generator": "#C55A11", "solar": "#BF9000"}


def chart(daily, path):
    fig, ax = plt.subplots(figsize=(8, 3.4), dpi=150)
    bottom = None
    for src in ("grid", "generator", "solar"):
        if src in daily.columns:
            ax.bar(range(len(daily)), daily[src] / 1000, bottom=bottom, color=COLOURS[src], label=src, width=0.8)
            bottom = daily[src] / 1000 if bottom is None else bottom + daily[src] / 1000
    ax.set_xticks(range(0, len(daily), 2), [d[5:] for d in daily.index[::2]], rotation=0, fontsize=7)
    ax.set_ylabel("MWh per day")
    ax.set_title("Campus energy by source, per day", loc="left")
    ax.legend(frameon=False, ncol=3, fontsize=8, loc="lower right", bbox_to_anchor=(1.0, 1.0))
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def write_report(conn, out_dir=config.REPORT_DIR, start=None, end=None):
    start = start or config.PERIOD_START.strftime("%Y-%m-%d %H:%M")
    end = end or conn.execute("SELECT date(MAX(ts), '+1 day') || ' 00:00' FROM reading").fetchone()[0] or start
    os.makedirs(out_dir, exist_ok=True)
    compl, rates, fresh = completeness(conn, start, end), reject_rates(conn), freshness(conn)
    alerts = evaluate(compl, rates, fresh)
    daily = daily_by_source(conn)
    chart(daily, os.path.join(out_dir, "daily_energy.png"))
    md = [f"# MeterFlow monitoring report", "", f"Period: {start} to {end} (end not included)", "",
          f"**{sum(a.level == 'FAIL' for a in alerts)} FAIL, {sum(a.level == 'WARN' for a in alerts)} WARN**", ""]
    md += ["## Alerts", ""] + ([f"- {a.level} {a.check} {a.subject}: {a.value} (limit {a.limit})" for a in alerts] or ["- none"])
    md += ["", "## Completeness", "", "| Meter | Source | Expected | Actual | % |", "|---|---|---:|---:|---:|"]
    md += [f"| {r.meter_id} | {r.source} | {r.expected} | {r.actual} | {r.pct} |" for r in compl.itertuples()]
    md += ["", "## Files", "", "| File | Rows in | Rejected | % |", "|---|---:|---:|---:|"]
    md += [f"| {r.source_file} | {r.rows_in} | {r.rejected} | {r.pct} |" for r in rates.itertuples()]
    md += ["", "## Energy per day", "", "![Daily energy by source](daily_energy.png)", ""]
    path = os.path.join(out_dir, "report.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    return path
