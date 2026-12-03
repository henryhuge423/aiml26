# Cross-source replay with partial retake improvement

[中文](README.md) · [Research report](../../docs/progress/2026-12-02/partial-acquisition.en.md)

Policy fitting uses 1,882 images from seven sources, and evaluation uses 6,217 images from 18 sources. Each evaluation image is replayed under CoFe and CoFe with an additional ArcNet cataract-like component. The primary comparison is two-step task value versus local detail value at approximately 0.6 retakes per image within each source. The original reference sets the crop location and field of view.

Run these commands from the project root with the prepared cache.

```powershell
tools/training_python.cmd tools/train_publication_value_20261201.py
tools/training_python.cmd tools/evaluate_publication_acquisition_20261202.py
tools/training_python.cmd tools/verify_publication_acquisition_20261202.py
python tools/plot_publication_acquisition_20261202.py
```

Training uses CUDA. Plotting uses the report environment with Matplotlib and pandas. To rebuild the cache, run `tools/prepare_publication_cohort_20261201.py` followed by `tools/cache_publication_acquisition_20261201.py`. Images, full caches, weights, and image-level decisions are retained locally.

[Cohort summary](cohort-summary.json) · [Full training](training-summary.json) · [Checkpoint selection](selection-summary.json) · [Source and budget results](source-budget.csv) · [Paired comparisons](evaluation-summary.json) · [Input binding](evaluation-binding.json) · [Verification](verification.json)
