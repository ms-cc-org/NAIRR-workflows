# NAIRR ML Workflows

[![CI](https://github.com/ms-cc-org/NAIRR-workflows/actions/workflows/ci.yml/badge.svg)](https://github.com/ms-cc-org/NAIRR-workflows/actions/workflows/ci.yml)
<!-- After the v1.0.0 release: add the release and Zenodo DOI badges here, e.g.
[![Release](https://img.shields.io/github/v/release/ms-cc-org/NAIRR-workflows)](https://github.com/ms-cc-org/NAIRR-workflows/releases)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX) -->

This repository demonstrates a **reproducible machine learning workflow** designed to run across multiple compute environments, including CPU-based development systems and GPU-enabled national AI infrastructure.

The primary goal is to establish a **CPU baseline** and then compare performance across GPU platforms such as cloud providers and NAIRR-supported supercomputing systems.

## Quickstart

From a fresh clone, on any platform listed in [docs/platforms.md](docs/platforms.md):

```bash
git clone https://github.com/ms-cc-org/NAIRR-workflows.git
cd NAIRR-workflows
bash scripts/preflight.sh <platform>             # jetstream2 | aws | bridges2 | delta | anvil
conda env create -f environment.yml              # CPU-only machine: environment-cpu.yml
bash scripts/get_data.sh                         # dataset from figshare, checksums verified

bash scripts/run_forecast.sh <platform>                           # VM: JetStream2, AWS
SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh <platform> # Slurm: Bridges-2, Delta, Anvil
```

Prefix `N_CITIES=2 EPOCHS=1` for a one-minute smoke test. Results land in
`work/<platform>/<date>-<jobid>/`, which Git ignores, so a run leaves `git status` clean.

Workshop participants: start with [WORKSHOP.md](WORKSHOP.md).

| Guide | What it covers |
| --- | --- |
| [docs/platforms.md](docs/platforms.md) | What changes per platform; adding a platform |
| [docs/benchmark-results.md](docs/benchmark-results.md) | Results across the five platforms |
| [docs/benchmark-method.md](docs/benchmark-method.md) | What is timed, repeats, cost, seeds and tolerance |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Common errors |
| [docs/extending.md](docs/extending.md) | Swap the dataset or the model |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Tests, archiving a run, releases |
| [CHANGELOG.md](CHANGELOG.md) | What changed in each version |
| [CITATION.cff](CITATION.cff) | How to cite this repository |

---

## Relationship to NAIRR

The National AI Research Resource (NAIRR) is designed to:

- Broaden access to advanced AI compute resources
- Reduce barriers to entry for researchers and students
- Enable reproducible and portable AI workflows
- Support training and experimentation across heterogeneous systems

However, many researchers begin their work on:

- Laptops
- Campus servers
- Cloud notebooks (such as Colab, jupyterhub)

Moving these workflows onto national AI infrastructure introduces new challenges:

- Different hardware architectures
- Batch scheduling environments
- Resource constraints
- Reproducibility requirements
- Performance scaling considerations

This repository supports the NAIRR mission by:

- Providing a **portable, end-to-end ML workflow**
- Establishing a **CPU baseline execution**
- Capturing **reproducible execution evidence**
- Enabling **direct performance comparisons** across NAIRR and cloud GPU systems

---

## Purpose of this repository

This project demonstrates how a single ML workflow can:

1. Run reproducibly on a CPU-only system
2. Be migrated unchanged to GPU-enabled environments
3. Produce measurable performance improvements
4. Support cross-platform benchmarking

The focus is not on model accuracy, but on **execution performance across systems**.

---

## Repository layout

| Path | What it is |
| --- | --- |
| `forecasting.ipynb` | The notebook: a thin driver, one pipeline step per cell |
| `nairr_forecast/` | The pipeline (`pipeline.py`) and the environment report (`env_report.py`) |
| `tests/` | Unit tests on synthetic data (`python -m pytest -q`) |
| `environment.yml`, `environment-cpu.yml` | The one pinned environment; only the PyTorch build differs |
| `platforms/<platform>/platform.env` | Everything that differs per platform |
| `platforms/<platform>/docs/` | Login, data transfer and known errors per system |
| `platforms/<platform>/env_exports/` | Historical exports from the 2026-03-04 runs (not used by the scripts) |
| `scripts/` | `get_data.sh`, `preflight.sh`, `run_forecast.sh`, `submit.sh`, `forecast.slurm`, `build_comparison.py`, `strip_notebook.py` |
| `runs/<platform>/<YYYY-MM-DD>/` | Archived run evidence: executed notebook, metrics, logs, system snapshot |
| `work/` | Output of new runs (ignored by Git) |

Each run folder has `outputs/` (executed notebook, metrics, model) and `results/`
(benchmark logs, `run_metadata.json` with device, driver and library versions, system snapshot).

## Data Source & Citation

This project uses the historical daily temperature and precipitation dataset compiled by Lai & Dzombak (2019):

> Lai, Yuchuan; Dzombak, David (2019). Compiled historical daily temperature and precipitation data for selected 210 U.S. cities. Carnegie Mellon University. Dataset. https://doi.org/10.1184/R1/7890488.v6

The repository does not include the data. `scripts/get_data.sh` downloads version 6 from figshare and checks every file against the SHA-256 manifest `scripts/7890488-v6.sha256` (212 files, about 305 MB). `bash scripts/get_data.sh 2` fetches only the first two cities, for tests.

## Benchmarking approach

The workflow runs identically across:

1. **JetStream2**: the CPU **baseline**. Every speedup divides by the run in `runs/jetstream2/2026-03-04`.
2. **AWS GPU instances** (g4dn.xlarge, NVIDIA T4): the reference GPU.
3. **NAIRR GPU systems**: Bridges-2 (V100), Delta (A100), Anvil (H100).

Each run uses the same dataset, notebook, environment file and training configuration,
which enables direct comparison of time per epoch, total training time, resource
utilization, cost per run and speedup. The exact method, and where the archived
2026-03-04 runs fall short of it, is in [docs/benchmark-method.md](docs/benchmark-method.md).

## Results

Comparative results across all five platforms (time per epoch, total time, cost, speedup):
[docs/benchmark-results.md](docs/benchmark-results.md). The table there is generated by
`python scripts/build_comparison.py` from the run folders.

## Expected outcome

- A clear scaling story from CPU to national AI systems
- Evidence-based guidance for researchers choosing NAIRR resources
- A reusable benchmark framework for onboarding new users

## License

This repository uses two licenses, assigned by path. If a file matches more than one row, the first matching row applies.

| Path | What it is | License |
|---|---|---|
| `runs/**`, `work/**` | Run evidence: executed notebooks, benchmark logs, system snapshots, metrics, trained model weights | [CC BY 4.0](LICENSE-docs) |
| `docs/**`, `platforms/*/docs/**`, and every other `*.md` file | Documentation | [CC BY 4.0](LICENSE-docs) |
| Everything else, e.g. `forecasting.ipynb`, `nairr_forecast/`, `tests/`, `scripts/`, `environment*.yml`, `platforms/*/platform.env`, `platforms/*/env_exports/`, `.github/` | Code and configuration | [MIT](LICENSE) |

The code cells inside executed notebooks under `runs/` are copies of `forecasting.ipynb`, so they are also available under MIT from that file.

**Dataset:** the dataset is not redistributed in this repository and keeps its own terms. Lai & Dzombak (2019), [doi:10.1184/R1/7890488.v6](https://doi.org/10.1184/R1/7890488.v6), is released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Please cite it as shown in [Data Source & Citation](#data-source--citation).

**Contributing:** see [CONTRIBUTING.md](CONTRIBUTING.md). By contributing, you agree that your contribution is licensed according to this table.
