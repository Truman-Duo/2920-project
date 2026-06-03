#!/usr/bin/env python3
"""Phase 3 test harness: SJF and RR scheduler correctness."""

import tempfile
from pathlib import Path

import pandas as pd

from scheduler import FcfsScheduler, RrScheduler, SjfScheduler
from simulator import Simulator


def make_temp_csv(rows: list[tuple[int, float, float, str]]) -> Path:
    df = pd.DataFrame(rows, columns=["job_id", "arrival_time", "cpu_burst", "source_log"])
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    df.to_csv(tmp, index=False)
    tmp.close()
    return Path(tmp.name)


def approx(a: float, b: float, tol: float = 1e-9) -> bool:
    return abs(a - b) < tol


# ---------------------------------------------------------------------------
# Test 1: SJF — 1 core, blocker job ensures ready queue fills before dispatch
# ---------------------------------------------------------------------------
def test_1():
    print("=" * 60)
    print("Test 1: SJF correctness (1 core, blocker job)")
    print("=" * 60)

    # Job 0 is a "blocker" (burst=100) at t=0, taking the single core.
    # Jobs 1-6 all arrive at t=1 while the core is busy.
    # When job 0 finishes at t=100, all 6 jobs are waiting → SJF picks
    # them in perfect burst-length order: 5, 10, 15, 20, 25, 30.
    rows = [
        (0, 0.0, 100.0, "test"),   # blocker
        (1, 1.0, 5.0, "test"),
        (2, 1.0, 30.0, "test"),
        (3, 1.0, 20.0, "test"),
        (4, 1.0, 10.0, "test"),
        (5, 1.0, 25.0, "test"),
        (6, 1.0, 15.0, "test"),
    ]
    csv_path = make_temp_csv(rows)

    sim = Simulator(SjfScheduler(), num_cores=1)
    sim.load_workload(csv_path)
    results = sim.run()
    csv_path.unlink()

    assert results["completed_jobs"] == 7

    # Verify SJF dispatch order: shortest bursts complete first among blocked jobs
    jobs = {j.job_id: j for j in results["jobs"]}

    # Blocker finishes first
    assert jobs[0].completion_time == 100.0

    # Jobs 1-6 complete in burst order: 5, 10, 15, 20, 25, 30
    expected_order = [1, 4, 6, 3, 5, 2]  # job_ids sorted by cpu_burst
    for i in range(len(expected_order) - 1):
        a, b = expected_order[i], expected_order[i + 1]
        assert jobs[a].completion_time < jobs[b].completion_time, \
            f"SJF order violated: job {a} (burst {jobs[a].cpu_burst}) should finish before job {b} (burst {jobs[b].cpu_burst})"

    # Check exact completion times
    # After blocker ends at t=100:
    #   5  (job 1): 100+5=105
    #   10 (job 4): 105+10=115
    #   15 (job 6): 115+15=130
    #   20 (job 3): 130+20=150
    #   25 (job 5): 150+25=175
    #   30 (job 2): 175+30=205
    expected_completions = {1: 105.0, 4: 115.0, 6: 130.0, 3: 150.0, 5: 175.0, 2: 205.0}
    for jid, exp in expected_completions.items():
        assert approx(jobs[jid].completion_time, exp), \
            f"Job {jid}: expected completion {exp}, got {jobs[jid].completion_time}"

    # avg_wait = (99 + 104 + 114 + 129 + 149 + 174) / 6  (job 0 excluded, it's the blocker)
    expected_avg = (99 + 104 + 114 + 129 + 149 + 174) / 6  # = 769/6 ≈ 128.167
    # Only compute over non-blocker jobs for comparison
    non_blocker = [j for j in results["jobs"] if j.job_id != 0]
    actual_avg = sum(j.completion_time - j.arrival_time - j.cpu_burst for j in non_blocker) / len(non_blocker)
    assert approx(actual_avg, expected_avg), \
        f"Expected avg_wait {expected_avg}, got {actual_avg}"

    print(f"  SJF dispatch order: {[j.job_id for j in sorted(non_blocker, key=lambda j: j.completion_time)]}")
    print(f"  Expected order:      {expected_order}")
    print(f"  Avg waiting time:    {actual_avg:.4f}")
    print("  PASS\n")


# ---------------------------------------------------------------------------
# Test 2: RR with large quantum (999) = FCFS
# ---------------------------------------------------------------------------
def test_2():
    print("=" * 60)
    print("Test 2: RR (q=999) matches FCFS on 6 sequential arrivals")
    print("=" * 60)

    rows = [(i, float(i), 10.0, "test") for i in range(6)]
    csv_path = make_temp_csv(rows)

    # Run FCFS
    sim_fcfs = Simulator(FcfsScheduler(), num_cores=4)
    sim_fcfs.load_workload(csv_path)
    r_fcfs = sim_fcfs.run()

    # Run RR with huge quantum
    sim_rr = Simulator(RrScheduler(), num_cores=4, time_slice=999.0)
    sim_rr.load_workload(csv_path)
    r_rr = sim_rr.run()

    csv_path.unlink()

    assert approx(r_fcfs["avg_waiting_time"], r_rr["avg_waiting_time"]), \
        f"FCFS avg_wait={r_fcfs['avg_waiting_time']}, RR avg_wait={r_rr['avg_waiting_time']}"
    assert approx(r_fcfs["avg_waiting_time"], 2.0), \
        f"Expected 2.0, got {r_fcfs['avg_waiting_time']}"
    assert approx(r_fcfs["max_waiting_time"], r_rr["max_waiting_time"])

    print(f"  FCFS avg_wait:  {r_fcfs['avg_waiting_time']}")
    print(f"  RR(999) avg_wait: {r_rr['avg_waiting_time']}")
    print("  PASS\n")


# ---------------------------------------------------------------------------
# Test 3: RR small quantum — hand-verified completion times
# ---------------------------------------------------------------------------
def test_3():
    print("=" * 60)
    print("Test 3: RR (q=4), 3 jobs, 1 core — completion times")
    print("=" * 60)

    rows = [
        (0, 0.0, 8.0, "test"),
        (1, 0.0, 4.0, "test"),
        (2, 0.0, 4.0, "test"),
    ]
    csv_path = make_temp_csv(rows)

    sim = Simulator(RrScheduler(), num_cores=1, time_slice=4.0)
    sim.load_workload(csv_path)
    results = sim.run()
    csv_path.unlink()

    jobs = {j.job_id: j for j in results["jobs"]}

    # Hand-traced completion times:
    # t=0:  job 0 dispatched (8>4, SLICE at 4). Jobs 1,2 queued.
    # t=4:  job 0 preempted (4 left). queue=[1,2,0]. Job 1 dispatched (4≤4, COMPLETE 8).
    # t=8:  job 1 done. queue=[2,0]. Job 2 dispatched (4≤4, COMPLETE 12).
    # t=12: job 2 done. queue=[0]. Job 0 dispatched (4≤4, COMPLETE 16).
    # t=16: job 0 done.
    expected_completions = {0: 16.0, 1: 8.0, 2: 12.0}
    for jid, exp in expected_completions.items():
        assert approx(jobs[jid].completion_time, exp), \
            f"Job {jid}: expected completion {exp}, got {jobs[jid].completion_time}"

    # Waiting times (completion - arrival - burst):
    # Job 0: 16-0-8=8  (spent t=4→16 = 12 sec waiting after preemption)
    # Job 1: 8-0-4=4
    # Job 2: 12-0-4=8
    waits = {jid: jobs[jid].completion_time - jobs[jid].arrival_time - jobs[jid].cpu_burst
             for jid in [0, 1, 2]}
    expected_waits = {0: 8.0, 1: 4.0, 2: 8.0}
    for jid, exp in expected_waits.items():
        assert approx(waits[jid], exp), \
            f"Job {jid}: expected wait {exp}, got {waits[jid]}"

    print(f"  Completion times:  {[jobs[i].completion_time for i in range(3)]}")
    print(f"  Waiting times:     {[waits[i] for i in range(3)]}")
    print(f"  Avg waiting time:  {results['avg_waiting_time']:.4f}")
    print("  PASS\n")


# ---------------------------------------------------------------------------
# Test 4: Full workload comparison — all algorithms
# ---------------------------------------------------------------------------
def test_4():
    print("=" * 60)
    print("Test 4: Full workload comparison (96k jobs)")
    print("=" * 60)

    csv_path = Path("data/processed/workload.csv")
    if not csv_path.exists():
        print("  SKIP — workload.csv not found\n")
        return

    configs = [
        ("FCFS",    FcfsScheduler(), None),
        ("SJF",     SjfScheduler(),  None),
        ("RR q=2",  RrScheduler(),   2.0),
        ("RR q=5",  RrScheduler(),   5.0),
        ("RR q=10", RrScheduler(),   10.0),
    ]

    results_table = []
    for label, scheduler, q in configs:
        print(f"\n  Running {label}...")
        sim = Simulator(scheduler, num_cores=4, time_slice=q)
        sim.load_workload(csv_path)
        r = sim.run()

        assert r["completed_jobs"] == 96191, \
            f"{label}: expected 96191, got {r['completed_jobs']}"

        results_table.append((label, r))
        print(f"    avg_wait = {r['avg_waiting_time']:,.2f}s  "
              f"max_wait = {r['max_waiting_time']:,.0f}s  "
              f"util = {r['cpu_utilization']:.4f}")

    print(f"\n  {'Algorithm':<12} {'Avg Wait (s)':>18} {'Max Wait (s)':>18} {'CPU Util':>10}")
    print(f"  {'-'*12} {'-'*18} {'-'*18} {'-'*10}")
    for label, r in results_table:
        print(f"  {label:<12} {r['avg_waiting_time']:>18,.2f} {r['max_waiting_time']:>18,.0f} {r['cpu_utilization']:>10.4f}")

    print("  PASS\n")


if __name__ == "__main__":
    test_1()
    test_2()
    test_3()
    test_4()
    print("All tests passed.")
