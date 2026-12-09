#!/usr/bin/env bash
# Run the forecasting notebook on one platform and write every artifact to
# RUN_DIR (default work/<platform>/<date>-<jobid>/, ignored by Git).
#
# Usage:
#   bash scripts/run_forecast.sh <platform>          # on a VM, or inside a Slurm job
#   bash scripts/submit.sh <platform>                # Slurm platforms: submit a job
#
# <platform> is a folder under platforms/ that holds a platform.env.
# Any setting below can be overridden from the environment, e.g.
#   N_CITIES=2 EPOCHS=1 bash scripts/run_forecast.sh jetstream2   # smoke test
# SKIP_CONDA=1 uses whatever python is already on PATH (used by CI).

set -euo pipefail

platform="${1:-}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "$REPO_ROOT"

PLATFORM_ENV="platforms/${platform}/platform.env"
if [ -z "$platform" ] || [ ! -f "$PLATFORM_ENV" ]; then
  echo "Usage: bash scripts/run_forecast.sh <platform>"
  echo "Platforms: $(cd platforms && ls -d */ | tr -d / | tr '\n' ' ')"
  exit 2
fi
# shellcheck source=/dev/null
source "$PLATFORM_ENV"

# ---- environment
if [ -n "${SLURM_JOB_ID:-}" ] && [ -n "${MODULES:-}" ] && command -v module >/dev/null 2>&1; then
  module purge
  for m in $MODULES; do module load "$m" || echo "WARN: module load $m failed"; done
fi
if [ "${SKIP_CONDA:-0}" != "1" ]; then
  source "$(conda info --base)/etc/profile.d/conda.sh"
  if ! conda env list | awk '{print $1}' | grep -qx "$CONDA_ENV"; then
    echo "Conda env $CONDA_ENV not found. Create it first: conda env create -f $ENV_FILE"
    exit 1
  fi
  set +u; conda activate "$CONDA_ENV"; set -u
fi

# ---- run settings (defaults reproduce the 2026-03-04 benchmark runs)
export PLATFORM_LABEL
export N_CITIES="${N_CITIES:-25}"
export EPOCHS="${EPOCHS:-50}"
export BATCH_SIZE="${BATCH_SIZE:-8192}"
export WIDTH="${WIDTH:-1024}"
export DEPTH="${DEPTH:-8}"
export DROPOUT="${DROPOUT:-0.1}"
export LAGS="${LAGS:-1,3,7,14,30,60}"
export ROLLS="${ROLLS:-7,30}"
export NUM_WORKERS="${NUM_WORKERS:-${DEFAULT_NUM_WORKERS:-${SLURM_CPUS_PER_TASK:-${CPUS:-8}}}}"
export PREFETCH_FACTOR="${PREFETCH_FACTOR:-4}"
export SEED="${SEED:-42}"
export DETERMINISTIC="${DETERMINISTIC:-0}"

job="${SLURM_JOB_ID:-$(date -u +%H%M%SZ)}"
export RUN_DIR="${RUN_DIR:-work/${platform}/$(date -u +%Y-%m-%d)-${job}}"
mkdir -p "$RUN_DIR/outputs/reports" "$RUN_DIR/results/benchmarks" "$RUN_DIR/results/system"
bench="$RUN_DIR/results/benchmarks"
echo "Platform: $PLATFORM_LABEL  Run dir: $RUN_DIR"

if [ ! -f "${DATA_DIR:-7890488}/city_info.csv" ]; then
  echo "Dataset missing. Fetching cities 1..${N_CITIES} from figshare."
  bash scripts/get_data.sh "$N_CITIES"
fi

# ---- GPU monitoring
GPU_PID=""
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi > "$bench/nvidia_smi.txt" 2>&1 || true
  nvidia-smi --query-gpu=timestamp,name,utilization.gpu,utilization.memory,memory.used,memory.total \
    --format=csv -l 1 > "$bench/gpu_metrics.csv" 2>/dev/null &
  GPU_PID=$!
else
  echo "nvidia-smi not found (CPU run)" > "$bench/nvidia_smi.txt"
fi
cleanup() { [ -n "$GPU_PID" ] && kill "$GPU_PID" 2>/dev/null || true; }
trap cleanup EXIT

# ---- execute
timer=()
if /usr/bin/time -v true >/dev/null 2>&1; then timer=(/usr/bin/time -v); fi
status=0
${timer[@]+"${timer[@]}"} python -m nbconvert --to notebook --execute forecasting.ipynb \
  --ExecutePreprocessor.kernel_name=python3 \
  --ExecutePreprocessor.timeout=7200 \
  --output-dir "$RUN_DIR/outputs/reports" \
  --output "forecasting.${platform}.executed.ipynb" \
  > "$bench/nbconvert_stdout.txt" 2> "$bench/nbconvert_stderr.txt" || status=$?
cleanup

# ---- system snapshot
if declare -F platform_snapshot >/dev/null; then platform_snapshot "$RUN_DIR"; fi
{
  echo "DATE"; date -u +%Y-%m-%dT%H:%M:%SZ
  echo "GIT_COMMIT"; git rev-parse HEAD
  echo "GIT_DIRTY"; git status --porcelain | head -20
  echo "HOST"; hostname
  echo "OS"; uname -a
  echo "CPU"; lscpu 2>/dev/null || sysctl -n machdep.cpu.brand_string 2>/dev/null || true
  echo "MEM"; free -h 2>/dev/null || true
  echo "SLURM"; env | grep -E '^SLURM_(JOB_ID|JOB_ACCOUNT|JOB_PARTITION|CPUS_PER_TASK|MEM_PER_NODE|JOB_GPUS)=' || true
  echo "NVIDIA_SMI"; cat "$bench/nvidia_smi.txt"
  echo "CONDA_ENV"; echo "${CONDA_DEFAULT_ENV:-none}"
  echo "PYTHON"; command -v python; python --version
  echo "PIP_FREEZE"; python -m pip freeze 2>/dev/null || true
} > "$RUN_DIR/results/system/env_snapshot.txt"

if [ "$status" -ne 0 ]; then
  echo "Notebook failed (exit $status). See $bench/nbconvert_stderr.txt"
  tail -n 30 "$bench/nbconvert_stderr.txt" || true
  exit "$status"
fi
echo "Done: $RUN_DIR"
echo "To archive it as evidence: cp -r $RUN_DIR runs/${platform}/ (see CONTRIBUTING.md)"
