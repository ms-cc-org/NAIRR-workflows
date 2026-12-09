#!/usr/bin/env python3
"""Build docs/benchmark_comparison.csv and the results table from run folders.

Usage:
    python scripts/build_comparison.py            # rewrite the CSV and the table in
                                                  # docs/benchmark-results.md
    python scripts/build_comparison.py --check    # exit 1 if either is out of date

Which runs count is set in docs/benchmark_runs.csv (one row per run folder).
Several folders for one platform are repeats: the table reports their mean,
n and standard deviation. Hardware, charge rate and price source come from
platforms/<platform>/platform.env. Method: docs/benchmark-method.md.
Standard library only, so it runs anywhere.
"""

import argparse
import csv
import glob
import io
import json
import os
import re
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS_LIST = os.path.join(ROOT, "docs", "benchmark_runs.csv")
OUT_CSV = os.path.join(ROOT, "docs", "benchmark_comparison.csv")
RESULTS_MD = os.path.join(ROOT, "docs", "benchmark-results.md")
NORM_ROWS = 2_300_000  # rows per normalized epoch, about the mean train-set size
BEGIN, END = "<!-- BEGIN GENERATED TABLE -->", "<!-- END GENERATED TABLE -->"


def read_platform_env(platform):
    vals = {}
    with open(os.path.join(ROOT, "platforms", platform, "platform.env")) as f:
        for line in f:
            m = re.match(r'^([A-Z_]+)=(.*)$', line.strip())
            if m:
                vals[m.group(1)] = m.group(2).strip().strip('"').replace("\\$", "$")
    return vals


def wall_seconds(bench_dir, train_sec):
    """Elapsed wall clock of nbconvert, from /usr/bin/time -v output.

    Some archived folders hold logs from more than one attempt, so take the
    shortest elapsed time that is still at least as long as the training.
    """
    found = []
    for f in glob.glob(os.path.join(bench_dir, "nbconvert_stderr*.txt")) + \
            glob.glob(os.path.join(bench_dir, "time_*.txt")):
        for m in re.finditer(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): ([\d:.]+)", open(f).read()):
            secs = 0.0
            for part in m.group(1).split(":"):
                secs = secs * 60 + float(part)
            found.append(secs)
    valid = [s for s in found if s >= train_sec]
    return min(valid) if valid else None


def gpu_stats(bench_dir):
    """(mean utilization of samples above 5%, peak memory MiB) from nvidia-smi logs.

    Uses the log with the most active samples; CPU runs return (None, None).
    """
    best = (0, None, None)
    for f in glob.glob(os.path.join(bench_dir, "gpu*.csv")):
        rows = list(csv.reader(open(f)))
        if len(rows) < 2:
            continue
        head = [c.strip() for c in rows[0]]
        if "utilization.gpu [%]" not in head:
            continue
        ui, mi = head.index("utilization.gpu [%]"), head.index("memory.used [MiB]")
        util, mem = [], []
        for r in rows[1:]:
            try:
                util.append(float(r[ui].split()[0]))
                mem.append(float(r[mi].split()[0]))
            except (IndexError, ValueError):
                continue
        active = [u for u in util if u > 5]
        if len(active) > best[0]:
            best = (len(active), statistics.mean(active), max(mem))
    return best[1], best[2]


def run_record(run_dir):
    bench = os.path.join(ROOT, run_dir, "results", "benchmarks")
    metrics = os.path.join(ROOT, run_dir, "outputs", "metrics")
    meta = json.load(open(os.path.join(bench, "run_metadata.json")))
    epochs = list(csv.DictReader(open(os.path.join(metrics, "epoch_timing.csv"))))
    secs = [float(r["epoch_sec"]) for r in epochs]
    tput = [float(r["throughput_samples_per_sec"]) for r in epochs]
    summary = json.load(open(os.path.join(metrics, "run_summary.json")))
    test = json.load(open(os.path.join(metrics, "test_metrics.json")))
    util, mem = gpu_stats(bench)
    return {
        "run_dir": run_dir,
        "run_id": meta["run_id"],
        "device": meta.get("device", ""),
        "epochs": meta["epochs"],
        "batch_size": meta["batch_size"],
        "num_workers": meta.get("num_workers"),
        "n_train_rows": meta.get("n_train_rows"),
        "avg_epoch_sec": statistics.mean(secs),
        "median_epoch_sec": statistics.median(secs),
        "first_epoch_sec": secs[0],
        "epoch_sec_sd_within": statistics.stdev(secs) if len(secs) > 1 else None,
        "train_sec": summary["total_training_sec"],
        "wall_sec": wall_seconds(bench, summary["total_training_sec"]),
        "throughput": statistics.mean(tput),
        "gpu_util_active_pct": util,
        "gpu_mem_peak_mib": mem,
        "tmax_mae": test["tmax_target"]["MAE"],
        "tmin_mae": test["tmin_target"]["MAE"],
    }


def mean_sd(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return None, None
    return statistics.mean(vals), (statistics.stdev(vals) if len(vals) > 1 else None)


def build():
    groups = {}
    with open(RUNS_LIST) as f:
        for row in csv.DictReader(f):
            groups.setdefault(row["platform"], []).append(row["run_dir"])

    rows = []
    for platform, dirs in groups.items():
        env = read_platform_env(platform)
        recs = [run_record(d) for d in dirs]
        out = {
            "platform": env["PLATFORM_LABEL"],
            "hardware": env["HARDWARE"],
            "role": env.get("ROLE", ""),
            "n_runs": len(recs),
            "run_dirs": ";".join(r["run_dir"] for r in recs),
            "run_ids": ";".join(r["run_id"] for r in recs),
            "device": recs[0]["device"],
            "epochs": recs[0]["epochs"],
            "batch_size": recs[0]["batch_size"],
            "num_workers": recs[0]["num_workers"],
            "cpus": env.get("CPUS", ""),
            "n_train_rows": recs[0]["n_train_rows"],
        }
        for key in ("avg_epoch_sec", "median_epoch_sec", "first_epoch_sec", "train_sec",
                    "wall_sec", "throughput", "gpu_util_active_pct", "gpu_mem_peak_mib",
                    "tmax_mae", "tmin_mae"):
            out[key], sd = mean_sd(r[key] for r in recs)
            if key in ("avg_epoch_sec", "throughput"):
                out[f"{key}_sd"] = sd
        out["epoch_sec_sd_within"] = mean_sd(r["epoch_sec_sd_within"] for r in recs)[0]
        out["charge_unit"] = env["CHARGE_UNIT"]
        out["charge_rate"] = float(env["CHARGE_RATE"])
        out["price_source"] = env["PRICE_SOURCE"]
        rows.append(out)

    base = next(r for r in rows if r["role"] == "baseline")
    ref = next((r for r in rows if r["role"] == "reference"), None)
    for r in rows:
        r["baseline_run"] = base["run_dirs"]
        r["speedup_vs_cpu"] = r["throughput"] / base["throughput"]
        r["speedup_vs_t4"] = r["throughput"] / ref["throughput"] if ref else None
        r["norm_epoch_sec"] = NORM_ROWS / r["throughput"]
        r["norm_50ep_min"] = 50 * r["norm_epoch_sec"] / 60
        r["wall_h"] = r["wall_sec"] / 3600 if r["wall_sec"] else None
        r["charge_per_run"] = r["wall_h"] * r["charge_rate"] if r["wall_h"] else None
        r["hours_per_1B_samples"] = 1e9 / r["throughput"] / 3600
        r["charge_per_1B_samples"] = r["hours_per_1B_samples"] * r["charge_rate"]
    return rows


def fmt(v, nd=4):
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def to_csv(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: fmt(v) for k, v in r.items()})
    return buf.getvalue()


def to_markdown(rows):
    def pm(m, sd, nd):
        return f"{m:,.{nd}f} ± {sd:,.{nd}f}" if sd is not None else f"{m:,.{nd}f}"

    lines = [
        "| Platform | n | Epochs / batch / workers | Time per epoch, s (mean ± sd across runs) "
        "| Epoch-to-epoch sd, s | Throughput, samples/s | Speedup vs CPU | Charge per run "
        "| Price source | Baseline run |",
        "| :-- | --: | :-- | --: | --: | --: | --: | --: | :-- | :-- |",
    ]
    for r in rows:
        charge = (f"${r['charge_per_run']:.3f}" if r["charge_unit"] == "USD"
                  else f"{r['charge_per_run']:.3f} {r['charge_unit']}") if r["charge_per_run"] else ""
        lines.append(
            f"| **{r['platform']}** {r['hardware']} | {r['n_runs']} "
            f"| {r['epochs']} / {r['batch_size']} / {r['num_workers']} "
            f"| {pm(r['avg_epoch_sec'], r['avg_epoch_sec_sd'], 2)} "
            f"| {fmt(r['epoch_sec_sd_within'], 2)} "
            f"| {pm(r['throughput'], r['throughput_sd'], 0)} "
            f"| {r['speedup_vs_cpu']:.1f}x | {charge} | {r['price_source']} | `{r['baseline_run']}` |"
        )
    lines.append("")
    lines.append("n = number of run folders averaged (docs/benchmark_runs.csv). With n = 1 there is no "
                 "across-run spread yet; the epoch-to-epoch sd is the spread within that run.")
    return "\n".join(lines) + "\n"


def splice(text, table):
    if BEGIN not in text:
        raise SystemExit(f"{RESULTS_MD} needs {BEGIN} ... {END} markers")
    head, rest = text.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    return f"{head}{BEGIN}\n{table}{END}{tail}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="fail if outputs are out of date")
    args = ap.parse_args()

    rows = build()
    new_csv = to_csv(rows)
    new_md = splice(open(RESULTS_MD).read(), to_markdown(rows))
    if args.check:
        stale = [p for p, new in ((OUT_CSV, new_csv), (RESULTS_MD, new_md))
                 if not os.path.exists(p) or open(p).read() != new]
        for p in stale:
            print(f"Out of date: {os.path.relpath(p, ROOT)}. Run: python scripts/build_comparison.py")
        sys.exit(1 if stale else 0)
    open(OUT_CSV, "w").write(new_csv)
    open(RESULTS_MD, "w").write(new_md)
    print(f"Wrote {os.path.relpath(OUT_CSV, ROOT)} and the table in {os.path.relpath(RESULTS_MD, ROOT)}")


if __name__ == "__main__":
    main()
