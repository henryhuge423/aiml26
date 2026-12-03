# Active-acquisition website and automatic experiments

[中文](active-capture-runbook.md) · [Research report](../progress/2026-12-01/active-capture.en.md)

**Class demonstration:** Open [site/index.html](../../site/index.html) directly. Three real same-eye examples, action values, image comparison and experiment data run in the browser. `site/` is the complete static website directory; copy it for presentation or static hosting.

**Upload your own images:** Run `./tools/serve_capture_app.ps1` from the project root and visit <http://127.0.0.1:8000/capture>. The homepage is <http://127.0.0.1:8000>. Two additional captures are allowed by default, with a selectable budget of zero to three. Every image receives automatic quality, action and disease analysis; observations are optional.

The preference score compares same-eye images. Regional bars display standardized local edge variation. Expected action value predicts a change in local SSIM. Real image pairs provide demonstration replay; controlled removal of the corresponding degradation component evaluates action gain.

Sessions and photographs remain under `runs/capture_app_local/`. `configs/active_capture_20261201/app-models.json` binds the preceding locator, quality and disease checkpoints plus the action regressors and real-pair preference calibrator.

Recalculation:

```powershell
tools/training_python.cmd tools/evaluate_active_capture_20261201.py
tools/training_python.cmd tools/evaluate_active_capture_20261201.py --disease
tools/training_python.cmd tools/freeze_active_capture_app_20261201.py
tools/training_python.cmd tools/build_active_website_20261201.py
python tools/verify_active_website_20261201.py
python tools/report_active_capture_20261201.py
```

Training entrypoints are `tools/train_active_capture_20261201.py` and `tools/train_capture_ranker_20261201.py`; see the [run guide](../../runs/active_capture_20261201/README.en.md). Another action-model training run requires a new output directory. Previous reports and artifacts retain their paths.
