# 2920 — Scheduling Algorithm Simulation

Comparative analysis of FCFS, non-preemptive SJF, and Round Robin scheduling on multi-core simulated CPU using real HPC workload traces.

## Requirements

- Python 3.11+
- pandas >= 2.0, matplotlib >= 3.7, seaborn >= 0.12, numpy >= 1.24

## Quick Start

```bash
cd project/
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python preprocess.py
.venv\Scripts\python validate.py
.venv\Scripts\python extract_stratified_windows.py
.venv\Scripts\python save_results.py --csv data/processed/workload_short.csv --group short
.venv\Scripts\python summarize_all.py
.venv\Scripts\python plot_results.py
```

## Data

Uses SWF workload traces from the Parallel Workloads Archive. Raw log files must be downloaded separately into `data/raw/`.

## License

Research project — all rights reserved.
