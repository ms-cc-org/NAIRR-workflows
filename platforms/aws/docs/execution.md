# AWS execution

## Prerequisites

- An EC2 GPU instance: `g4dn.xlarge` (NVIDIA T4), the type the archived runs used
- A Deep Learning AMI or Ubuntu with the NVIDIA driver; `nvidia-smi` must work
- Settings are in [`platforms/aws/platform.env`](../platform.env)

## Clone

```bash
mkdir -p ~/repos && cd ~/repos
git clone https://github.com/ms-cc-org/NAIRR-workflows.git
cd NAIRR-workflows
bash scripts/preflight.sh aws
```

## Environment

Install [Miniforge](https://github.com/conda-forge/miniforge) if `conda` is not available, then:

```bash
cd ~/repos/NAIRR-workflows
conda env create -f environment.yml
```

This creates `nairr-forecast`. The scripts activate it for you.

## Dataset

```bash
bash scripts/get_data.sh          # all 210 cities, ~305 MB, checksums verified
```

If the instance has no internet access, run `get_data.sh` on your laptop and copy the folder:
`rsync -avP 7890488/ ubuntu@<PUBLIC_IP>:~/repos/NAIRR-workflows/7890488/`, then
`bash scripts/get_data.sh --verify` on the instance.

## Run

```bash
bash scripts/run_forecast.sh aws
```

Smoke test first (about a minute): `N_CITIES=2 EPOCHS=1 bash scripts/run_forecast.sh aws`.
The script also records the availability zone and instance type from the EC2 metadata
service in `results/system/aws_instance.txt`. Stop the instance afterwards: it is billed
per second while running.

## Check the output

```bash
ls work/aws/                                          # one folder per run
tail -n 40 work/aws/<run>/results/benchmarks/nbconvert_stderr.txt
cat work/aws/<run>/results/benchmarks/run_metadata.json
```

`work/` is ignored by Git, so a run leaves `git status` clean. To keep a run as evidence,
see [CONTRIBUTING.md](../../../CONTRIBUTING.md#archiving-a-run).
