# WSU-DTS 206 Data Engineering Laboratory
# Week 1  |  first_look.py: read a small file with pandas and summarise it
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
# Run:  python first_look.py
import pandas as pd


def daily_totals(df):
    """Total kWh per day, from a frame with 'timestamp' (text) and 'kwh' (number) columns."""
    df = df.assign(day=pd.to_datetime(df["timestamp"]).dt.date.astype(str))
    return df.groupby("day")["kwh"].sum().round(2)


if __name__ == "__main__":
    df = pd.read_csv("sample_readings.csv")
    print(df.head())
    print("\ncolumns and types:")
    print(df.dtypes)
    print(f"\nrows: {len(df)}   meters: {df['meter_id'].nunique()}")
    print("\nkWh per day:")
    print(daily_totals(df))
