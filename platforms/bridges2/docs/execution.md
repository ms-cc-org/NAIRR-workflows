# Bridges-2 execution

Execution on Bridges-2 goes through Slurm:

- *Login node:* clone, create the environment, fetch data, submit the job.
- *Compute node (via Slurm):* run the notebook, log GPU use, write artifacts to `work/`.
- Back on the *login node*: inspect the results.

Settings for this system (partition, GPU request, CPUs, memory, modules) are in
[`platforms/bridges2/platform.env`](../platform.env). The job itself is the shared
`scripts/forecast.slurm`.

## Login

`ssh <user>@bridges2.psc.edu`

## Clone

```bash
mkdir -p ~/repos && cd ~/repos
git clone https://github.com/ms-cc-org/NAIRR-workflows.git
cd NAIRR-workflows
bash scripts/preflight.sh bridges2
```

## Environment

Install [Miniforge](https://github.com/conda-forge/miniforge) if `conda` is not available (or `module load anaconda3`), then:

```bash
cd ~/repos/NAIRR-workflows
conda env create -f environment.yml
```

This creates `nairr-forecast`. The scripts activate it for you.

## Dataset

```bash
bash scripts/get_data.sh          # all 210 cities, ~305 MB, checksums verified
```

If the login node has no internet access, run `get_data.sh` on your laptop and copy the folder:
`rsync -avP 7890488/ <user>@bridges2.psc.edu:~/repos/NAIRR-workflows/7890488/`, then
`bash scripts/get_data.sh --verify` on the login node.

## Submit

```bash
SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh bridges2 --dry-run   # show the sbatch command
SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh bridges2
squeue -u $USER          # PD = pending, R = running; the job is done when it disappears
```

Smoke test first (about a minute): `N_CITIES=2 EPOCHS=1 SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh bridges2`.
Override any resource for one submission, e.g. `SLURM_TIME=01:00:00 bash scripts/submit.sh bridges2`.
Scheduler logs go to `work/slurm/bridges2_<jobid>.out` and `.err`.

GPU-shared allows at most 5 CPUs and about 22.75 GB of memory per GPU, which is why
`platform.env` asks for 5 CPUs and 22G. See [error_handling.md](error_handling.md).

## Check the output

```bash
ls work/bridges2/                                          # one folder per run
tail -n 40 work/bridges2/<run>/results/benchmarks/nbconvert_stderr.txt
cat work/bridges2/<run>/results/benchmarks/run_metadata.json
```

`work/` is ignored by Git, so a run leaves `git status` clean. To keep a run as evidence,
see [CONTRIBUTING.md](../../../CONTRIBUTING.md#archiving-a-run).
