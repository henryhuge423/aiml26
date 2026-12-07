# Model resources

English | [中文](README.md) · Updated December 7, 2026

## Current local workbench and portable ONNX release

The current local workbench (`app/capture_inference.py`) defaults to the eight-artifact configuration [configs/robust_workbench_20261203/app-models.json](../configs/robust_workbench_20261203/app-models.json):

- **Stage 1 capture artifacts (5 files):** optic-disc segmenter (`locator`), defect classifier (`defects`), whole-image quality student (`quality`), regional detail-gain predictor (`actions`), and real-pair capture ranker (`ranker`).
- **Stage 2 robust screening artifacts (3 files):** `Robust-B0` (`disease`, selected at +600 / 1,200 paired-degradation updates), `Robust-ResGlobal-320` (`resglobal`, selected at update 1,000 / 1,000, $\alpha_{\max}=2.5$), and `Robust-ResDisc-2.0x` (`resdisc`, selected at update 1,000 / 1,000, $\alpha_{\max}=2.5$).
- **Frozen operating point & 10% triage cutoffs:** $\tau_{95}=0.735071$ (calibrated at 95% specificity on the 2,046-image multi-source validation set), supporting `borderline_negative` and `gray_zone_uncertainty` specialist triage.

Pre-exported CPU ONNX weights bundled with the bilingual workbench are distributed on the GitHub Release [`demo-2026-12-06`](https://github.com/henryhuge423/aiml26/releases/tag/demo-2026-12-06) (Windows x64, Linux x64, Apple Silicon macOS, and standalone Python ZIP, verified with `SHA256SUMS.txt`). The static sample replay (`site/index.html`) runs independently with embedded outputs.

### Run the workbench from source

Use Python 3.11 or 3.12 from the repository root. Place the eight PyTorch/joblib files at the paths and SHA-256 hashes listed in `configs/robust_workbench_20261203/app-models.json` (verified automatically by `app/capture_inference.py` before loading):

```bash
python -m pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python -m uvicorn app.server:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/capture` to test built-in samples or upload research-approved retinal photographs. Photos and sessions stay locally under `runs/capture_app_local/`. Screening scores are for research, not clinical diagnosis.

### Build ONNX demo and PyTorch model archives

- **Portable / standalone ONNX demo bundles (current 8-artifact robust config):** Run `python tools/package_demo.py` (uses `tools/export_demo_inference.py` and writes to `.build/eye-sentinel-slim/`), or `python tools/package_portable_demo.py` to add bundled CPython and wheels. See [tools/demo_bundle/PORTABLE.md](../tools/demo_bundle/PORTABLE.md).
- **Separate PyTorch archives (earlier Dec 1 workbench + Dec 2 robust research):** `python tools/package_model_release.py` writes two SHA-256 verified ZIPs under `.build/model-release-20261203/`:
  - `eye-sentinel-workbench-20261203.zip`: the six files for the earlier [configs/active_capture_20261201/app-models.json](../configs/active_capture_20261201/app-models.json) (AIROGS-light-v2 validation threshold `0.599103`).
  - `eye-sentinel-robust-research-20261203.zip`: `Robust-B0`, `Robust-ResGlobal-320`, and `Robust-ResDisc-2.0x` with training summaries and the December 2 [six-benchmark audit](../docs/progress/2026-12-02/robust-stage2-audit/robust-audit.en.md).

Confirm redistribution terms before external publication of derived weights. See [AIROGS training-data terms](https://airogs.grand-challenge.org/data-and-challenge/) and [data provenance](../data/README.en.md).

## Earlier model preparation

The project uses EfficientNet-B0 disease classifiers, a ResNet-50 comparator, and an EfficientNet-B0 quality student. The quality teacher uses the author's FTHNet implementation and weights. `checkpoints/` holds initialization and teacher files; `third_party/` holds upstream code. Trained weights reside in their corresponding `runs/` directories.

Full SHA-256 hashes of initialization, teacher, and trained weights are recorded in configuration fingerprints and run artifacts. Weights stay local; Git and code submission archives share implementations, configurations, and verified numerical summaries. See the [training runbook](../docs/operations/training-runbook.en.md), [robust Stage-2 runbook](../docs/operations/robust-stage2-runbook.en.md), and [historical preparation record](../docs/historical/2026-11-09/model-preparation.md).
