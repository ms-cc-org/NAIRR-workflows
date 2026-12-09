#!/usr/bin/env bash
set -euo pipefail

echo "NAIRR-workflows: choose a platform"
echo
echo "Platform guides: docs/platforms.md"
echo "Workshop guide:  WORKSHOP.md"
echo
echo "1. Preflight:    bash scripts/preflight.sh <platform>"
echo "2. Environment:  conda env create -f environment.yml   (CPU only: environment-cpu.yml)"
echo "3. Data:         bash scripts/get_data.sh"
echo "4. Run:"
echo "   VM (jetstream2, aws):           bash scripts/run_forecast.sh <platform>"
echo "   Slurm (bridges2, delta, anvil): SLURM_ACCOUNT=<acct> bash scripts/submit.sh <platform>"
echo
echo "Results go to work/<platform>/<date>-<jobid>/ (ignored by Git)."
echo "Archived evidence: runs/<platform>/<date>/"
