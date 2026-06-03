#!/usr/bin/env python3
"""Validate workload.csv meets all quality checks."""

import argparse
from pathlib import Path

import pandas as pd


def check(name: str, condition: bool, detail: str = "") -> bool:
    status = "PASS" if condition else "FAIL"
    msg = f"[{status}] {name}"
    if detail and not condition:
        msg += f"  ({detail})"
    print(msg)
    return condition


def main():
    parser = argparse.ArgumentParser(description="Validate processed workload CSV")
    parser.add_argument(
        "input", type=Path, nargs="?", default=Path("data/processed/workload.csv"),
        help="Path to workload.csv"
    )
    args = parser.parse_args()

    if not args.input.exists():
        print(f"ERROR: {args.input} not found. Run preprocess.py first.")
        return

    df = pd.read_csv(args.input)
    print(f"Loaded {len(df)} rows from {args.input}\n")

    all_pass = True

    all_pass &= check("arrival_time >= 0", (df["arrival_time"] >= 0).all())
    all_pass &= check("arrival_time starts at 0", df["arrival_time"].min() == 0,
                       f"min is {df['arrival_time'].min()}")

    all_pass &= check("cpu_burst > 0", (df["cpu_burst"] > 0).all())
    all_pass &= check("no duplicate job_ids", df["job_id"].is_unique)
    all_pass &= check("at least 500 jobs", len(df) >= 500,
                       f"only {len(df)} jobs")

    time_span_hours = (df["arrival_time"].max() - df["arrival_time"].min()) / 3600.0
    all_pass &= check("time span >= 1 hour", time_span_hours >= 1,
                       f"span is {time_span_hours:.2f} hours")

    required_cols = {"job_id", "arrival_time", "cpu_burst", "source_log"}
    all_pass &= check("required columns present", required_cols.issubset(df.columns),
                       f"missing: {required_cols - set(df.columns)}")

    print(f"\n{'=' * 40}")
    print("Overall:", "PASS" if all_pass else "FAIL")


if __name__ == "__main__":
    main()
