# MeterFlow runbook (Practical 12)

Complete every section so that someone who has never seen MeterFlow can run it, check it and recover it on their
own. Your peer tester in the capstone will follow this document exactly.

## 1. What MeterFlow does
One paragraph: the sources, the warehouse, who uses the data.

## 2. Setting up on a new computer
1. Install Python 3.12 or newer.
2. `python -m venv .venv` and activate it (Windows: `.venv\Scripts\activate`; macOS/Linux: `source .venv/bin/activate`).
3. `pip install -r requirements.txt`
4. `python -m unittest` (all tests must pass)

## 3. A normal run
- Put new files in `data/inbox/` (vendor A `readings_*.csv`, vendor B `solar_*.csv`).
- Run `python -m meterflow run`. Exit code 0 = all done, 1 = some files failed, 2 = the run could not start.
- Read `reports/report.md`. What do WARN and FAIL mean, and who must be told?

## 4. When something goes wrong
| Symptom | Where to look | What to do |
|---|---|---|
| Exit code 1 | `logs/meterflow.log`, lines with ERROR | |
| A file was refused (contract) | | |
| Many rejected rows | `rejects/<file>.rejects.csv` | |
| A run crashed half-way | `SELECT * FROM run WHERE status != 'succeeded'` | |
| A vendor sends a corrected file | | |

## 5. Rebuilding the warehouse from scratch
Which files and commands rebuild `warehouse.db` exactly? Why is that possible?

## 6. Contacts and schedule
Who owns the data, who to call, when the pipeline runs.
