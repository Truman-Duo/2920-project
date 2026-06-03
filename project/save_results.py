#!/usr/bin/env python3
"""Run scheduling experiments (FCFS, SJF, RR×3) and save results to disk."""

import argparse
import json
from pathlib import Path

import pandas as pd

from scheduler import FcfsScheduler, SjfScheduler, RrScheduler
from simulator import Simulator

RESULTS_DIR = Path("results")
CSV_PATH = Path("data/processed/workload_2k_dense.csv")


def run_and_save(
    name: str,
    scheduler,
    csv_path: Path,
    out_dir: Path,
    num_cores: int = 4,
    time_slice: float | None = None,
    group: str = "",
):
    print(f"Running {name}...", end=" ", flush=True)
    sim = Simulator(scheduler, num_cores=num_cores, time_slice=time_slice)
    sim.load_workload(csv_path)
    results = sim.run()

    summary = {
        "algorithm": name,
        "group": group,
        "num_cores": num_cores,
        "time_slice": time_slice,
        "completed_jobs": results["completed_jobs"],
        "avg_waiting_time": results["avg_waiting_time"],
        "max_waiting_time": results["max_waiting_time"],
        "std_waiting_time": results["std_waiting_time"],
        "total_simulation_time": results["total_simulation_time"],
        "cpu_utilization": results["cpu_utilization"],
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    safe_name = name.replace(" ", "_").replace("(", "").replace(")", "")
    with open(out_dir / f"{safe_name}_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    rows = [
        {
            "job_id": j.job_id,
            "arrival_time": j.arrival_time,
            "cpu_burst": j.cpu_burst,
            "start_time": j.start_time,
            "completion_time": j.completion_time,
            "waiting_time": j.completion_time - j.arrival_time - j.cpu_burst,
        }
        for j in results["jobs"]
    ]
    pd.DataFrame(rows).to_csv(out_dir / f"{safe_name}_jobs.csv", index=False)

    print(f"done (avg_wait={results['avg_waiting_time']:.0f}s)")
    return summary


def main():
    parser = argparse.ArgumentParser(description="Run scheduling experiments and save results")
    parser.add_argument("--csv", type=Path, default=CSV_PATH, help="Workload CSV path")
    parser.add_argument("--group", type=str, default="", help="Experiment group (subdirectory under results/)")
    args = parser.parse_args()

    csv_path = args.csv
    if not csv_path.exists():
        print(f"ERROR: {csv_path} not found.")
        return

    out_dir = RESULTS_DIR / args.group if args.group else RESULTS_DIR

    summaries = []

    summaries.append(run_and_save("FCFS", FcfsScheduler(), csv_path, out_dir, group=args.group))
    summaries.append(run_and_save("SJF", SjfScheduler(), csv_path, out_dir, group=args.group))

    for q in [2, 5, 10]:
        summaries.append(
            run_and_save(f"RR_q={q}", RrScheduler(), csv_path, out_dir, time_slice=q, group=args.group)
        )

    print(f"\n{'Algorithm':<12} {'Avg Wait (s)':>16} {'Max Wait (s)':>16} {'CPU Util':>10}")
    print("-" * 56)
    for s in summaries:
        print(f"{s['algorithm']:<12} {s['avg_waiting_time']:>16.0f} {s['max_waiting_time']:>16.0f} {s['cpu_utilization']:>10.4f}")

    print(f"\nResults saved to {out_dir.resolve()}/")
    print(f"Files: *_summary.json (aggregate stats) + *_jobs.csv (per-job waiting times)")


if __name__ == "__main__":
    main()
