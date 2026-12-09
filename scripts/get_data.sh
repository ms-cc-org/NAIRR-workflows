#!/usr/bin/env bash
# Download Lai & Dzombak (2019), doi:10.1184/R1/7890488.v6, from figshare
# into 7890488/ and verify every file against scripts/7890488-v6.sha256.
#
# Usage:
#   bash scripts/get_data.sh            # all 210 cities + city_info.csv + README.txt
#   bash scripts/get_data.sh 2          # only the first 2 cities (sorted), for smoke tests
#   bash scripts/get_data.sh --verify   # check files already in 7890488/, download nothing
#
# Files that already exist with the right checksum are not downloaded again.
# DATA_DIR overrides the target folder (default: 7890488).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
MANIFEST="${SCRIPT_DIR}/7890488-v6.sha256"
DATA_DIR="${DATA_DIR:-${REPO_ROOT}/7890488}"
BASE_URL="https://ndownloader.figshare.com/files"

limit=""
verify_only=0
case "${1:-}" in
  "") ;;
  --verify) verify_only=1 ;;
  *[!0-9]*) echo "Usage: bash scripts/get_data.sh [N_CITIES | --verify]"; exit 2 ;;
  *) limit="$1" ;;
esac

if command -v sha256sum >/dev/null 2>&1; then
  sha256() { sha256sum "$1" | cut -d' ' -f1; }
elif command -v shasum >/dev/null 2>&1; then
  sha256() { shasum -a 256 "$1" | cut -d' ' -f1; }
else
  echo "Need sha256sum or shasum on PATH." >&2
  exit 1
fi

# Manifest rows: sha256  name  figshare_file_id  size. City files are every
# *.csv except city_info.csv, in sorted order, matching the notebook.
entries="$(grep -v '^#' "$MANIFEST" | sort -k2,2)"
support="$(echo "$entries" | awk '$2 == "city_info.csv" || $2 !~ /\.csv$/')"
cities="$(echo "$entries" | awk '$2 != "city_info.csv" && $2 ~ /\.csv$/')"
if [ -n "$limit" ]; then
  cities="$(echo "$cities" | head -n "$limit")"
fi
wanted="$(printf '%s\n%s\n' "$support" "$cities")"

mkdir -p "$DATA_DIR"
n_ok=0
n_bad=0
while read -r sum name file_id _size; do
  [ -z "$sum" ] && continue
  dest="${DATA_DIR}/${name}"
  if [ -f "$dest" ] && [ "$(sha256 "$dest")" = "$sum" ]; then
    n_ok=$((n_ok + 1))
    continue
  fi
  if [ "$verify_only" -eq 1 ]; then
    echo "MISSING OR CHANGED: ${name}"
    n_bad=$((n_bad + 1))
    continue
  fi
  echo "Downloading ${name}"
  curl -fsSL --retry 3 --retry-delay 2 -o "${dest}.part" "${BASE_URL}/${file_id}"
  if [ "$(sha256 "${dest}.part")" = "$sum" ]; then
    mv "${dest}.part" "$dest"
    n_ok=$((n_ok + 1))
  else
    rm -f "${dest}.part"
    echo "CHECKSUM MISMATCH: ${name}"
    n_bad=$((n_bad + 1))
  fi
done <<< "$wanted"

echo "${n_ok} files verified in ${DATA_DIR}, ${n_bad} failed."
[ "$n_bad" -eq 0 ]
