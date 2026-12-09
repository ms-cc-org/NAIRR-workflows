# JetStream2 execution (CPU baseline)

JetStream2 is the **CPU baseline**: every speedup in
[benchmark-results.md](../../../docs/benchmark-results.md) divides by the JetStream2 run
`runs/jetstream2/2026-03-04`. Use a CPU instance; settings are in
[`platforms/jetstream2/platform.env`](../platform.env).

## Create the instance (Exosphere)

- Ubuntu image, CPU flavor `m3.large` (16 vCPU, 60 GB), the size the baseline used
- Attach an SSH key and a floating IP, then launch
- `ssh ubuntu@<PUBLIC_IP>`

## Clone

```bash
mkdir -p ~/repos && cd ~/repos
git clone https://github.com/ms-cc-org/NAIRR-workflows.git
cd NAIRR-workflows
bash scripts/preflight.sh jetstream2
```

## Environment

Install [Miniforge](https://github.com/conda-forge/miniforge) if `conda` is not available, then:

```bash
cd ~/repos/NAIRR-workflows
conda env create -f environment-cpu.yml
```

This creates `nairr-forecast-cpu`. The scripts activate it for you.

## Dataset

```bash
bash scripts/get_data.sh          # all 210 cities, ~305 MB, checksums verified
```

If the instance has no internet access, run `get_data.sh` on your laptop and copy the folder:
`rsync -avP 7890488/ ubuntu@<PUBLIC_IP>:~/repos/NAIRR-workflows/7890488/`, then
`bash scripts/get_data.sh --verify` on the instance.

## Run

```bash
bash scripts/run_forecast.sh jetstream2
```

Smoke test first (about a minute): `N_CITIES=2 EPOCHS=1 bash scripts/run_forecast.sh jetstream2`.
A full baseline run takes about 65 minutes; use `tmux` or `nohup` so it survives a
dropped SSH session.

## Check the output

```bash
ls work/jetstream2/                                          # one folder per run
tail -n 40 work/jetstream2/<run>/results/benchmarks/nbconvert_stderr.txt
cat work/jetstream2/<run>/results/benchmarks/run_metadata.json
```

`work/` is ignored by Git, so a run leaves `git status` clean. To keep a run as evidence,
see [CONTRIBUTING.md](../../../CONTRIBUTING.md#archiving-a-run).
