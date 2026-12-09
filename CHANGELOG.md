# Changelog

All notable changes to this project. Dates are UTC.

## Unreleased (planned as v1.0.0)

### Added
- `scripts/get_data.sh` fetches the dataset (Lai & Dzombak 2019, figshare v6) from the original source and verifies it against the SHA-256 manifest `scripts/7890488-v6.sha256`.
- `environment.yml` (GPU) and `environment-cpu.yml`: one exactly pinned environment for every platform; only the PyTorch wheel (CUDA 12.1 or CPU) differs.
- `nairr_forecast/` package with the pipeline; `forecasting.ipynb` is now a thin driver.
- Unit tests on synthetic data (`tests/`), run in seconds on CPU.
- An environment report (device, driver, CUDA, cuDNN and library versions), printed in the notebook and saved in `run_metadata.json` (issue #1).
- `platforms/<platform>/platform.env`: everything that differs per platform, in one file.
- `scripts/run_forecast.sh`, one Slurm template `scripts/forecast.slurm`, and `scripts/submit.sh`, which replace the per-site run scripts and `.slurm` files.
- `scripts/build_comparison.py` builds `docs/benchmark_comparison.csv` and the results table from the run folders.
- GitHub Actions CI: preflight, tests, notebook-output check, CPU smoke run.
- `docs/benchmark-method.md`, `docs/troubleshooting.md`, `docs/extending.md`,  `CITATION.cff`, `CONTRIBUTING.md`, this changelog, `LICENSE-docs` (CC BY 4.0).

### Changed
- City files are read in sorted order and `N_CITIES` is honoured (default 25). Before, the notebook forced 25 cities in file-system order, so each platform trained on different cities.
- Runs write to `work/<platform>/<date>-<jobid>/` (ignored by Git) instead of overwriting tracked files under `outputs/` and `results/`.
- Python `random` and the DataLoader shuffle are now seeded too; `DETERMINISTIC=1` turns on deterministic kernels.
- Environment names: `nairr-forecast` (GPU) and `nairr-forecast-cpu`; JetStream2 no longer uses an environment named "gpu". The notebook always runs on the `python3` kernel of the active environment.
- AWS cost corrected to the g4dn.xlarge price the runs actually used ($0.526/h, about $0.10 per run, not $0.14).
- `.gitignore`: `*.py[cod]` instead of `*.py`, `*.pem`, `*.key`, `.env`, `work/`, run weights.

### Removed
- `platforms/*/slurm/*.slurm`, `platforms/jetstream2/scripts/run_jetstream2.sh`, `platforms/aws/scripts/run_aws.sh` (replaced by the shared scripts above).
- The top-level `outputs/` and `results/` placeholders.
- The final single-city demo forecast cell of the notebook.

## 2026-03-04 benchmark runs
Cross-platform runs on JetStream2 (CPU), AWS T4, Bridges-2 V100, Delta A100 and Anvil H100, archived under `runs/<platform>/2026-03-04/` and summarized in `docs/benchmark-results.md`.
