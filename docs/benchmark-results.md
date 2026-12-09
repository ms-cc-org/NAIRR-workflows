# **NAIRR Forecasting Benchmark**

One PyTorch forecasting notebook runs on CPU baseline and four GPU systems. How each number is measured: [benchmark-method.md](benchmark-method.md).

JetStream2 16 vCPU \| AWS T4 \| Bridges-2 V100 \| Delta A100 \| Anvil H100

## **Generated summary**

Built by `python scripts/build_comparison.py` from the run folders listed in `docs/benchmark_runs.csv`; do not edit by hand. Every speedup divides by the JetStream2 baseline run named in the last column. The same data, with more columns, is in [benchmark_comparison.csv](benchmark_comparison.csv).

<!-- BEGIN GENERATED TABLE -->
| Platform | n | Epochs / batch / workers | Time per epoch, s (mean ± sd across runs) | Epoch-to-epoch sd, s | Throughput, samples/s | Speedup vs CPU | Charge per run | Price source | Baseline run |
| :-- | --: | :-- | --: | --: | --: | --: | --: | :-- | :-- |
| **JetStream2** AMD EPYC Milan, 16 vCPU (CPU only) | 1 | 25 / 4096 / 8 | 155.01 | 1.38 | 12,636 | 1.0x | 17.329 SU | JetStream2 CPU flavors charge 1 SU per vCPU-hour; m3.large = 16 vCPU (docs.jetstream-cloud.org/general/instance-flavors/), recorded 2026-12-01, not re-verified | `runs/jetstream2/2026-03-04` |
| **AWS** NVIDIA Tesla T4 16 GB (g4dn.xlarge, 4 vCPU) | 1 | 50 / 8192 / 8 | 12.61 | 0.17 | 172,109 | 13.6x | $0.095 | AWS on-demand Linux, us-east-2, g4dn.xlarge $0.526/h (doit.com/compute/spot/us-east-2/g4dn.xlarge), checked 2026-12-01 | `runs/jetstream2/2026-03-04` |
| **Bridges2** NVIDIA V100-SXM2 32 GB | 1 | 50 / 8192 / 5 | 8.16 | 0.23 | 304,031 | 24.1x | 0.120 GPU-h | Charged in GPU-hours against the ACCESS/NAIRR allocation (1 GPU x wall hours); rate is a unit convention, recorded 2026-12-01 | `runs/jetstream2/2026-03-04` |
| **Delta** NVIDIA A100-SXM4 40 GB | 1 | 50 / 8192 / 8 | 4.82 | 0.26 | 503,688 | 39.9x | 0.074 GPU-h | Charged in GPU-hours against the ACCESS/NAIRR allocation (1 GPU x wall hours); rate is a unit convention, recorded 2026-12-01 | `runs/jetstream2/2026-03-04` |
| **Anvil** NVIDIA H100 80 GB HBM3 | 1 | 50 / 8192 / 8 | 4.78 | 0.37 | 481,976 | 38.1x | 0.072 GPU-h | Charged in GPU-hours against the ACCESS/NAIRR allocation (1 GPU x wall hours); rate is a unit convention, recorded 2026-12-01 | `runs/jetstream2/2026-03-04` |

n = number of run folders averaged (docs/benchmark_runs.csv). With n = 1 there is no across-run spread yet; the epoch-to-epoch sd is the spread within that run.
<!-- END GENERATED TABLE -->

**Known limits of these numbers** (see [benchmark-method.md](benchmark-method.md#known-deviations-in-the-2026-03-04-runs)):

* n = 1 on every platform, so there is no across-run spread yet.
* JetStream2 ran 25 epochs at batch 4096; the GPU runs ran 50 epochs at batch 8192. Speedups compare throughput, not identical jobs.
* Each platform trained on a different set of 25 cities (2.0–2.5 M rows), because the notebook took files in file-system order. Fixed for new runs.
* Bridges-2 ran with 5 data-loader workers (its GPU-shared CPU cap); the others used 8.

## **Comparisons to CPU baselines** 

### **Throughput: Relative to JetStream2 CPU**

| Platform | CPU/GPU | Relative Training throughput |
| :---: | :---: | :---: |
| JetStream2 | CPU | x1.0 |
| AWS | GPU \- T4 | x13.6 |
| Bridges-2 | GPU \- V100 | x24.1 |
| Delta | GPU \- A100 | x39.9 |
| Anvil | GPU \- H100 | x38.1 |

Speedup \= training samples per second / CPU samples per second of `runs/jetstream2/2026-03-04`. Throughput is used because each platform trained on a slightly different number of rows.

### **Average GPU Utilization (Training)**

| Platform | GPU | Avg GPU Util |
| :---: | :---: | :---: |
| AWS | T4 | 90% |
| Bridges-2 | V100 | 62% |
| Delta | A100 | 51% |
| Anvil | H100 | 31% |

Utilization falls as the GPU gets faster. On H100 the CPU-side data loader can’t keep the GPU fed.

### **Few things \- numbers support**

* Moving to GPU is best win  
  * The entry level T4 cuts 2.5 hr CPU training to 11 mins. Next each GPU switch saves minutes, not hours.  
* Delta (A100) and Anvil (H100) are tied  
  * The A100 and H100 differ by 4.5% in throughput.   
* The fastest GPUs wait on the data loader  
  * The H100 was busy only 31% of the time. If used, batched indexing or more loaders would let it pull ahead of A100.  
* Cost per run is negligible everywhere  
  * For AWS, the cost was under \$0.10 and for NAIRR systems, under 0.15 GPU hours. 

### **Workload Comparison**

Projected from each platform’s measured throughput for the same job: 50 epochs over 2.4 million training rows.

| Platform | Throughput (samples/s) | Time/epoch (s) | 50-epoch training (min) | Speedup vs CPU | Speedup vs T4 |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **JetStream2** 16 vCPU | 12,636 | 182.0 | 151.7 | 1.0x | 0.07x |
| **AWS** NVIDIA T4 16 GB | 172,109 | 13.4 | 11.1 | 13.6x | 1.0x |
| **Bridges2** NVIDIA V100 32 GB | 304,031 | 7.6 | 6.3 | 24.1x | 1.8x |
| **Delta** NVIDIA A100 40 GB | 503,688 | 4.6 | 3.8 | 39.9x | 2.9x |
| **Anvil** NVIDIA H100 80 GB | 481,976 | 4.8 | 4.0 | 38.1x | 2.8x |

### **Measured results, as per run**

Each platform’s final run values. All runs used the same model: a 7.4 M parameter MLP (width 1024, depth 8, 37 features, seed 42). 

| Platform | Epochs | Batch | Train rows | Avg time / epochs (s) | Training (min) | Notebook wall clock (min) | Peak GPU memory (MIB) | GPU Utilization |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| **JetStream2** CPU | 25 | 4096 | 1,958,581 | 155.01 | 64.59 | 64.98 | \- | \- |
| **AWS** T4 | 50 | 8192 | 2,169,453 | 12.61 | 10.51 | 10.86 | 1,655 | 90% |
| **Bridges2** V100 | 50 | 8192 | 2,477,703 | 8.16 | 6.8 | 7.21 | 1,902 | 62% |
| **Delta** A100 | 50 | 8192 | 2,420,843 | 4.82 | 4.02 | 4.45 | 2,009 | 51% |
| **Anvil** H100 | 50 | 8192 | 2,292,375 | 4.78 | 3.99 | 4.3 | 2,703 | 31% |

GPU Utilization is the mean of nvidia-smi samples, where the utilization is above 5%.

### **Cost and Allocation usage**

Charge per run = nbconvert wall-clock hours x rate. AWS bills in dollars; the archived runs ran on g4dn.xlarge (`results/system/aws_instance.txt`), so earlier versions of this page that used the g4dn.2xlarge price (\$0.752/h, \$0.14 per run) overstated the cost. NAIRR systems charge in GPU hours against a NAIRR or ACCESS allocation, and JetStream2 charges SUs.

| Platform | Charged as  | Per run |
| :---: | :---: | :---: |
| **JetStream2** CPU, 16 vCPU instance (1 SU per vCPU-hour) | SU | 17.3 SU |
| **AWS** g4dn.xlarge, \$0.526/h (us-east-2 on-demand, checked 2026-12-01) | USD | \$0.10 |
| **Bridges2** V100 | GPU-hours | 0.12 |
| **Delta** A100 | GPU-hours | 0.07 |
| **Anvil** H100 | GPU-hours | 0.07 |
