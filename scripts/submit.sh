#!/usr/bin/env bash
# Submit scripts/forecast.slurm for one Slurm platform.
#
# Usage:
#   bash scripts/submit.sh <platform> [extra sbatch args]
#   SLURM_ACCOUNT=abc123 bash scripts/submit.sh delta
#   bash scripts/submit.sh delta --dry-run     # print the sbatch command only
#
# Settings come from platforms/<platform>/platform.env; SLURM_ACCOUNT,
# SLURM_PARTITION, SLURM_GPUS, CPUS, MEMORY and SLURM_TIME can be overridden
# from the environment. Run settings (EPOCHS, N_CITIES, ...) are passed through.

set -euo pipefail

platform="${1:-}"
shift || true
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."

PLATFORM_ENV="platforms/${platform}/platform.env"
if [ -z "$platform" ] || [ ! -f "$PLATFORM_ENV" ]; then
  echo "Usage: bash scripts/submit.sh <platform> [--dry-run] [sbatch args]"
  exit 2
fi

# Keep values the caller exported, then load the platform file.
caller_account="${SLURM_ACCOUNT:-}"; caller_partition="${SLURM_PARTITION:-}"
caller_gpus="${SLURM_GPUS:-}"; caller_cpus="${CPUS:-}"; caller_mem="${MEMORY:-}"
caller_time="${SLURM_TIME:-}"
# shellcheck source=/dev/null
source "$PLATFORM_ENV"
if [ "${KIND:-}" != "slurm" ]; then
  echo "$platform is not a Slurm platform. Run: bash scripts/run_forecast.sh $platform"
  exit 2
fi
SLURM_ACCOUNT="${caller_account:-$SLURM_ACCOUNT}"
SLURM_PARTITION="${caller_partition:-$SLURM_PARTITION}"
SLURM_GPUS="${caller_gpus:-$SLURM_GPUS}"
CPUS="${caller_cpus:-$CPUS}"
MEMORY="${caller_mem:-$MEMORY}"
SLURM_TIME="${caller_time:-${SLURM_TIME:-04:00:00}}"

dry_run=0
args=()
for a in "$@"; do
  if [ "$a" = "--dry-run" ]; then dry_run=1; else args+=("$a"); fi
done

if [ "$SLURM_ACCOUNT" = "YOUR_ALLOCATION" ] && [ "$dry_run" -eq 0 ]; then
  echo "Set your allocation: SLURM_ACCOUNT=<account> bash scripts/submit.sh $platform"
  exit 2
fi

mkdir -p work/slurm
# shellcheck disable=SC2206
cmd=(sbatch
  --account="$SLURM_ACCOUNT"
  --partition="$SLURM_PARTITION"
  $SLURM_GPUS
  --cpus-per-task="$CPUS"
  --mem="$MEMORY"
  --time="$SLURM_TIME"
  --job-name="forecast_${platform}"
  --output="work/slurm/${platform}_%j.out"
  --error="work/slurm/${platform}_%j.err"
  --export="ALL,PLATFORM=${platform}"
  "${args[@]+"${args[@]}"}"
  scripts/forecast.slurm)

echo "${cmd[*]}"
if [ "$dry_run" -eq 0 ]; then
  "${cmd[@]}"
  echo "Logs: work/slurm/${platform}_<jobid>.out|.err   Results: work/${platform}/<date>-<jobid>/"
fi
