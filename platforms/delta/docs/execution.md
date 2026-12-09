# Delta execution

Execution on Delta goes through Slurm:

- *Login node:* clone, create the environment, fetch data, submit the job.
- *Compute node (via Slurm):* run the notebook, log GPU use, write artifacts to `work/`.
- Back on the *login node*: inspect the results.

Settings for this system (partition, GPU request, CPUs, memory, modules) are in
[`platforms/delta/platform.env`](../platform.env). The job itself is the shared
`scripts/forecast.slurm`.

## Login

`ssh <user>@login.delta.ncsa.illinois.edu`

## Clone

```bash
mkdir -p ~/repos && cd ~/repos
git clone https://github.com/ms-cc-org/NAIRR-workflows.git
cd NAIRR-workflows
bash scripts/preflight.sh delta
```

## Environment

Install [Miniforge](https://github.com/conda-forge/miniforge) if `conda` is not available (or `module load anaconda3_gpu` and use its `conda`), then:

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
`rsync -avP 7890488/ <user>@login.delta.ncsa.illinois.edu:~/repos/NAIRR-workflows/7890488/`, then
`bash scripts/get_data.sh --verify` on the login node.

## Submit

```bash
SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh delta --dry-run   # show the sbatch command
SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh delta
squeue -u $USER          # PD = pending, R = running; the job is done when it disappears
```

Smoke test first (about a minute): `N_CITIES=2 EPOCHS=1 SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh delta`.
Override any resource for one submission, e.g. `SLURM_TIME=01:00:00 bash scripts/submit.sh delta`.
Scheduler logs go to `work/slurm/delta_<jobid>.out` and `.err`.

## Check the output

```bash
ls work/delta/                                          # one folder per run
tail -n 40 work/delta/<run>/results/benchmarks/nbconvert_stderr.txt
cat work/delta/<run>/results/benchmarks/run_metadata.json
```

`work/` is ignored by Git, so a run leaves `git status` clean. To keep a run as evidence,
see [CONTRIBUTING.md](../../../CONTRIBUTING.md#archiving-a-run).
