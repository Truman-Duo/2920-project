# Comparative Analysis of Average Waiting Time

Scheduling algorithm comparison (FCFS, non-preemptive SJF, Round Robin q=2/5/10) on a 4-core simulated CPU, driven by real HPC workload traces from the Parallel Workloads Archive.

## Data Sources

| Log | Period | Single-Proc Jobs |
|-----|--------|------------------|
| HPC2N-2002-2.2-cln | Jul 2002 – Jan 2006 | 85,015 |
| SDSC-SP2-1998-4.2-cln | Apr 1998 – Apr 2000 | 11,176 |
| **Combined** | | **96,191** |

NASA-iPSC-1993 was downloaded but excluded (zero single-processor jobs — all 128-core parallel).

Filter criteria: Status=1 (completed), Allocated Procs=1, Requested Procs=1 or -1, Run Time>0, Submit Time≥0. `cpu_burst` is in seconds (original SWF units). `arrival_time` is zero-shifted.

## Experiment Results

20 simulation runs: 4 job-length groups × 5 algorithms (FCFS, SJF, RR q=2/5/10). All runs on contiguous time-window subsets preserving natural arrival density.

### Average Waiting Time (seconds)

```
Group       Util   Jobs          FCFS           SJF        RR_q=2        RR_q=5       RR_q=10
---------------------------------------------------------------------------------------------
short     51.7%    200            82            71           145           140           125
medium    77.3%   1000        168145        139166        310233        310143        309997
long      75.7%    600        219842         80909        172222        172220        172214
mixed     80.4%   2000        322457         72084        129498        129501        129506
```

### Key Findings

| Finding | Detail |
|---------|--------|
| **SJF best on average** | 0.22×–0.88× FCFS across all groups |
| **SJF starves long jobs** | Max wait 1.6–1.8M seconds vs FCFS 0.4–0.8M |
| **RR worse than FCFS in homogeneous workloads** | 1.53×–1.85× (short/medium groups); preemption = pure overhead |
| **RR better than FCFS in heterogeneous workloads** | 0.40×–0.78× (mixed/long groups); short jobs "skip the line" |
| **RR quantum matters only for short jobs** | 16% spread q=2→q=10 (short); <0.1% (medium/long/mixed) |

For full analysis, see `PROJECT_LOG.md`.

## Charts

Three charts in `charts/` (PNG 300dpi + PDF vector):

- **normalized_comparison** — Algorithm efficiency relative to FCFS baseline, grouped by job-length category
- **cdf_waiting_times** — Cumulative distribution of waiting times, faceted 2×2 panels, symlog scale
- **quantum_sensitivity** — RR quantum vs normalized wait time, annotated with q-effect zones

## How to Reproduce

```bash
cd project/

# Setup
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt

# Data pipeline
.venv\Scripts\python preprocess.py
.venv\Scripts\python validate.py

# Window extraction
.venv\Scripts\python extract_stratified_windows.py

# Run experiments (4 groups × 5 algorithms)
.venv\Scripts\python save_results.py --csv data/processed/workload_short.csv --group short
.venv\Scripts\python save_results.py --csv data/processed/workload_medium.csv --group medium
.venv\Scripts\python save_results.py --csv data/processed/workload_long.csv --group long
.venv\Scripts\python save_results.py --csv data/processed/workload_2k_dense.csv --group mixed

# Summary + charts
.venv\Scripts\python summarize_all.py
.venv\Scripts\python plot_results.py

# Tests
.venv\Scripts\python run_phase2_test.py
.venv\Scripts\python run_phase3_test.py
```

SWF logs must be downloaded from the Parallel Workloads Archive into `data/raw/`:
- HPC2N-2002-2.2-cln.swf.gz
- SDSC-SP2-1998-4.2-cln.swf.gz

https://www.cs.huji.ac.il/labs/parallel/workload/logs.html

## Requirements

- Python 3.11+
- pandas ≥2.0, matplotlib ≥3.7, seaborn ≥0.12, numpy ≥1.24
# v0.2
