#!/usr/bin/env python3
"""Extract a contiguous time-window from the full workload.

Unlike random sampling, time-window extraction preserves the original
arrival density and temporal locality — the characteristics that make
the workload "real." This is critical for scheduling experiments:
a randomly diluted workload makes all schedulers look similar because
cores are idle most of the time.
"""

import argparse
from pathlib import Path

import pandas as pd


def main():
    parser = argparse.ArgumentParser(
        description="Extract a dense contiguous time-window from workload.csv"
    )
    parser.add_argument(
        "--input", type=Path, default=Path("data/processed/workload.csv")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("data/processed/workload_2k_dense.csv")
    )
    parser.add_argument("--n-jobs", type=int, default=2000)
    parser.add_argument("--target-util", type=float, default=0.90)
    args = parser.parse_args()

    df = pd.read_csv(args.input)
    df = df.sort_values("arrival_time").reset_index(drop=True)

    print(f"Loaded {len(df)} jobs from {args.input}")
    print(f"Searching for {args.n_jobs}-job window near {args.target_util:.0%} utilization...\n")

    best = None
    best_diff = float("inf")
    n = args.n_jobs
    step = max(1, n // 100)

    for i in range(0, len(df) - n, step):
        window = df.iloc[i : i + n]
        total_work = window["cpu_burst"].sum()
        duration = window["arrival_time"].max() - window["arrival_time"].min()
        if duration > 0:
            util = total_work / (4 * duration)
            diff = abs(util - args.target_util)
            if diff < best_diff:
                best_diff = diff
                t0 = window["arrival_time"].min()
                t1 = window["arrival_time"].max()
                hpc2n = (window["source_log"] == "HPC2N-2002-2.2-cln").sum()
                sdsc = n - hpc2n
                best = (i, duration, util, t0, t1, hpc2n, sdsc)

    if best is None:
        print("No suitable window found.")
        return

    i, duration, util, t0, t1, hpc2n, sdsc = best
    subset = df.iloc[i : i + n].copy()

    # Shift arrival_time to start at 0
    min_arrival = subset["arrival_time"].min()
    subset["arrival_time"] = subset["arrival_time"] - min_arrival

    # Re-assign sequential job_ids
    subset["job_id"] = range(len(subset))
    subset = subset[["job_id", "arrival_time", "cpu_burst", "source_log"]]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    subset.to_csv(args.output, index=False)

    print(f"Window extracted: {len(subset)} jobs")
    print(f"  Original arrival range:  [{t0:.0f}, {t1:.0f}]")
    print(f"  Duration:                {duration:.0f}s ({duration/86400:.1f} days)")
    print(f"  CPU utilization:         {util:.1%}")
    print(f"  Source split:            HPC2N={hpc2n}, SDSC={sdsc}")
    print(f"  Mean cpu_burst:          {subset['cpu_burst'].mean():.0f}s")
    print(f"  Arrival after shift:     [{subset['arrival_time'].min():.0f}, {subset['arrival_time'].max():.0f}]")
    print(f"Saved to {args.output.resolve()}")


if __name__ == "__main__":
    main()
