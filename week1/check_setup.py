# WSU-DTS 206 Data Engineering Laboratory
# Week 1  |  check_setup.py: is this computer ready for the practicals?
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
# Run inside your activated virtual environment:  python check_setup.py
import shutil
import sqlite3
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version

ok = True


def report(name, good, hint=""):
    global ok
    ok &= bool(good)
    print(f"[{'OK' if good else '!!'}] {name}" + ("" if good else f"  ->  {hint}"))


report(f"Python {sys.version.split()[0]} (3.12 or newer)", sys.version_info >= (3, 12), "install Python 3.12+ from python.org")
report("running inside a virtual environment", sys.prefix != sys.base_prefix, "python -m venv .venv, then activate it")
for pkg, major in (("pandas", 3), ("matplotlib", 3)):
    try:
        v = version(pkg)
        report(f"{pkg} {v}", int(v.split(".")[0]) >= major, "pip install -r requirements.txt")
    except PackageNotFoundError:
        report(pkg, False, "pip install -r requirements.txt")
report(f"SQLite {sqlite3.sqlite_version} (3.35 or newer)", tuple(map(int, sqlite3.sqlite_version.split("."))) >= (3, 35), "update Python")
git = shutil.which("git")
report("Git installed", git, "install Git from git-scm.com")
if git:
    name = subprocess.run([git, "config", "user.name"], capture_output=True, text=True).stdout.strip()
    report(f"Git user.name set ({name or 'missing'})", name, 'git config --global user.name "Your Name"')
print("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED: fix the lines marked !! and run again")
