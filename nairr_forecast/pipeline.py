"""Forecasting pipeline used by forecasting.ipynb.

The notebook is a thin driver: each step here is called from one notebook
cell, so the executed notebook still shows every intermediate result.
Tests in tests/ run the same functions on tiny synthetic data.
"""

import glob
import json
import os
import platform
import random
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import StandardScaler
from torch import nn
from torch.utils.data import DataLoader, Dataset

BASE_COLS = ("tmax", "tmin", "prcp")
TARGET_COLS = [f"{c}_target" for c in BASE_COLS]


def _env(name, default, cast):
    v = os.getenv(name)
    return default if v is None or v == "" else cast(v)


def _int_tuple(s):
    return tuple(int(x) for x in str(s).split(","))


@dataclass
class Config:
    seed: int = 42
    n_cities: int = 25
    epochs: int = 50
    batch_size: int = 8192
    width: int = 1024
    depth: int = 8
    dropout: float = 0.1
    lags: tuple = (1, 3, 7, 14, 30, 60)
    rolls: tuple = (7, 30)
    num_workers: int = 8
    prefetch_factor: int = 4
    lr: float = 3e-4
    weight_decay: float = 1e-2
    train_end: str = "2016-12-31"
    val_end: str = "2019-12-31"
    deterministic: bool = False
    data_dir: str = "7890488"
    platform_label: str = "unknown-platform"
    run_dir: str = ""
    extra: dict = field(default_factory=dict)

    @classmethod
    def from_env(cls):
        d = cls()
        cfg = cls(
            seed=_env("SEED", d.seed, int),
            n_cities=_env("N_CITIES", d.n_cities, int),
            epochs=_env("EPOCHS", d.epochs, int),
            batch_size=_env("BATCH_SIZE", d.batch_size, int),
            width=_env("WIDTH", d.width, int),
            depth=_env("DEPTH", d.depth, int),
            dropout=_env("DROPOUT", d.dropout, float),
            lags=_env("LAGS", d.lags, _int_tuple),
            rolls=_env("ROLLS", d.rolls, _int_tuple),
            num_workers=_env("NUM_WORKERS", d.num_workers, int),
            prefetch_factor=_env("PREFETCH_FACTOR", d.prefetch_factor, int),
            train_end=_env("TRAIN_END", d.train_end, str),
            val_end=_env("VAL_END", d.val_end, str),
            deterministic=_env("DETERMINISTIC", "0", str) not in ("0", "false", "False"),
            data_dir=_env("DATA_DIR", d.data_dir, str),
            platform_label=_env("PLATFORM_LABEL", d.platform_label, str),
            run_dir=_env("RUN_DIR", "", str),
        )
        if not cfg.run_dir:
            stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            job = os.getenv("SLURM_JOB_ID") or datetime.now(timezone.utc).strftime("%H%M%SZ")
            cfg.run_dir = os.path.join("work", cfg.platform_label.lower(), f"{stamp}-{job}")
        return cfg

    def path(self, *parts):
        """Path inside this run's folder, creating the parent directory."""
        p = os.path.join(self.run_dir, *parts)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        return p


# ---------------------------------------------------------------- setup

def setup_device(cfg):
    """Seed every RNG and set the backend flags. Returns the torch device.

    Default (benchmark mode) keeps the settings every archived run used:
    TF32 on and cudnn.benchmark on. DETERMINISTIC=1 turns both off and asks
    PyTorch for deterministic kernels, trading speed for repeatability.
    """
    random.seed(cfg.seed)
    np.random.seed(cfg.seed)
    torch.manual_seed(cfg.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cuda":
        torch.cuda.manual_seed_all(cfg.seed)
        fast = not cfg.deterministic
        torch.backends.cuda.matmul.allow_tf32 = fast
        torch.backends.cudnn.allow_tf32 = fast
        torch.backends.cudnn.benchmark = fast
        torch.backends.cudnn.deterministic = not fast
    if cfg.deterministic:
        os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
        torch.use_deterministic_algorithms(True)
    return device


# ---------------------------------------------------------------- data

def list_city_files(data_dir):
    """City CSVs in sorted order, so every platform picks the same cities."""
    all_files = sorted(glob.glob(os.path.join(data_dir, "*.csv")))
    return [p for p in all_files if os.path.basename(p).lower() != "city_info.csv"]


def city_id_from_path(p):
    return os.path.splitext(os.path.basename(p))[0]


def standardize_city_df(df, city_id):
    cols = {c.lower(): c for c in df.columns}
    out = df[[cols["date"], cols["tmax"], cols["tmin"], cols["prcp"]]].copy()
    out.columns = ["date", *BASE_COLS]
    out["date"] = pd.to_datetime(out["date"])
    out["city_id"] = city_id
    for c in BASE_COLS:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    return out.sort_values("date").reset_index(drop=True)


def load_cities(paths, city_info):
    """Concatenate the given city files and attach lat/lon from city_info."""
    frames = [standardize_city_df(pd.read_csv(p), city_id_from_path(p)) for p in paths]
    data = pd.concat(frames, ignore_index=True)

    lower = {c.lower(): c for c in city_info.columns}
    id_col, lat_col, lon_col = lower.get("id"), lower.get("lat"), lower.get("lon")
    assert id_col and lat_col and lon_col, "city_info needs ID, Lat and Lon columns."
    meta = city_info[[id_col, lat_col, lon_col]].copy()
    meta.columns = ["city_id", "lat", "lon"]
    return data.merge(meta, on="city_id", how="left")


# ---------------------------------------------------------------- features

def feature_columns(lags, rolls):
    return (
        ["lat", "lon", "sin_doy", "cos_doy"]
        + [f"{c}_lag{l}" for l in lags for c in BASE_COLS]
        + [f"{c}_diff1" for c in BASE_COLS]
        + [f"{c}_roll{w}_mean" for w in rolls for c in BASE_COLS]
        + [f"{c}_roll{w}_std" for w in rolls for c in BASE_COLS]
    )


def add_time_features(df):
    d = df.copy()
    d["dayofyear"] = d["date"].dt.day_of_year
    d["sin_doy"] = np.sin(2 * np.pi * d["dayofyear"] / 365.25)
    d["cos_doy"] = np.cos(2 * np.pi * d["dayofyear"] / 365.25)
    return d


def add_lags_rolls(df, lags, rolls):
    d = df.copy().sort_values(["city_id", "date"])
    g = d.groupby("city_id", sort=False)
    for lag in lags:
        for col in BASE_COLS:
            d[f"{col}_lag{lag}"] = g[col].shift(lag)
    for col in BASE_COLS:
        d[f"{col}_diff1"] = g[col].diff(1)
    for win in rolls:
        for col in BASE_COLS:
            r = g[col].shift(1).rolling(win)
            d[f"{col}_roll{win}_mean"] = r.mean()
            d[f"{col}_roll{win}_std"] = r.std()
    return d


def build_model_frame(data, lags, rolls):
    """Features plus next-day targets; rows with any gap are dropped."""
    d = add_lags_rolls(add_time_features(data), lags, rolls)
    for col in BASE_COLS:
        d[f"{col}_target"] = d.groupby("city_id")[col].shift(-1)
    feats = feature_columns(lags, rolls)
    return d.dropna(subset=feats + TARGET_COLS).reset_index(drop=True), feats


def time_split(model_df, train_end, val_end):
    dates = model_df["date"]
    train_end, val_end = pd.Timestamp(train_end), pd.Timestamp(val_end)
    return (
        model_df[dates <= train_end].copy(),
        model_df[(dates > train_end) & (dates <= val_end)].copy(),
        model_df[dates > val_end].copy(),
    )


# ---------------------------------------------------------------- model

class TabDataset(Dataset):
    def __init__(self, X, y):
        self.X = torch.from_numpy(X)
        self.y = torch.from_numpy(y)

    def __len__(self):
        return len(self.X)

    def __getitem__(self, i):
        return self.X[i], self.y[i]


def make_loaders(train_df, val_df, test_df, feats, cfg, device):
    """Fit the scaler on train only; return (scaler, train, val, test loaders)."""
    scaler = StandardScaler()
    X = {k: df[feats].values.astype(np.float32) for k, df in
         (("train", train_df), ("val", val_df), ("test", test_df))}
    y = {k: df[TARGET_COLS].values.astype(np.float32) for k, df in
         (("train", train_df), ("val", val_df), ("test", test_df))}
    Xs = {"train": scaler.fit_transform(X["train"]).astype(np.float32)}
    Xs["val"] = scaler.transform(X["val"]).astype(np.float32)
    Xs["test"] = scaler.transform(X["test"]).astype(np.float32)

    pin = device.type == "cuda"
    workers = cfg.num_workers
    gen = torch.Generator().manual_seed(cfg.seed)

    def loader(k, shuffle):
        return DataLoader(
            TabDataset(Xs[k], y[k]),
            batch_size=cfg.batch_size,
            shuffle=shuffle,
            generator=gen if shuffle else None,
            num_workers=workers,
            pin_memory=pin,
            persistent_workers=workers > 0,
            prefetch_factor=cfg.prefetch_factor if workers > 0 else None,
        )

    return scaler, loader("train", True), loader("val", False), loader("test", False)


class MLP(nn.Module):
    def __init__(self, in_dim, out_dim=3, width=1024, depth=8, dropout=0.1):
        super().__init__()
        layers = []
        d = in_dim
        for _ in range(depth):
            layers += [nn.Linear(d, width), nn.LayerNorm(width), nn.GELU(), nn.Dropout(dropout)]
            d = width
        layers += [nn.Linear(d, out_dim)]
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        return self.net(x)


def build_model(n_features, cfg, device):
    return MLP(n_features, len(TARGET_COLS), cfg.width, cfg.depth, cfg.dropout).to(device)


# ---------------------------------------------------------------- training

def train(model, train_loader, val_loader, cfg, device):
    """Train for cfg.epochs; return (epoch_rows, total_train_sec).

    What is timed (see docs/benchmark-method.md): each epoch_sec covers one
    full training pass plus one validation pass, ending with a CUDA sync.
    total_train_sec covers all epochs, including epoch 1.
    """
    use_amp = device.type == "cuda"
    loss_fn = nn.SmoothL1Loss(beta=1.0)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    scaler_amp = torch.amp.GradScaler("cuda", enabled=use_amp)

    # The validation pass runs with autograd on, exactly as in the archived
    # runs, so new epoch times stay comparable with runs/. Wrapping it in
    # torch.no_grad() would be faster but would change what is timed.
    def run_epoch(loader, is_train):
        model.train(is_train)
        total, n = 0.0, 0
        for Xb, yb in loader:
            Xb = Xb.to(device, non_blocking=True)
            yb = yb.to(device, non_blocking=True)
            if is_train:
                opt.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device.type, enabled=use_amp):
                loss = loss_fn(model(Xb), yb)
            if is_train:
                scaler_amp.scale(loss).backward()
                scaler_amp.step(opt)
                scaler_amp.update()
            total += loss.item() * Xb.size(0)
            n += Xb.size(0)
        return total / max(n, 1)

    train_samples = len(train_loader.dataset)
    rows = []
    t0 = time.perf_counter()
    for epoch in range(1, cfg.epochs + 1):
        e0 = time.perf_counter()
        tr = run_epoch(train_loader, True)
        va = run_epoch(val_loader, False)
        if device.type == "cuda":
            torch.cuda.synchronize()
        sec = time.perf_counter() - e0
        rows.append({
            "epoch": epoch,
            "train_loss": tr,
            "val_loss": va,
            "epoch_sec": sec,
            "throughput_samples_per_sec": train_samples / sec if sec > 0 else None,
        })
        print(f"Epoch {epoch:02d} | train {tr:.4f} | val {va:.4f} | "
              f"time {sec:.2f}s | throughput {rows[-1]['throughput_samples_per_sec']:.1f} samples/s")
    return rows, time.perf_counter() - t0


def summarize(epoch_rows, total_sec):
    df = pd.DataFrame(epoch_rows)
    return {
        "total_training_sec": total_sec,
        "total_training_min": total_sec / 60.0,
        "avg_epoch_sec": float(df["epoch_sec"].mean()),
        "avg_throughput_samples_per_sec": float(df["throughput_samples_per_sec"].mean()),
    }


# ---------------------------------------------------------------- evaluation

def predict_all(model, loader, device):
    model.eval()
    preds, trues = [], []
    with torch.no_grad():
        for Xb, yb in loader:
            preds.append(model(Xb.to(device, non_blocking=True)).float().cpu().numpy())
            trues.append(yb.numpy())
    return np.vstack(preds), np.vstack(trues)


def test_metrics(pred, true):
    return {
        name: {
            "MAE": float(mean_absolute_error(true[:, i], pred[:, i])),
            "RMSE": float(np.sqrt(mean_squared_error(true[:, i], pred[:, i]))),
        }
        for i, name in enumerate(TARGET_COLS)
    }


def city_metrics(pred, true, city_ids):
    err = pred - true
    df = pd.DataFrame({"city_id": city_ids})
    agg = {}
    for i, c in enumerate(BASE_COLS):
        df[f"abs_{c}"] = np.abs(err[:, i])
        df[f"sq_{c}"] = err[:, i] ** 2
        agg[f"MAE_{c}"] = (f"abs_{c}", "mean")
        agg[f"RMSE_{c}"] = (f"sq_{c}", lambda x: float(np.sqrt(np.mean(x))))
    return df.groupby("city_id").agg(**agg).reset_index()


# ---------------------------------------------------------------- outputs

def run_metadata(cfg, device, model, n_features, splits, env_report):
    train_df, val_df, test_df = splits
    meta = {
        "run_id": datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%SZ"),
        "platform_label": cfg.platform_label,
        "instance_label": platform.node(),
        "slurm_job_id": os.getenv("SLURM_JOB_ID"),
        "cpu_or_gpu": "GPU" if device.type == "cuda" else "CPU",
        "torch_cuda_available": bool(torch.cuda.is_available()),
        "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
        "device": str(device),
        "n_features": n_features,
        "model_params": int(sum(p.numel() for p in model.parameters())),
        "pin_memory": device.type == "cuda",
        "amp_enabled": device.type == "cuda",
        "n_train_rows": int(len(train_df)),
        "n_val_rows": int(len(val_df)),
        "n_test_rows": int(len(test_df)),
        "cities": sorted(train_df["city_id"].unique().tolist()),
    }
    meta.update({k: v for k, v in asdict(cfg).items() if k != "extra"})
    meta["lags"], meta["rolls"] = list(cfg.lags), list(cfg.rolls)
    if device.type == "cuda":
        meta["gpu_name"] = torch.cuda.get_device_name(0)
    meta["environment"] = env_report
    return meta


def write_outputs(cfg, epoch_rows, summary, metrics, meta, model, scaler):
    """Write every artifact into cfg.run_dir, in the layout runs/ archives use."""
    import joblib

    pd.DataFrame(epoch_rows).to_csv(cfg.path("outputs", "metrics", "epoch_timing.csv"), index=False)
    pd.DataFrame(epoch_rows).to_csv(cfg.path("outputs", "metrics", "history.csv"), index=False)
    with open(cfg.path("outputs", "metrics", "run_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)
    with open(cfg.path("outputs", "metrics", "test_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)
    with open(cfg.path("results", "benchmarks", "run_metadata.json"), "w") as f:
        json.dump(meta, f, indent=2)
    torch.save(model.state_dict(), cfg.path("outputs", "models", "mlp_state.pt"))
    joblib.dump(scaler, cfg.path("outputs", "models", "feature_scaler.pkl"))

    row = pd.DataFrame([{
        "Run ID": meta["run_id"],
        "Platform": meta["platform_label"],
        "Instance": meta["instance_label"],
        "CPU/GPU": meta["cpu_or_gpu"],
        "GPU Name": meta.get("gpu_name", ""),
        "Time per Epoch (sec)": summary["avg_epoch_sec"],
        "Total Training Time (min)": summary["total_training_min"],
    }])
    row.to_csv(cfg.path("results", "benchmarks", "benchmark_row.csv"), index=False)
    return row
