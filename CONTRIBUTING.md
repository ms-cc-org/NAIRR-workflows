# Contributing

Thanks for helping. Contributions are licensed as described in the
[License section of the README](README.md#license): code under MIT, docs and run
evidence under CC BY 4.0.

## Set up

```bash
git clone https://github.com/ms-cc-org/NAIRR-workflows.git
cd NAIRR-workflows
conda env create -f environment-cpu.yml      # or environment.yml on a GPU machine
conda activate nairr-forecast-cpu
bash scripts/get_data.sh 2                   # 2 cities are enough for development
```

## Before you open a pull request

CI runs these on every push; run them locally first:

```bash
python -m pytest -q                                   # unit tests, CPU, a few seconds
python scripts/strip_notebook.py                      # strip outputs from forecasting.ipynb
python scripts/build_comparison.py --check            # results table matches runs/
N_CITIES=2 EPOCHS=1 bash scripts/run_forecast.sh jetstream2   # smoke run
git status                                            # must still be clean apart from your edits
```

## Where changes go

| Change | Where |
| --- | --- |
| Pipeline logic | `nairr_forecast/pipeline.py`, with a test in `tests/` |
| What the notebook shows | `forecasting.ipynb` (keep it a thin driver; commit it without outputs) |
| A library version | `environment.yml` **and** `environment-cpu.yml` (only the torch line may differ) and the pip line in `.github/workflows/ci.yml` |
| A new platform | `platforms/<name>/platform.env` and a row in `docs/platforms.md` ([how](docs/platforms.md#adding-a-platform)) |
| Something that changes timing | Also update `docs/benchmark-method.md`; old and new runs are no longer comparable |

Add a line to `CHANGELOG.md` under "Unreleased".

## Archiving a run

Runs write to `work/<platform>/<date>-<jobid>/`, which Git ignores. To publish one as
evidence:

1. Copy it: `cp -r work/<platform>/<date>-<jobid> runs/<platform>/`.
2. Leave out the weights: `runs/**/outputs/models/*.pt` and `*.pkl` are ignored. Attach
   them to a GitHub release instead (`gh release upload <tag> <files>`), named
   `<platform>-<date>-<jobid>-mlp_state.pt`.
3. Add a `results/summary.md` describing what ran, if it differs from the defaults.
4. To include it in the comparison, add a row to `docs/benchmark_runs.csv` (several rows
   for one platform are treated as repeats), then run `python scripts/build_comparison.py`.

## Releases

1. Move "Unreleased" in `CHANGELOG.md` to the new version and date.
2. Update `version` in `CITATION.cff`.
3. Tag `vX.Y.Z` on `main` and publish a GitHub release; Zenodo archives it and mints a DOI.
4. Put the DOI in `CITATION.cff` and the README badge.
