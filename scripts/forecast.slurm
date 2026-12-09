#!/bin/bash
# The one Slurm job for every HPC platform. Do not sbatch this directly:
# scripts/submit.sh passes account, partition, GPU request, CPUs, memory and
# time from platforms/<platform>/platform.env on the sbatch command line.
#SBATCH -N 1
#SBATCH --ntasks=1
#SBATCH -J nairr_forecast

set -euo pipefail
echo "START: $(date -u +%Y-%m-%dT%H:%M:%SZ)  HOST: $(hostname)  JOB: ${SLURM_JOB_ID}"
echo "ACCOUNT: ${SLURM_JOB_ACCOUNT:-?}  PARTITION: ${SLURM_JOB_PARTITION:-?}  CPUS: ${SLURM_CPUS_PER_TASK:-?}"

cd "${SLURM_SUBMIT_DIR}"
bash scripts/run_forecast.sh "${PLATFORM:?submit with scripts/submit.sh <platform>}"

echo "END: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
