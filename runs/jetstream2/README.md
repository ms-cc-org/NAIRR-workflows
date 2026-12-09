# Jetstream2 Runs

This directory contains workflow runs executed on a Jetstream2 CPU instance.
JetStream2 is the **CPU baseline**: every speedup in `docs/benchmark-results.md`
divides by one of these runs.

| Folder | Run ID | What it is |
| --- | --- | --- |
| `2026-03-04/` | `20260303_160641Z` | **The baseline run.** 25 epochs, batch 4096, 8 workers, 16 vCPU. Listed in `docs/benchmark_runs.csv`. |
| `cpu-baseline/` | `20260211_040829Z` | An earlier 10-epoch test run. Despite its folder name it is **not** the baseline used for speedups. |

Each subdirectory corresponds to a specific run. The environment names in the files of
these runs (`js2-gpu-forecast`, `js2-forecast`) are historical; new runs use
`nairr-forecast-cpu` from `environment-cpu.yml`.
