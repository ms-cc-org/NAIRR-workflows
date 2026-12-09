# Anvil execution

Execution on Anvil goes through Slurm:

- *Login node:* clone, create the environment, fetch data, submit the job.
- *Compute node (via Slurm):* run the notebook, log GPU use, write artifacts to `work/`.
- Back on the *login node*: inspect the results.

Settings for this system (partition, GPU request, CPUs, memory, modules) are in
[`platforms/anvil/platform.env`](../platform.env). The job itself is the shared
`scripts/forecast.slurm`.

## Login

`ssh <user>@anvil.rcac.purdue.edu`

## Clone

```bash
mkdir -p ~/repos && cd ~/repos
git clone https://github.com/ms-cc-org/NAIRR-workflows.git
cd NAIRR-workflows
bash scripts/preflight.sh anvil
```

## Environment

Install [Miniforge](https://github.com/conda-forge/miniforge) if `conda` is not available (or `module load anaconda`), then:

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
`rsync -avP 7890488/ <user>@anvil.rcac.purdue.edu:~/repos/NAIRR-workflows/7890488/`, then
`bash scripts/get_data.sh --verify` on the login node.

## Submit

```bash
SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh anvil --dry-run   # show the sbatch command
SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh anvil
squeue -u $USER          # PD = pending, R = running; the job is done when it disappears
```

Smoke test first (about a minute): `N_CITIES=2 EPOCHS=1 SLURM_ACCOUNT=<your-allocation> bash scripts/submit.sh anvil`.
Override any resource for one submission, e.g. `SLURM_TIME=01:00:00 bash scripts/submit.sh anvil`.
Scheduler logs go to `work/slurm/anvil_<jobid>.out` and `.err`.

The `ai` partition holds the H100 nodes. Check the partitions your allocation can use with `sinfo -s` or `mybalance`.

## Check the output

```bash
ls work/anvil/                                          # one folder per run
tail -n 40 work/anvil/<run>/results/benchmarks/nbconvert_stderr.txt
cat work/anvil/<run>/results/benchmarks/run_metadata.json
```

`work/` is ignored by Git, so a run leaves `git status` clean. To keep a run as evidence,
see [CONTRIBUTING.md](../../../CONTRIBUTING.md#archiving-a-run).
