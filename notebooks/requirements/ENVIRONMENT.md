# Google Colab environment snapshot

Recorded on 20 December 2026 from the supplied installation and GPU logs. This is the publication environment, not evidence of the original experimental environment.

| Component | Recorded value |
|---|---|
| Python | 3.13.18 |
| GPU | NVIDIA Tesla T4 (15360 MiB) |
| NVIDIA driver | 580.82.07 |
| CUDA version reported by nvidia-smi | 13.0 |
| BERTopic | 0.17.4, commit `9036123c97aaa9a6cc4bec4a6db1a7caf9209df6` |
| RAPIDS / cuML / cuDF | 26.06 / 26.6.0 / 26.6.0 |
| RAPIDS installer revision | `4d3abbf33782f2115ce873cc23a3de1be321c748` |
| CuPy | 14.0.1 |
| Gensim | 4.4.0 |
| PyTorch | 2.14.1+cu130 |
| Sentence Transformers | 5.7.0 |
| Transformers | 5.24.1 |

`topic_modeling-colab-lock.txt` is the supplied pip freeze snapshot, preserved unchanged for reference. It contains Colab-specific packages and local file URLs and is not a portable installation lockfile. The notebook uses the RAPIDS Colab helper without pinning its revision to accommodate changing runtimes. `topic_modeling.txt` records the additional notebook packages, not the entire environment. The visualizer has its own independent Docker environment.
