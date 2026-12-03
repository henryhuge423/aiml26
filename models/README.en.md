# Model resources

English | [中文](README.md) · Updated December 3, 2026

## Local workbench and research checkpoint archives

The **workbench archive** supplies the six files expected by [the frozen app configuration](../configs/active_capture_20261201/app-models.json): disc locator, defect classifier, disease classifier, quality model, action-gain predictor, and photo ranker. The workbench uses the AIROGS-light-v2 validation threshold of 0.5991034508. The static sample replay runs independently.

The separate **robust research archive** supplies Robust B0, Robust ResGlobal-320 and Robust ResDisc-2.0×, with training summaries and the evaluation thresholds. These checkpoints correspond to the [December 2 robust audit](../docs/progress/2026-12-02/robust-stage2-audit/robust-audit.en.md). The multi-cohort benchmark also requires local datasets, manifests, replay caches, and clean comparison checkpoints. The local upload workbench uses its own frozen model configuration.

### Run the workbench

Use Python 3.11 from the repository root. Extract the workbench ZIP into the repository root, keeping the original paths. Check the archive against `SHA256SUMS.txt` using `Get-FileHash` or `sha256sum`. The app also checks the six artifact hashes before loading them. Use trusted copies of the serialized models.

```powershell
python -m pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r app/requirements.txt numpy==1.26.4 pandas scipy pillow opencv-python-headless==4.11.0.86 scikit-learn==1.6.1 joblib==1.6.0
python -m uvicorn app.server:app --host 127.0.0.1 --port 8000
```

Open [the local workbench](http://127.0.0.1:8000/capture), start a session, and try a research-approved retinal photograph. Photos and sessions are stored in `runs/capture_app_local/`. Screening scores are for research.

### Build candidate release files

On a checkout with the selected checkpoints present, run `python tools/package_model_release.py`. It writes two ZIPs and `SHA256SUMS.txt` under `.build/model-release-20261203/`. Each ZIP includes its source commit, file paths and hashes. These files are local release candidates. For a GitHub release, attach them to a tag compatible with the packaged configuration and model code. Confirm redistribution rights before external publication. [AIROGS training-data terms](https://airogs.grand-challenge.org/data-and-challenge/) and [data provenance](../data/README.en.md).

## Earlier model preparation

The project uses EfficientNet-B0 disease classifiers, a ResNet50 comparator, and an EfficientNet-B0 quality student. The quality teacher uses the author's FTHNet implementation and weights. `checkpoints/` holds initialization and teacher files; `third_party/` holds upstream code. Trained weights reside in their corresponding `runs/` directories.

Earlier disease and quality models completed 20 epochs. This round's four `expanded_20261113` EfficientNet-B0 arms each completed 1,200 updates, retaining validation-selected and budget-end checkpoints. The [latest overview](../docs/progress/2026-11-13/progress-overview.en.md) and [training report](../docs/progress/2026-11-13/training-results/training-results.en.md) identify results and evaluation sets.

Full SHA256 hashes of initialization, teacher, and trained weights are recorded in model registries, configuration fingerprints, and run artifacts. Weights stay local; the repository shares implementations, configurations, and selected results. The [runbook](../docs/operations/training-runbook.en.md) provides environment and usage details. The [historical preparation record](../docs/historical/2026-11-09/model-preparation.md) retains the original model and teacher setup.
