# Platform guides

For a participant-facing walkthrough, start with [WORKSHOP.md](../WORKSHOP.md).

Every platform runs the same notebook, the same environment file and the same
scripts. The only thing that differs per platform is one file:
`platforms/<platform>/platform.env`.

## What changes per platform

| Platform | Kind | Account | Partition | GPU request | GPU model | CPUs | Memory | Env file | Kernel | Modules |
| --- | --- | --- | --- | --- | --- | --: | --- | --- | --- | --- |
| JetStream2 | VM | JetStream2 allocation (Exosphere) | — | — | none (CPU baseline) | 16 | 60G | `environment-cpu.yml` | `python3` | — |
| AWS | VM | AWS account | — | — | Tesla T4 16 GB (g4dn.xlarge) | 4 | 16G | `environment.yml` | `python3` | — |
| Bridges-2 | Slurm | `YOUR_ALLOCATION` | `GPU-shared` | `--gpus=v100-32:1` | V100-SXM2 32 GB | 5 | 22G | `environment.yml` | `python3` | `anaconda3 cuda/12.6.1` |
| Delta | Slurm | `YOUR_ALLOCATION` | `gpuA100x4` | `--gres=gpu:1` | A100-SXM4 40 GB | 8 | 32G | `environment.yml` | `python3` | `cuda/12.8` |
| Anvil | Slurm | `YOUR_ALLOCATION` | `ai` | `--gres=gpu:1` | H100 80 GB HBM3 | 8 | 32G | `environment.yml` | `python3` | `modtree/gpu anaconda cuda` |

Kernel is always `python3`: `nbconvert` is run from the activated environment, so
`python3` is that environment's Python. `run_metadata.json` records the interpreter
path (`environment.python_executable`) to prove it.

## Adding a platform

1. Copy the closest `platforms/<platform>/platform.env` to `platforms/<new>/platform.env`.
2. Fill in one row's worth of values: `PLATFORM_LABEL`, `KIND` (`vm` or `slurm`), the
   Slurm values (`SLURM_ACCOUNT`, `SLURM_PARTITION`, `SLURM_GPUS`, `CPUS`, `MEMORY`,
   `SLURM_TIME`, `MODULES`) or, for a VM, `CPUS`, `MEMORY` and `DEFAULT_NUM_WORKERS`;
   then `HARDWARE`, `CHARGE_UNIT`, `CHARGE_RATE` and a dated `PRICE_SOURCE`.
3. Add a row to the table above.
4. Run it: `bash scripts/run_forecast.sh <new>` (VM) or
   `SLURM_ACCOUNT=<acct> bash scripts/submit.sh <new>` (Slurm). Check the command first
   with `bash scripts/submit.sh <new> --dry-run`.
5. If the run is evidence, archive it (see [CONTRIBUTING.md](../CONTRIBUTING.md)) and add it
   to `docs/benchmark_runs.csv`.

No new script or `.slurm` file is needed. A platform that needs an extra step before the
run can define a `platform_snapshot()` function in its `platform.env`, as AWS does to
record the instance type.

## Per-platform notes

Login, data transfer and known errors for each system:

| Platform | Guide | Known errors |
| --- | --- | --- |
| JetStream2 | [execution.md](../platforms/jetstream2/docs/execution.md) | — |
| AWS | [execution.md](../platforms/aws/docs/execution.md) | [error_handling.md](../platforms/aws/docs/error_handling.md) |
| Bridges-2 | [execution.md](../platforms/bridges2/docs/execution.md) | [error_handling.md](../platforms/bridges2/docs/error_handling.md) |
| Delta | [execution.md](../platforms/delta/docs/execution.md) | — |
| Anvil | [execution.md](../platforms/anvil/docs/execution.md) | [error_handling.md](../platforms/anvil/docs/error_handling.md) |

Cross-platform problems: [troubleshooting.md](troubleshooting.md).

## Benchmark results and evidence

* Results: [benchmark-results.md](benchmark-results.md); method: [benchmark-method.md](benchmark-method.md).
* New runs write to `work/<platform>/<date>-<jobid>/` (ignored by Git).
* Archived evidence: `runs/<platform>/<YYYY-MM-DD>/`.
