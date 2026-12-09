"""Where is this notebook running? Device, driver and library versions.

Answers issue #1: GPU behaviour depends on the PyTorch CUDA build, the driver
and the hardware, so every run records them in run_metadata.json.
"""

import os
import platform
import subprocess
import sys
from importlib import metadata


def _version(pkg):
    try:
        return metadata.version(pkg)
    except metadata.PackageNotFoundError:
        return None


def _nvidia_smi(*fields):
    try:
        out = subprocess.run(
            ["nvidia-smi", f"--query-gpu={','.join(fields)}", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=20, check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return [dict(zip(fields, (v.strip() for v in line.split(",")))) for line in out.splitlines()]


def _git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                              text=True, timeout=10, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def allocated_cpus():
    """CPUs this process may run on (respects Slurm/cgroup limits on Linux)."""
    try:
        return len(os.sched_getaffinity(0))
    except AttributeError:
        return os.cpu_count()


def environment_report():
    import torch

    cuda = torch.cuda.is_available()
    report = {
        "python": sys.version.split()[0],
        "python_executable": sys.executable,
        "os": platform.platform(),
        "hostname": platform.node(),
        "cpu_model": platform.processor() or platform.machine(),
        "cpus_visible": os.cpu_count(),
        "cpus_allocated": allocated_cpus(),
        "slurm_cpus_per_task": os.getenv("SLURM_CPUS_PER_TASK"),
        "torch_num_threads": torch.get_num_threads(),
        "git_commit": _git_commit(),
        "conda_env": os.getenv("CONDA_DEFAULT_ENV"),
        "libraries": {p: _version(p) for p in
                      ("torch", "numpy", "pandas", "scikit-learn", "joblib", "nbconvert", "ipykernel")},
        "torch_version": torch.__version__,
        "torch_cuda_build": torch.version.cuda,
        "cudnn_version": torch.backends.cudnn.version() if cuda else None,
        "cuda_available": cuda,
        "cudnn_benchmark": torch.backends.cudnn.benchmark,
        "cudnn_deterministic": torch.backends.cudnn.deterministic,
        "tf32_matmul": torch.backends.cuda.matmul.allow_tf32,
        "gpus": None,
    }
    if cuda:
        smi = _nvidia_smi("name", "driver_version", "memory.total") or []
        report["gpus"] = [
            {
                "index": i,
                "name": torch.cuda.get_device_name(i),
                "capability": ".".join(map(str, torch.cuda.get_device_capability(i))),
                "memory_total_mib": torch.cuda.get_device_properties(i).total_memory // 2**20,
                "driver_version": smi[i]["driver_version"] if i < len(smi) else None,
            }
            for i in range(torch.cuda.device_count())
        ]
    return report


def print_report(report):
    libs = report["libraries"]
    print(f"Host:        {report['hostname']}  ({report['os']})")
    print(f"Python:      {report['python']}  {report['python_executable']}")
    print(f"CPUs:        {report['cpus_allocated']} allocated / {report['cpus_visible']} visible, "
          f"torch threads {report['torch_num_threads']}")
    print(f"torch:       {report['torch_version']}  CUDA build {report['torch_cuda_build']}  "
          f"cuDNN {report['cudnn_version']}")
    print("Libraries:   " + ", ".join(f"{k} {v}" for k, v in libs.items() if k != "torch"))
    if report["gpus"]:
        for g in report["gpus"]:
            print(f"GPU {g['index']}:       {g['name']}  sm_{g['capability']}  "
                  f"{g['memory_total_mib']} MiB  driver {g['driver_version']}")
    else:
        print("GPU:         none visible to PyTorch (CPU run)")
    print(f"Git commit:  {report['git_commit']}")
