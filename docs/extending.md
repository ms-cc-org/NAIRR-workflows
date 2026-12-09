# Extending this workflow

The benchmark is one pipeline (`nairr_forecast/pipeline.py`) plus thin per-platform
config. This page shows how to point it at other data, another model, or another system.
A changed dataset or model gives numbers that are **not comparable** with `runs/`; keep
them in a separate `docs/benchmark_runs.csv` (or a fork) and say so in the results.

## Add a platform

See [platforms.md](platforms.md#adding-a-platform): one `platform.env` file, one table row.

## Swap the dataset

The pipeline expects one CSV per series with `Date, tmax, tmin, prcp` columns (any case)
and a `city_info.csv` with `ID, Lat, Lon`. Three ways in, from least to most work:

1. **Same format, different files.** Put them in a folder and set `DATA_DIR=/path/to/folder`.
2. **Different columns.** Change `BASE_COLS` and `standardize_city_df()` (column mapping),
   and `load_cities()` if there is no per-series metadata (drop the lat/lon merge and the
   two columns from `feature_columns()`).
3. **Different date range.** Set `TRAIN_END` and `VAL_END` (ISO dates) so each split
   has data.

To make it reproducible for others, publish a checksum manifest in the same format as
`scripts/7890488-v6.sha256` and adapt `scripts/get_data.sh` (manifest path and download URL).
Add a test with synthetic data in `tests/` that mimics the new format.

## Swap the model

The model is built in `build_model()`. Any `torch.nn.Module` that maps
`(batch, n_features)` to `(batch, 3)` works without other changes:

```python
def build_model(n_features, cfg, device):
    return nn.Sequential(
        nn.Linear(n_features, cfg.width), nn.ReLU(), nn.Linear(cfg.width, len(TARGET_COLS))
    ).to(device)
```

For a sequence model (LSTM, transformer), the inputs change too: build windows of past
days in a new `Dataset` in place of `TabDataset`, and keep `train()` as it is, since it
only needs a loader that yields `(X, y)` batches. Report `model_params` (already in
`run_metadata.json`) next to any timing.

## Change the training settings

All settings are environment variables read by `Config.from_env()`: `N_CITIES`,
`EPOCHS`, `BATCH_SIZE`, `WIDTH`, `DEPTH`, `DROPOUT`, `LAGS`, `ROLLS`, `NUM_WORKERS`,
`PREFETCH_FACTOR`, `SEED`, `DETERMINISTIC`, `TRAIN_END`, `VAL_END`, `DATA_DIR`, `RUN_DIR`.
For example: `EPOCHS=10 BATCH_SIZE=4096 bash scripts/run_forecast.sh aws`.
Every value is saved in `run_metadata.json`.

## Run with papermill instead

The notebook reads only environment variables, so any notebook runner works. With
papermill installed: `EPOCHS=1 papermill forecasting.ipynb out.ipynb`.
