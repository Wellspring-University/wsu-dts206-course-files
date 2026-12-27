# WSU-DTS 206: Data Engineering Laboratory (course files)

Faculty of Computing, Wellspring University · Version 1.0 (December 2026)

These are the files you need for the WSU-DTS 206 practicals. Use them with the Practical Manual. Across the
semester you build **MeterFlow**, a pipeline that ingests a month of campus electricity readings from two vendors,
cleans and validates them, loads them into a SQLite warehouse and monitors and documents the result, in Python with pandas.

## Getting the files

Download them as a ZIP (green **Code** button, then **Download ZIP**) or, once you have Git installed:

```bash
git clone https://github.com/Wellspring-University/wsu-dts206-course-files dts206
```

## What is here

| Folder | Contents |
|---|---|
| `week1/` | Week 1 orientation: `check_setup.py`, `first_look.py`, its tests and a small sample file. |
| `p01/` to `p12/` | The MeterFlow project as it should be at the **start** of each practical: everything from earlier practicals finished, and this practical's work marked `TODO`. Each folder has a README listing its TODOs. The data is in `data/`. |
| `p12/data/capstone/` | The new source for the capstone (vendor C) and its meters. |

Start your own project from `p01/` in Week 2 and keep working in it. Each week, copy only the new files from the next
folder. If you fall behind, copy the whole next folder and carry on from there: no one is blocked by last week.

## Before Practical 1

You need **Python 3.12 or newer**. Follow the manual's Preliminary section, then:

```bash
cp -r p01 meterflow && cd meterflow
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python ../week1/check_setup.py                         # must end with ALL CHECKS PASSED
python -m unittest                                     # this practical's tests fail until you finish the TODOs
```

## Rules

- All data in these files is synthetic. Never edit the files in `data/`: the pipeline must handle them as they are.
- Never commit `warehouse.db`, `logs/`, `rejects/`, `reports/` or `manifest.csv`: they are generated (the `.gitignore` already excludes them).

## Copyright

Copyright © 2026 A. S. Olayinka. All rights reserved. Registered WSU-DTS 206 students may use these files for their course work. See `NOTICE.txt`.
