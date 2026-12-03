# Fundus capture application

[中文](capture-runbook.md) · [Current results](../progress/2026-12-01/capture-workflow.en.md)

Run from the project root:

```powershell
tools/training_python.cmd -m pip install -r app/requirements.txt
./tools/serve_capture_app.ps1
```

Open <http://127.0.0.1:8000>. Inference uses the CPU; the first request loads the checkpoints. To change the port, run `./tools/serve_capture_app.ps1 -Port 8001`.

Enter the subject identifier, eye, device and operator, then upload the first photograph. Check framing, focus, exposure and obstruction against the suggestions. One additional same-eye photograph is allowed; record the action actually taken. “查看原图” opens the original image for inspection. Confirm whether the entire disc, superior rim, inferior rim and cup boundary can be assessed. When all four items are Y, the application displays the selected photograph's disease-model call. Otherwise, finishing routes the record to human assessment. A worse retake does not replace a better first photograph. The JSON export retains both photographs' measurements and action records.

These confirmations are operator observations, not reference clinical diagnoses. The injected-defect model supplies suggestions. No universal q cutoff is enabled because transfer across devices is unvalidated. The disease threshold, 0.599103, is the negative-score 95th percentile on 767 AIROGS-light-v2 validation images. Model scores are not population disease probabilities. The application is a research demonstration.

Local records are stored in `runs/capture_app_local/sessions.sqlite3`; lossless PNG files are kept alongside it. Refreshing restores the current browser's record. “新建记录” starts a separate eye or subject and preserves earlier records.

`configs/capture_20261201/app-models.json` binds the four local artifacts by SHA-256. The disease model uses seed 20261115 at update 2,400; whole-image q uses formal_v3's validation-selected best checkpoint; disc segmentation uses this run's epoch 29; defect identification uses this run's gradient boosting classifier. Copy these artifacts when moving the application to another machine. Checkpoints and subject photographs are excluded from Git.

Recalculation and verification:

```powershell
tools/training_python.cmd tools/analyze_capture_20261201.py
tools/training_python.cmd tools/analyze_capture_readers_20261201.py
tools/training_python.cmd tools/verify_capture_inference_20261201.py
tools/training_python.cmd -m pytest tests/test_capture_workflow.py tests/test_retake_policy.py tests/test_disc_quality_20261122.py -q
python tools/verify_capture_browser_20261201.py
python tools/report_capture_20261201.py
```

Browser verification requires Playwright and Chromium in the default Python environment. Its all-Y confirmations are UI test fixtures, kept separate from the blinded reader sheets and research outcomes. Reader analysis uses the two existing 156-image sheets and preserves blanks as missing. Expert ratings have not yet been received.

Use a new `run_dir` in a new protocol before running `tools/train_capture_models_20261201.py` for another experiment. Existing checkpoints are protected against overwrite. The three training-source snapshots are stored under the run's `training-sources/`; its `capture_quality.py` predates the later selection-policy change, while feature extraction is unchanged. Input and source hashes are recorded in `protocol-binding.json`.
