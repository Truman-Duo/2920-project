import pandas as pd

df = pd.read_csv('data/processed/workload.csv')
df = df.sort_values('arrival_time').reset_index(drop=True)

print("Searching for contiguous windows with 60-200% utilization...")
print(f"{'Jobs':>6}  {'Duration(d)':>12}  {'Util%':>8}  {'Source Split':>25}")
print("-" * 60)

results = []
for n_jobs in [500, 800, 1000, 1500, 2000, 2500, 3000, 4000, 5000]:
    step = max(1, n_jobs // 50)
    for i in range(0, len(df) - n_jobs, step):
        window = df.iloc[i:i + n_jobs]
        total_work = window['cpu_burst'].sum()
        duration = window['arrival_time'].max() - window['arrival_time'].min()
        if duration > 0:
            util = total_work / (4 * duration)
            if 0.6 <= util <= 2.0:
                hpc2n = (window['source_log'] == 'HPC2N-2002-2.2-cln').sum()
                sdsc = n_jobs - hpc2n
                results.append((n_jobs, duration, util, hpc2n, sdsc, i))
                break

results.sort(key=lambda x: x[0])
for n_jobs, duration, util, hpc2n, sdsc, start_idx in results:
    print(f"{n_jobs:>6}  {duration/86400:>12.1f}  {util:>7.1%}  HPC2N:{hpc2n:>5}  SDSC:{sdsc:>5}")

# Now find best window near ~90% utilization with 2000-3000 jobs
print()
print("Best candidates around 90% utilization:")
print(f"{'Jobs':>6}  {'Duration(d)':>12}  {'Util%':>8}  {'Arrival Window':>25}")
print("-" * 60)

for n_jobs in [1500, 2000, 2500, 3000]:
    best = None
    best_diff = float('inf')
    step = max(1, n_jobs // 100)
    for i in range(0, len(df) - n_jobs, step):
        window = df.iloc[i:i + n_jobs]
        total_work = window['cpu_burst'].sum()
        duration = window['arrival_time'].max() - window['arrival_time'].min()
        if duration > 0:
            util = total_work / (4 * duration)
            diff = abs(util - 0.90)
            if diff < best_diff:
                best_diff = diff
                best = (n_jobs, duration, util, i, window['arrival_time'].min(), window['arrival_time'].max())
    if best:
        n_jobs, duration, util, i, t0, t1 = best
        hpc2n = (df.iloc[i:i+n_jobs]['source_log'] == 'HPC2N-2002-2.2-cln').sum()
        sdsc = n_jobs - hpc2n
        print(f"{n_jobs:>6}  {duration/86400:>12.1f}  {util:>7.1%}  t=[{t0:.0f}, {t1:.0f}]  HPC2N:{hpc2n} SDSC:{sdsc}")
