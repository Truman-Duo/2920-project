#!/usr/bin/env python3
"""Read all experiment group results and print a unified comparison table."""

import json
from pathlib import Path

GROUPS = ["short", "medium", "long", "mixed"]
ALGOS = ["FCFS", "SJF", "RR_q=2", "RR_q=5", "RR_q=10"]
METRICS = ["avg_waiting_time", "max_waiting_time", "cpu_utilization"]


def fmt_metric(d, key, width):
    if key == "cpu_utilization":
        return f"{d[key]:>{width}.1%}" if key in d else "N/A".rjust(width)
    return f"{d[key]:>{width}.0f}" if key in d else "N/A".rjust(width)


def main():
    results_dir = Path("results")

    # --- Table 1: Avg Waiting Time ---
    print("=" * 90)
    print("AVERAGE WAITING TIME (seconds)")
    print("=" * 90)
    header = f"{'Group':<8} {'Util':>7} {'Jobs':>6}"
    for a in ALGOS:
        header += f"  {a:>12}"
    print(header)
    print("-" * len(header))

    for group in GROUPS:
        summaries = {}
        for a in ALGOS:
            fname = results_dir / group / f"{a}_summary.json"
            if fname.exists():
                with open(fname) as f:
                    summaries[a] = json.load(f)

        if not summaries:
            continue

        ref = summaries[ALGOS[0]]
        n = ref["completed_jobs"]
        u = ref["cpu_utilization"]
        row = f"{group:<8} {u:>6.1%} {n:>6}"
        for a in ALGOS:
            if a in summaries:
                row += f"  {summaries[a]['avg_waiting_time']:>12.0f}"
            else:
                row += f"  {'N/A':>12}"
        print(row)

    # --- Table 2: Max Waiting Time ---
    print()
    print("=" * 90)
    print("MAXIMUM WAITING TIME (seconds)")
    print("=" * 90)
    header = f"{'Group':<8} {'Util':>7} {'Jobs':>6}"
    for a in ALGOS:
        header += f"  {a:>12}"
    print(header)
    print("-" * len(header))

    for group in GROUPS:
        summaries = {}
        for a in ALGOS:
            fname = results_dir / group / f"{a}_summary.json"
            if fname.exists():
                with open(fname) as f:
                    summaries[a] = json.load(f)

        if not summaries:
            continue

        ref = summaries[ALGOS[0]]
        n = ref["completed_jobs"]
        u = ref["cpu_utilization"]
        row = f"{group:<8} {u:>6.1%} {n:>6}"
        for a in ALGOS:
            if a in summaries:
                row += f"  {summaries[a]['max_waiting_time']:>12.0f}"
            else:
                row += f"  {'N/A':>12}"
        print(row)

    # --- Table 3: SJF vs FCFS Efficiency ---
    print()
    print("=" * 90)
    print("SJF / RR EFFICIENCY vs FCFS (lower is better)")
    print("=" * 90)
    print(f"{'Group':<8} {'FCFS':>10} {'SJF':>10} {'SJF/FCFS':>10}  {'RRq2/FCFS':>10}  {'RRq5/FCFS':>10}  {'RRq10/FCFS':>10}")
    print("-" * 75)

    for group in GROUPS:
        summaries = {}
        for a in ALGOS:
            fname = results_dir / group / f"{a}_summary.json"
            if fname.exists():
                with open(fname) as f:
                    summaries[a] = json.load(f)

        if not summaries:
            continue

        fcfs = summaries["FCFS"]["avg_waiting_time"]
        sjf_r = summaries["SJF"]["avg_waiting_time"] / fcfs if fcfs > 0 else 0
        rr2_r = summaries["RR_q=2"]["avg_waiting_time"] / fcfs if fcfs > 0 else 0
        rr5_r = summaries["RR_q=5"]["avg_waiting_time"] / fcfs if fcfs > 0 else 0
        rr10_r = summaries["RR_q=10"]["avg_waiting_time"] / fcfs if fcfs > 0 else 0

        print(f"{group:<8} {fcfs:>10.0f} {summaries['SJF']['avg_waiting_time']:>10.0f} "
              f"{sjf_r:>9.2f}x  {rr2_r:>9.2f}x  {rr5_r:>9.2f}x  {rr10_r:>9.2f}x")

    print()
    print("All results in results/short/, results/medium/, results/long/, results/mixed/")


if __name__ == "__main__":
    main()
