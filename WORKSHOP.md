# Workshop guide: running the forecasting workflow

This guide is for workshop participants who clone this repository and run the
same ML forecasting workflow on their own allocation.

The repository has three parts:

- `forecasting.ipynb`: the portable notebook that trains and evaluates the model.
- `platforms/<platform>/`: setup notes and `platform.env`, the one file of per-platform settings.
- `runs/<platform>/<date>/`: archived evidence from completed benchmark runs.

## 1. Choose your platform

Start with the platform that matches your allocation:

| Platform | Execution style | Start here |
| --- | --- | --- |
| JetStream2 | VM, interactive shell | `platforms/jetstream2/docs/execution.md` |
| AWS | VM, interactive shell | `platforms/aws/docs/execution.md` |
| Bridges-2 | HPC, Slurm batch job | `platforms/bridges2/docs/execution.md` |
| Delta | HPC, Slurm batch job | `platforms/delta/docs/execution.md` |
| Anvil | HPC, Slurm batch job | `platforms/anvil/docs/execution.md` |

## 2. Clone the repository

On the system where you will run the workflow:

```bash
mkdir -p ~/repos
cd ~/repos
git clone https://github.com/ms-cc-org/NAIRR-workflows.git
cd NAIRR-workflows
bash scripts/preflight.sh <platform>
```

## 3. Fetch the dataset

```bash
bash scripts/get_data.sh
```

This downloads Lai & Dzombak (2019), version 6, from figshare into `7890488/` and checks
every file against `scripts/7890488-v6.sha256`. The folder is ignored by Git.

If the system has no outbound internet, run the same command on your laptop and copy
the folder over, then verify it on the remote system:

```bash
rsync -avP 7890488/ <user>@<host>:~/repos/NAIRR-workflows/7890488/
bash scripts/get_data.sh --verify
```

## 4. Create the Conda environment

Every platform uses the same environment file. Use [Miniforge](https://github.com/conda-forge/miniforge)
if your system has no conda.

```bash
conda env create -f environment.yml        # GPU platforms: AWS, Bridges-2, Delta, Anvil
conda env create -f environment-cpu.yml    # CPU-only: JetStream2
```

| Platform | Environment | Kernel |
| --- | --- | --- |
| JetStream2 | `nairr-forecast-cpu` | `python3` |
| AWS, Bridges-2, Delta, Anvil | `nairr-forecast` | `python3` |

The run scripts activate the environment; you do not need to register a kernel.

## 5. Configure the run

The defaults reproduce the benchmark runs. Any of these can be set before the run command:

```bash
export N_CITIES=25        # cities, taken in sorted order
export EPOCHS=50
export BATCH_SIZE=8192
export NUM_WORKERS=8      # default: CPUs allocated (Slurm) or platform.env (VM)
export WIDTH=1024 DEPTH=8 DROPOUT=0.1
export LAGS="1,3,7,14,30,60" ROLLS="7,30"
export SEED=42
```

For a quick smoke test during the workshop:

```bash
export N_CITIES=2 EPOCHS=1
```

## 6. Run the workflow

VM-style platforms:

```bash
bash scripts/run_forecast.sh jetstream2
bash scripts/run_forecast.sh aws
```

HPC platforms: pass your allocation; partition, GPU type, CPUs, memory and time come from
`platforms/<platform>/platform.env`. Check the request first with `--dry-run`.

```bash
SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh bridges2 --dry-run
SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh bridges2
SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh delta
SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh anvil
squeue -u $USER
```

## 7. Check outputs

A successful run writes, under `work/<platform>/<date>-<jobid>/`:

```text
outputs/reports/forecasting.<platform>.executed.ipynb
outputs/metrics/history.csv
outputs/metrics/epoch_timing.csv
outputs/metrics/run_summary.json
outputs/metrics/test_metrics.json
outputs/models/mlp_state.pt
outputs/models/feature_scaler.pkl
results/benchmarks/run_metadata.json     # settings, cities, device, driver, library versions
results/benchmarks/benchmark_row.csv
results/benchmarks/gpu_metrics.csv       # GPU platforms
results/benchmarks/nbconvert_stderr.txt
results/system/env_snapshot.txt
```

If something failed, look at the logs first:

```bash
tail -n 80 work/<platform>/<run>/results/benchmarks/nbconvert_stderr.txt
tail -n 80 work/slurm/<platform>_<jobid>.err       # Slurm platforms
```

Common errors and fixes: [docs/troubleshooting.md](docs/troubleshooting.md).

## 8. Compare results

Each run's `results/benchmarks/benchmark_row.csv` holds one row. The cross-platform table
in [docs/benchmark-results.md](docs/benchmark-results.md) is generated from the archived
runs by `python scripts/build_comparison.py`; how to add your run is in
[CONTRIBUTING.md](CONTRIBUTING.md#archiving-a-run).

## Workshop readiness checklist

Before the live session:

- Confirm each platform allocation name and queue/partition, and update `platform.env` if they differ.
- Confirm participants can SSH into their assigned system.
- Confirm conda or Miniforge is available.
- Confirm the dataset has been fetched, or that internet access is available to fetch it.
- Run one smoke test with `N_CITIES=2 EPOCHS=1`.
- Run one full benchmark per platform for comparison evidence.
