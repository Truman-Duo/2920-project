#!/usr/bin/env python3
"""Parse SWF workload logs and extract single-processor jobs for scheduling simulation."""

import argparse
import gzip
import re
from pathlib import Path

import pandas as pd


def parse_swf_line(line: str) -> list[str] | None:
    """Parse a single SWF data line into 18 fields. Returns None for malformed lines."""
    line = line.strip()
    if not line or line.startswith(";"):
        return None
    parts = line.split()
    if len(parts) != 18:
        return None
    return parts


def process_log(filepath: Path) -> pd.DataFrame:
    """Read a .swf.gz log and return a DataFrame of filtered single-processor jobs."""
    rows = []
    total = 0

    opener = gzip.open if filepath.suffix == ".gz" else open
    with opener(filepath, "rt", errors="replace") as fh:
        for line in fh:
            fields = parse_swf_line(line)
            if fields is None:
                continue
            total += 1

            try:
                status = int(fields[10])
                alloc_procs = int(fields[4])
                req_procs = int(fields[7])
                run_time = float(fields[3])
                submit_time = float(fields[1])
            except (ValueError, IndexError):
                continue

            if status != 1:
                continue
            if alloc_procs != 1:
                continue
            if req_procs not in (1, -1):
                continue
            if run_time <= 0 or run_time == -1:
                continue
            if submit_time < 0 or submit_time == -1:
                continue

            rows.append({"arrival_time": submit_time, "cpu_burst": run_time})

    df = pd.DataFrame(rows)
    return df, total


def main():
    parser = argparse.ArgumentParser(description="Preprocess SWF workload logs")
    parser.add_argument(
        "--raw-dir", type=Path, default=Path("data/raw"),
        help="Directory containing .swf.gz log files"
    )
    parser.add_argument(
        "--output", type=Path, default=Path("data/processed/workload.csv"),
        help="Output CSV path"
    )
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)

    log_files = sorted(args.raw_dir.glob("*.swf.gz"))
    if not log_files:
        log_files = sorted(args.raw_dir.glob("*.swf"))
    if not log_files:
        print("No .swf or .swf.gz files found in", args.raw_dir.resolve())
        return

    print(f"Found {len(log_files)} log file(s)\n")

    all_dfs = []
    grand_total = 0

    for fp in log_files:
        log_name = fp.stem.replace(".swf", "")  # strip .swf from stem for .swf.gz
        # cleaner: use the filename without extensions
        name = fp.name
        if name.endswith(".swf.gz"):
            name = name[:-7]
        elif name.endswith(".swf"):
            name = name[:-4]

        print(f"Processing: {fp.name}")
        df, total = process_log(fp)
        grand_total += total
        print(f"  Total jobs in log:  {total}")
        print(f"  After filtering:    {len(df)}")
        if len(df) > 0:
            print(f"  arrival_time range: [{df['arrival_time'].min():.0f}, {df['arrival_time'].max():.0f}]")
            print(f"  cpu_burst range:    [{df['cpu_burst'].min():.2f}, {df['cpu_burst'].max():.2f}]")

        if len(df) == 0:
            print(f"  -> Skipping (no valid jobs)")
            continue

        df["source_log"] = name
        all_dfs.append(df)
        print()

    if not all_dfs:
        print("ERROR: No valid jobs after filtering. Check filter criteria.")
        return

    combined = pd.concat(all_dfs, ignore_index=True)

    # Normalize arrival_time so it starts at 0
    t0 = combined["arrival_time"].min()
    combined["arrival_time"] = combined["arrival_time"] - t0

    # Assign sequential job IDs
    combined.insert(0, "job_id", range(len(combined)))

    # Reorder columns
    combined = combined[["job_id", "arrival_time", "cpu_burst", "source_log"]]

    combined.to_csv(args.output, index=False)
    print(f"Saved {len(combined)} jobs to {args.output.resolve()}\n")

    # --- Summary statistics ---
    print("=" * 60)
    print("SUMMARY STATISTICS")
    print("=" * 60)
    print(f"Total jobs (before filtering): {grand_total}")
    print(f"Total jobs (after filtering):  {len(combined)}")
    print()

    for col in ["arrival_time", "cpu_burst"]:
        s = combined[col]
        print(f"{col}:")
        print(f"  min  = {s.min():.4f}")
        print(f"  max  = {s.max():.4f}")
        print(f"  mean = {s.mean():.4f}")
        print(f"  std  = {s.std():.4f}")
        print()

    print("Jobs per source log:")
    for name, cnt in combined["source_log"].value_counts().items():
        print(f"  {name}: {cnt}")


if __name__ == "__main__":
    main()
