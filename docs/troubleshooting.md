# Troubleshooting

Problems that can happen on any platform. Site-specific errors are in
`platforms/<platform>/docs/error_handling.md`.

Start with the logs of the run:

```bash
tail -n 40 work/<platform>/<run>/results/benchmarks/nbconvert_stderr.txt
tail -n 40 work/slurm/<platform>_<jobid>.err          # Slurm platforms
```

## Data

**`Missing 7890488/city_info.csv`**: fetch the data with `bash scripts/get_data.sh`
(the run script also does this when the folder is missing).

**`CHECKSUM MISMATCH`**: a file was cut short or changed. Run `bash scripts/get_data.sh`
again; it re-downloads only bad files. If it keeps failing, figshare may have changed the
file: compare with https://doi.org/10.1184/R1/7890488.v6 and open an issue.

**`Found N city files, need 25`**: only some cities were fetched (for example with
`get_data.sh 2`). Fetch more, or lower `N_CITIES`.

**No internet on the login or compute node**: run `get_data.sh` where there is internet,
`rsync` the `7890488/` folder over, then `bash scripts/get_data.sh --verify`.

## Environment

**`Conda env nairr-forecast not found`**: `conda env create -f environment.yml`
(`environment-cpu.yml` on CPU-only machines).

**`conda: command not found` inside a Slurm job**: batch shells may not read `~/.bashrc`.
Add your site's conda module to `MODULES` in `platform.env`, or install Miniforge and run
`conda init bash`.

**Environment solve fails or is slow**: use Miniforge (conda-forge only). Do not mix in the
`defaults` or `pytorch` channels; PyTorch comes from pip in these files.

**`MKL_INTERFACE_LAYER: unbound variable`**: a conda activation script and `set -u`
conflict. `run_forecast.sh` activates with `set +u`; if you activate by hand, do the same.

## GPU

**`DEVICE: cpu` on a GPU node**: check the environment report at the top of the executed
notebook. Common causes:
- the CPU environment was used: `torch_cuda_build` is `None`. Use `environment.yml`.
- the driver is too old for CUDA 12.1 (needs driver 525 or newer): see `driver_version`.
- no GPU was requested: check `SLURM_GPUS` in `platform.env` and `CUDA_VISIBLE_DEVICES`.

**`CUDA out of memory`**: lower `BATCH_SIZE`, or `WIDTH`/`DEPTH`. Note the change: it
makes the run incomparable with the archived ones.

**Low GPU utilization (H100, A100)**: the data loader cannot keep up. Expected with this
small model; see the discussion in [benchmark-results.md](benchmark-results.md).

## Slurm

**`Invalid account or account/partition combination`**: set `SLURM_ACCOUNT` to an
allocation that can use the partition; list yours with your site's tool (`accounts`,
`mybalance`, `projects`).

**Job ends at once with no output**: look at `work/slurm/<platform>_<jobid>.err`. The
log folder is created by `submit.sh`; if you call `sbatch` directly, `mkdir -p work/slurm`
first.

**Timing out**: raise the limit for one run, `SLURM_TIME=08:00:00 bash scripts/submit.sh <platform>`.

## Notebook and Git

**`DataLoader worker ... killed` or the machine freezes**: too many workers for the CPUs or
memory. Lower `NUM_WORKERS`; record why in the run's `summary.md`.

**`git status` not clean after a run**: something wrote outside `work/`. Check that
`RUN_DIR` was not set to a tracked folder.

**CI fails on "Notebook outputs are stripped"**: `python scripts/strip_notebook.py`, then commit.
