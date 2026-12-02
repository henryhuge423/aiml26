# Native optic-disc evidence and two resource budgets

[中文](native-roi-runbook.md)

This experiment derives a 320-pixel whole-image thumbnail, an optic-disc crop from the original resolution, and a matching crop from the thumbnail, all from the same photograph. The two crops share one ResNet-50 and one diagnostic fusion function. This isolates the effect of additional pixels and allows local-reader calls and native-image requests to be allocated separately.

The final result is reported in [Thirty-percent reading reproduces all-native classifications](../progress/2026-12-02/native-resolution-request/native-resolution.en.md). Its official run is `runs/native_roi_20261202/canonical_conditioned/`; `refined` and the earlier `conditioned` folder retain exploratory results.

The main experiment uses the completed robust global and local encoder weights and trains its conditional update on a canonical pixel pipeline. Final images, thumbnail crops and actual execution all use `.envs/training` Pillow 13.0 / JPEG 8.0 / Turbo 3.1.3. Image generation must use that environment. Existing encoders are frozen pretrained artifacts; their hashes and original training stages are recorded in run summaries.

```powershell
.\tools\training_python.cmd tools/run_canonical_roi_20261202.py
.\tools\training_python.cmd tools/run_sparse_native_inference_20261202.py --mode native
.\tools\training_python.cmd tools/run_sparse_native_inference_20261202.py --mode low
.\tools\training_python.cmd tools/verify_canonical_pixels_20261202.py
.\tools\training_python.cmd tools/verify_sparse_native_20261202.py
.\tools\training_python.cmd tools/verify_native_roi_20261202.py --run runs/native_roi_20261202/canonical_conditioned
.\tools\training_python.cmd tools/prepare_native_report_example_20261202.py
python tools/report_sparse_native_20261202.py
```

Report rendering uses default Python only to read generated lossless PNGs. It does not create model inputs from source JPEGs. Actual inference uses contiguous NCHW batches of 32 and the same CUDA mixed precision as the cache.

The final crop spans 1.25 predicted disc diameters, displaying a roughly 256-pixel disc. Full-field localization fallbacks retain the entire image. Their native packets equal the received global image pixel for pixel, so local computation requires no additional upload. The main operating point ranks uncertainty of the initial shared global score and selects approximately 30% local calls, recording actual native packets. The same input-equivalence reuse also applies to the all-read comparison.

The following commands describe the retained encoder-training and exploratory stages.

From the repository root, run these commands in the existing training environment:

```powershell
.\tools\training_python.cmd tools/prepare_native_roi_20261202.py
.\tools\training_python.cmd tools/train_native_roi_20261202.py
.\tools\training_python.cmd tools/cache_native_roi_20261202.py
.\tools\training_python.cmd tools/evaluate_native_roi_20261202.py
.\tools\training_python.cmd tools/evaluate_resolution_budgets_20261202.py
```

Crops are stored under `data/prepared/native_roi_20261202/`; training and evaluation records are under `runs/native_roi_20261202/`. Preparation records the actual source path, hash, dimensions and coordinate mapping. MSHF uses the existing lossless PNG conversions at the original resolution. Localization failures retain a central crop and record the fallback. The fallback size describes the prescribed crop and is not a measured anatomical disc diameter.

The local-reader training pool contains 15,480 photographs from 15 sources. Native and low-resolution crops are sampled with equal probability. The planned run has 4,000 additional optimizer updates; checkpoint selection uses source-mean validation Brier scores averaged across both resolutions on 2,046 photographs. The summary distinguishes the selected update from the final update.

Request values use only thumbnail statistics, whole-image descriptors, predicted geometry and original dimensions. Existing FIQS, EyeQ and FunPiQ quality models supply offline supervision. A linear distilled model predicts their quality information from descriptors already available to the selector. Unrequested native-crop scores and textures are excluded from the selector inputs.

In the two resource experiment, a low-resolution crop costs one local-reader call. A native crop costs one identical reader call and one additional 320×320×3 native-pixel packet. Each raw RGB packet has 307,200 bytes, in addition to the common thumbnail. The primary configuration permits local reads for 60% of photographs and native packets for 30%. Joint allocation, staged value allocation, uncertainty and quality policies share the same capacities and diagnostic fusion.

The existing evaluation photographs have already been explored, so results should be described as retrospective experiments. Per-photo decisions, source results, budget tables and paired intervals are retained in the run directory and support the main report's explanation of additional native information.

Commit code, protocols and summaries to Git; weights, source photographs and large caches remain local. Synchronize through the repository's existing credential script:

```powershell
.\tools\push_github.ps1 -Direct
```

The script authenticates with local `.secrets/github.token` through a temporary askpass file. It does not place the token in the remote URL or committed content.
