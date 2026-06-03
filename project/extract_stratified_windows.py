#!/usr/bin/env python3
"""Extract dense time-window subsets for short, medium, and long job groups.

Unlike random sampling, contiguous time-window extraction preserves
arrival density, burstiness, and temporal locality — the characteristics
that create scheduling pressure and make algorithm differences observable.
"""

import argparse
from pathlib import Path

import pandas as pd


def extract_window(group_df, group_label, sizes, target_util, out_dir):
    """Find the contiguous window of `size` jobs closest to target utilization."""
    best = None
    best_diff = float("inf")

    for n in sizes:
        if n > len(group_df):
            continue
        step = max(1, n // 100)
        for i in range(0, len(group_df) - n, step):
            window = group_df.iloc[i : i + n]
            work = window["cpu_burst"].sum()
            dur = window["arrival_time"].max() - window["arrival_time"].min()
            if dur <= 0:
                continue
            util = work / (4 * dur)
            diff = abs(util - target_util)
            if diff < best_diff:
                best_diff = diff
                best = (i, n, dur, util)

    if best is None:
        print(f"  {group_label}: No window found")
        return None

    i, n, dur, util = best
    subset = group_df.iloc[i : i + n].copy()
    t0 = subset["arrival_time"].min()
    subset["arrival_time"] = subset["arrival_time"] - t0
    subset["job_id"] = range(len(subset))
    subset = subset[["job_id", "arrival_time", "cpu_burst", "source_log"]]

    fname = out_dir / f"workload_{group_label.lower().replace(' ', '_')}.csv"
    subset.to_csv(fname, index=False)

    src_counts = subset["source_log"].value_counts().to_dict()
    src_str = ", ".join(f"{k.split('-')[0]}:{v}" for k, v in src_counts.items())

    print(f"  {group_label}: {n} jobs  →  {fname.name}")
    print(f"    duration     = {dur:.0f}s ({dur/86400:.1f} days)")
    print(f"    utilization  = {util:.1%}  (target {target_util:.0%})")
    print(f"    mean burst   = {subset['cpu_burst'].mean():.0f}s")
    print(f"    max burst    = {subset['cpu_burst'].max():.0f}s")
    print(f"    sources      = {src_str}")
    print()
    return fname


def main():
    parser = argparse.ArgumentParser(
        description="Extract dense time-window subsets per job-length group"
    )
    parser.add_argument("--input", type=Path, default=Path("data/processed/workload.csv"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(args.input)
    df = df.sort_values("arrival_time").reset_index(drop=True)

    # Job-length categories
    short = df[df["cpu_burst"] <= 50].reset_index(drop=True)
    medium = df[(df["cpu_burst"] > 50) & (df["cpu_burst"] <= 5000)].reset_index(drop=True)
    long = df[df["cpu_burst"] > 5000].reset_index(drop=True)

    print(f"Full dataset: {len(df)} jobs")
    print(f"  Short  (<= 50s):     {len(short):>6}  ({len(short)/len(df)*100:.1f}%)")
    print(f"  Medium (50-5000s):   {len(medium):>6}  ({len(medium)/len(df)*100:.1f}%)")
    print(f"  Long   (> 5000s):    {len(long):>6}  ({len(long)/len(df)*100:.1f}%)")
    print()

    # Short jobs: target 250% utilization.
    # Short jobs arrive in dense bursts; lower targets would pick
    # artificially sparse windows with no scheduling pressure.
    # At 250%, the system is 2.5× overloaded — queues will build.
    extract_window(short, "Short", [200, 300, 400], target_util=2.50, out_dir=args.out_dir)

    # Medium jobs: target 80% — moderate scheduling pressure
    extract_window(medium, "Medium", [800, 1000, 1200], target_util=0.80, out_dir=args.out_dir)

    # Long jobs: target 80% — moderate scheduling pressure
    extract_window(long, "Long", [600, 800, 1000], target_util=0.80, out_dir=args.out_dir)


if __name__ == "__main__":
    main()
