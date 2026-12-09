"""Unit tests on tiny synthetic data. Run: python -m pytest -q (CPU, seconds)."""

import json
import os

import numpy as np
import pandas as pd
import pytest
import torch

from nairr_forecast import pipeline as fp
from nairr_forecast.env_report import environment_report

CITIES = ["USW00000001", "USW00000002", "USC00000003"]


@pytest.fixture
def data_dir(tmp_path):
    """Write a fake 7890488/ folder: 3 cities, daily rows 2014-2021."""
    rng = np.random.default_rng(0)
    dates = pd.date_range("2014-01-01", "2021-12-31", freq="D")
    doy = dates.day_of_year.to_numpy()
    for i, cid in enumerate(CITIES):
        tmax = 60 + 20 * np.sin(2 * np.pi * doy / 365.25) + rng.normal(0, 3, len(dates))
        pd.DataFrame({
            "Date": dates.strftime("%Y-%m-%d"),
            "tmax": tmax.round(1),
            "tmin": (tmax - 15 + rng.normal(0, 2, len(dates))).round(1),
            "prcp": rng.exponential(0.1, len(dates)).round(2),
        }).to_csv(tmp_path / f"{cid}.csv")
    pd.DataFrame({
        "ID": CITIES, "Name": ["A", "B", "C"],
        "Lat": [40.0, 35.0, 30.0], "Lon": [-80.0, -90.0, -100.0],
    }).to_csv(tmp_path / "city_info.csv", index=False)
    return str(tmp_path)


def tiny_cfg(data_dir, tmp_path, **kw):
    base = dict(n_cities=2, epochs=2, batch_size=256, width=16, depth=2, num_workers=0,
                data_dir=data_dir, platform_label="Test", run_dir=str(tmp_path / "run"))
    base.update(kw)
    return fp.Config(**base)


def prepare(cfg):
    device = fp.setup_device(cfg)
    city_info = pd.read_csv(os.path.join(cfg.data_dir, "city_info.csv"))
    data = fp.load_cities(fp.list_city_files(cfg.data_dir)[: cfg.n_cities], city_info)
    model_df, feats = fp.build_model_frame(data, cfg.lags, cfg.rolls)
    splits = fp.time_split(model_df, cfg.train_end, cfg.val_end)
    return device, model_df, feats, splits


def train_once(cfg):
    device, _, feats, (tr, va, te) = prepare(cfg)
    scaler, trl, val, tel = fp.make_loaders(tr, va, te, feats, cfg, device)
    model = fp.build_model(len(feats), cfg, device)
    rows, total = fp.train(model, trl, val, cfg, device)
    pred, true = fp.predict_all(model, tel, device)
    return model, scaler, rows, total, fp.test_metrics(pred, true), (tr, va, te), feats, device


def test_city_files_sorted_and_exclude_city_info(data_dir):
    files = [os.path.basename(p) for p in fp.list_city_files(data_dir)]
    assert files == sorted(f"{c}.csv" for c in CITIES)


def test_config_from_env(monkeypatch):
    monkeypatch.setenv("N_CITIES", "7")
    monkeypatch.setenv("LAGS", "1,2")
    monkeypatch.setenv("DETERMINISTIC", "1")
    monkeypatch.setenv("PLATFORM_LABEL", "Delta")
    monkeypatch.setenv("SLURM_JOB_ID", "123")
    monkeypatch.delenv("RUN_DIR", raising=False)
    cfg = fp.Config.from_env()
    assert (cfg.n_cities, cfg.lags, cfg.deterministic) == (7, (1, 2), True)
    assert cfg.run_dir.startswith(os.path.join("work", "delta", "")) and cfg.run_dir.endswith("-123")


def test_features_and_targets(data_dir, tmp_path):
    cfg = tiny_cfg(data_dir, tmp_path)
    _, model_df, feats, _ = prepare(cfg)
    assert len(feats) == 37  # the archived runs report n_features = 37
    assert not model_df[feats + fp.TARGET_COLS].isna().any().any()
    one = model_df[model_df.city_id == model_df.city_id.iloc[0]].sort_values("date")
    assert np.allclose(one["tmax_target"].to_numpy()[:-1], one["tmax"].to_numpy()[1:])
    assert np.allclose(one["tmax_lag1"].to_numpy()[1:], one["tmax"].to_numpy()[:-1])


def test_time_split_is_ordered_and_disjoint(data_dir, tmp_path):
    cfg = tiny_cfg(data_dir, tmp_path)
    _, model_df, _, (tr, va, te) = prepare(cfg)
    assert len(tr) + len(va) + len(te) == len(model_df)
    assert tr.date.max() < va.date.min() and va.date.max() < te.date.min()


def test_same_seed_gives_identical_run_on_cpu(data_dir, tmp_path):
    cfg = tiny_cfg(data_dir, tmp_path)
    a = train_once(cfg)
    b = train_once(cfg)
    assert [r["train_loss"] for r in a[2]] == [r["train_loss"] for r in b[2]]
    assert a[4] == b[4]
    c = train_once(tiny_cfg(data_dir, tmp_path, seed=7))
    assert [r["train_loss"] for r in a[2]] != [r["train_loss"] for r in c[2]]


def test_write_outputs_layout(data_dir, tmp_path):
    cfg = tiny_cfg(data_dir, tmp_path, epochs=1)
    model, scaler, rows, total, metrics, splits, feats, device = train_once(cfg)
    meta = fp.run_metadata(cfg, device, model, len(feats), splits, environment_report())
    fp.write_outputs(cfg, rows, fp.summarize(rows, total), metrics, meta, model, scaler)
    for rel in ["outputs/metrics/epoch_timing.csv", "outputs/metrics/run_summary.json",
                "outputs/metrics/test_metrics.json", "outputs/models/mlp_state.pt",
                "outputs/models/feature_scaler.pkl", "results/benchmarks/run_metadata.json",
                "results/benchmarks/benchmark_row.csv"]:
        assert os.path.exists(os.path.join(cfg.run_dir, rel)), rel
    saved = json.load(open(os.path.join(cfg.run_dir, "results/benchmarks/run_metadata.json")))
    env = saved["environment"]
    assert env["torch_version"] == torch.__version__
    assert {"torch_cuda_build", "cudnn_version", "cpus_allocated", "libraries"} <= env.keys()
    assert saved["cities"] == sorted(CITIES)[:2] and saved["n_cities"] == 2
