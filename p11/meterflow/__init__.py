# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  a small, reproducible data pipeline for the campus energy meters
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""MeterFlow ingests the meter readings exported by two vendors, checks them against a schema contract,
cleans and validates them, and loads them into an SQLite warehouse that can be rebuilt at any time."""
__version__ = "1.0.0"
