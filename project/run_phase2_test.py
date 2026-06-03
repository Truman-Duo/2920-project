#!/usr/bin/env python3
"""Phase 2 test harness: validates the event-driven simulator with FcfsScheduler."""

import tempfile
from pathlib import Path

import pandas as pd

from scheduler import FcfsScheduler
from simulator import Simulator


def make_temp_csv(rows: list[tuple[int, float, float, str]]) -> Path:
    """Write a temporary workload CSV from rows of (job_id, arrival_time, cpu_burst, source_log)."""
    df = pd.DataFrame(rows, columns=["job_id", "arrival_time", "cpu_burst", "source_log"])
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    df.to_csv(tmp, index=False)
    tmp.close()
    return Path(tmp.name)


def approx(a: float, b: float, tol: float = 1e-9) -> bool:
    return abs(a - b) < tol


# ---------------------------------------------------------------------------
# Test 1: 4 jobs on 4 cores — all start at t=0, finish at t=10, wait=0
# ---------------------------------------------------------------------------
def test_1():
    print("=" * 60)
    print("Test 1: 4 jobs, 4 cores (zero waiting time)")
    print("=" * 60)

    rows = [(i, 0.0, 10.0, "test") for i in range(4)]
    csv_path = make_temp_csv(rows)

    sim = Simulator(FcfsScheduler(), num_cores=4)
    sim.load_workload(csv_path)
    results = sim.run()

    csv_path.unlink()

    assert results["completed_jobs"] == 4, f"Expected 4, got {results['completed_jobs']}"
    assert approx(results["avg_waiting_time"], 0.0), \
        f"Expected avg_wait 0, got {results['avg_waiting_time']}"
    assert approx(results["max_waiting_time"], 0.0)
    assert approx(results["total_simulation_time"], 10.0), \
        f"Expected total_time 10, got {results['total_simulation_time']}"
    assert approx(results["cpu_utilization"], 1.0), \
        f"Expected utilization 1.0, got {results['cpu_utilization']}"

    for job in results["jobs"]:
        assert job.start_time == 0.0, f"Job {job.job_id} start={job.start_time}"
        assert job.completion_time == 10.0, f"Job {job.job_id} end={job.completion_time}"

    print("  PASS\n")


# ---------------------------------------------------------------------------
# Test 2: 6 sequential arrivals, 4 cores — expected avg_wait = 2.0
# ---------------------------------------------------------------------------
def test_2():
    print("=" * 60)
    print("Test 2: 6 sequential arrivals, 4 cores (hand-calculated)")
    print("=" * 60)

    rows = [(i, float(i), 10.0, "test") for i in range(6)]
    csv_path = make_temp_csv(rows)

    sim = Simulator(FcfsScheduler(), num_cores=4)
    sim.load_workload(csv_path)
    results = sim.run()

    csv_path.unlink()

    assert results["completed_jobs"] == 6, f"Expected 6, got {results['completed_jobs']}"
    assert approx(results["avg_waiting_time"], 2.0), \
        f"Expected avg_wait 2.0, got {results['avg_waiting_time']}"
    assert approx(results["max_waiting_time"], 6.0), \
        f"Expected max_wait 6.0, got {results['max_waiting_time']}"

    # Per-job verification
    expected_waits = {0: 0, 1: 0, 2: 0, 3: 0, 4: 6, 5: 6}
    for job in results["jobs"]:
        wait = job.start_time - job.arrival_time
        exp = expected_waits[job.job_id]
        assert approx(wait, float(exp)), \
            f"Job {job.job_id}: expected wait {exp}, got {wait}"

    print("  PASS\n")


# ---------------------------------------------------------------------------
# Test 3: Smoke test on full workload
# ---------------------------------------------------------------------------
def test_3():
    print("=" * 60)
    print("Test 3: Full workload smoke test (96k jobs)")
    print("=" * 60)

    csv_path = Path("data/processed/workload.csv")
    if not csv_path.exists():
        print("  SKIP — workload.csv not found (run preprocess.py first)\n")
        return

    sim = Simulator(FcfsScheduler(), num_cores=4)
    sim.load_workload(csv_path)
    results = sim.run()

    assert results["completed_jobs"] == 96191, \
        f"Expected 96191, got {results['completed_jobs']}"
    assert results["avg_waiting_time"] > 0, "avg_wait should be positive"
    assert results["cpu_utilization"] > 0, "utilization should be positive"
    assert results["cpu_utilization"] <= 1.0, "utilization should not exceed 1.0"

    print(f"\n  Results:")
    print(f"    Completed jobs:      {results['completed_jobs']}")
    print(f"    Avg waiting time:    {results['avg_waiting_time']:.2f}s")
    print(f"    Max waiting time:    {results['max_waiting_time']:.2f}s")
    print(f"    Std waiting time:    {results['std_waiting_time']:.2f}s")
    print(f"    Total sim time:      {results['total_simulation_time']:.0f}s")
    print(f"    CPU utilization:     {results['cpu_utilization']:.4f}")
    print("  PASS\n")


if __name__ == "__main__":
    test_1()
    test_2()
    test_3()
    print("All tests passed.")
