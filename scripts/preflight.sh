#!/usr/bin/env bash
set -euo pipefail

platform="${1:-}"

platforms="$(cd "$(dirname "${BASH_SOURCE[0]}")/../platforms" && ls -d */ | tr -d / | tr '\n' ' ')"
if [ -z "$platform" ] || [ ! -f "platforms/${platform}/platform.env" ]; then
  echo "Usage: bash scripts/preflight.sh <platform>   (run from the repository root)"
  echo "Platforms: ${platforms}"
  exit 2
fi
# shellcheck source=/dev/null
source "platforms/${platform}/platform.env"

echo "== Repository =="
git rev-parse --show-toplevel
git status --short

echo
echo "== Dataset =="
if [ -f "7890488/city_info.csv" ]; then
  csv_count="$(find 7890488 -maxdepth 1 -name '*.csv' | wc -l | tr -d ' ')"
  echo "Found 7890488/city_info.csv and ${csv_count} CSV files (211 = full dataset)."
  echo "Verify checksums with: bash scripts/get_data.sh --verify"
else
  echo "Missing 7890488/city_info.csv"
  echo "Fetch it with: bash scripts/get_data.sh   (or let the run script fetch it)"
fi

echo
echo "== Conda =="
if command -v conda >/dev/null 2>&1; then
  conda --version
  if conda env list | awk '{print $1}' | grep -qx "$CONDA_ENV"; then
    echo "Environment $CONDA_ENV exists."
  else
    echo "Environment $CONDA_ENV missing. Create it: conda env create -f $ENV_FILE"
  fi
else
  echo "conda not found on PATH. Install Miniforge or load your site's conda module."
fi

echo
echo "== Python and notebook tools =="
command -v python || true
command -v jupyter || true

echo
echo "== GPU =="
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi -L || true
else
  echo "nvidia-smi not found; this is expected on CPU-only tests."
fi

if [ "${KIND:-}" = "slurm" ]; then
  echo
  echo "== Slurm =="
  command -v sbatch || echo "sbatch not found on PATH"
  echo "Submit with: SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh ${platform}"
  echo "Planned request:"
  SLURM_ACCOUNT="${SLURM_ACCOUNT:-YOUR_ALLOCATION}" bash scripts/submit.sh "$platform" --dry-run
fi
