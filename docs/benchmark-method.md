# Benchmark method

This page says what every number in [benchmark-results.md](benchmark-results.md) measures.
The code it describes is `nairr_forecast/pipeline.py`.

## What is timed

| Number | Where it comes from | What it covers |
| --- | --- | --- |
| `epoch_sec` | `train()`, `time.perf_counter()` per epoch | One full training pass over the train set **plus** one validation pass, ending with `torch.cuda.synchronize()` on GPU. |
| Time per epoch | mean of `epoch_sec` over all epochs | **Epoch 1 is included.** Its warm-up cost (CUDA context, cuDNN autotuning, worker start-up) is usually small here: compare `first_epoch_sec` and `median_epoch_sec` in `benchmark_comparison.csv`. |
| Throughput | mean over epochs of train rows / `epoch_sec` | Training rows per second. The validation pass is in the denominator but not the numerator. |
| Training time | `total_training_sec` | All epochs, start of epoch 1 to end of the last. |
| Wall clock | `/usr/bin/time -v` around `nbconvert` | Whole notebook: kernel start, data loading, feature engineering, training, evaluation, saving. Used for cost. |
| GPU utilization | `nvidia-smi -l 1` during the run | Mean of the 1-second samples above 5%, so idle start-up and shutdown samples do not count. |
| Peak GPU memory | same log | Maximum `memory.used`. |

Not timed: data loading and feature engineering (they are in the wall clock only).
The validation pass runs with autograd enabled, as it did in every archived run; this
is kept so new epoch times stay comparable with `runs/`.

## Speedup

`speedup = throughput / baseline throughput`. The baseline is the JetStream2 CPU run
named in the table's "Baseline run" column (`runs/jetstream2/2026-03-04`). JetStream2's
role is **baseline**: it is the denominator of every speedup. Throughput rather than
epoch time is compared because the archived runs trained on different row counts.

"Normalized" columns (`norm_epoch_sec`, `norm_50ep_min`) project each platform's
throughput onto the same job: 50 epochs of 2.3 M rows.

## Data-loader workers vs allocated CPUs

`NUM_WORKERS` is the number of PyTorch DataLoader worker processes. Each worker is a
process that needs a CPU; the main process also needs one to drive the GPU. Rules used:

* Slurm platforms: `NUM_WORKERS` defaults to `--cpus-per-task` (Bridges-2: 5, its
  GPU-shared cap; Delta and Anvil: 8).
* VMs: `DEFAULT_NUM_WORKERS` in `platforms/<platform>/platform.env` (8).
* Every run records `num_workers`, `environment.cpus_allocated` and
  `environment.torch_num_threads` in `run_metadata.json`, so a mismatch is visible.

On a CPU-only run the workers compete with PyTorch's compute threads, and on AWS
g4dn.xlarge (4 vCPU) 8 workers oversubscribe the CPUs. Both are what the archived runs
did; change them only together with a new baseline.

## Repeats and spread

Run each platform **at least 3 times** with the same settings. List each run folder in
`docs/benchmark_runs.csv` under the same platform; `scripts/build_comparison.py` then
reports n, mean and standard deviation across runs. Until then n = 1 and the only
spread available is epoch to epoch within one run (the "Epoch-to-epoch sd" column).

## Cost

`charge per run = wall-clock hours x rate`, with the rate, unit and a dated source in
`platforms/<platform>/platform.env` (`CHARGE_RATE`, `CHARGE_UNIT`, `PRICE_SOURCE`):

| Platform | Unit | Rate | Source and date |
| --- | --- | --- | --- |
| JetStream2 | SU | 16 per hour (16 vCPU x 1 SU per vCPU-hour) | JetStream2 instance-flavor docs; recorded 2026-12-01, not re-verified |
| AWS | USD | 0.526 per hour | On-demand Linux, us-east-2, g4dn.xlarge; checked 2026-12-01 |
| Bridges-2, Delta, Anvil | GPU-hours | 1 per GPU-hour | Allocation unit; recorded 2026-12-01 |

Re-check prices before publishing new numbers and update the date in `platform.env`.

## Reproducibility and tolerance

* Seeds: `SEED` (default 42) seeds Python `random`, NumPy, PyTorch (CPU and all GPUs)
  and the DataLoader shuffle generator.
* Default (benchmark) mode keeps the settings of the archived runs: AMP on GPU, TF32 on,
  `cudnn.benchmark = True`. These pick the fastest kernels, which are not bit-for-bit
  repeatable on GPU.
* `DETERMINISTIC=1` turns TF32 and `cudnn.benchmark` off, sets
  `cudnn.deterministic = True` and `torch.use_deterministic_algorithms(True)`. Use it to
  check correctness, not for timing.
* Expected tolerance, two runs on one platform with the same settings:
  * CPU: identical losses and metrics (checked by `tests/test_pipeline.py`).
  * GPU, benchmark mode: test MAE within 2% relative and mean epoch time within 5%.
    **This is a proposed tolerance, not yet measured**: confirm it with the first
    repeated runs and update this line.
* Across platforms, metrics are not expected to match exactly (different GPUs, AMP).

## Known deviations in the 2026-03-04 runs

The archived runs predate this method. Keep these in mind when reading them:

1. **Different cities per platform.** The notebook forced `N_CITIES = 25` (ignoring the
   environment variable) and took files in unsorted `glob` order, so each file system
   gave a different 25 cities and 2.0–2.5 M training rows. New runs sort the files and
   honour `N_CITIES` (default 25), and record the city list in `run_metadata.json`.
2. **JetStream2 ran a smaller job**: 25 epochs at batch 4096, against 50 epochs at batch
   8192 on GPU. Throughput is comparable; total time is not.
3. **Bridges-2 used 5 workers**, the others 8.
4. **Library versions** were the same on JetStream2, AWS and Bridges-2 (Python
   3.10.19, PyTorch 2.5.1 CUDA 12.1 / cuDNN 9.1, NumPy 2.2.6, pandas 2.3.3,
   scikit-learn 1.7.2) according to their exports. Delta's export has the same versions
   but a CPU-only PyTorch build, although the run used the A100, so it was probably
   exported from a different environment. Anvil's export is the base Anaconda
   environment (Python 3.11). The old exports stay in `platforms/<platform>/env_exports/`
   as a historical record. New runs all use `environment.yml` and log the versions
   actually loaded in `run_metadata.json` → `environment`.
5. **n = 1** everywhere.
