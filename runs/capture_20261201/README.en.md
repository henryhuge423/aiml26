# December 1, 2026: retake and optic-disc capture

[中文](README.md) · [English report](../../docs/progress/2026-12-01/capture-workflow.en.md) · [PDF](../../docs/progress/2026-12-01/capture-workflow.en.pdf)

Disc segmentation used 414 training and 103 held-out images. Injected-defect identification used 2,070 training and 515 evaluation crops. All 30 segmentation epochs and 1,560 updates completed; epoch 29 was selected. Qualified crops reached 221/229 in repeated geometric development evaluation. The local-measure increment in historical misses captured was −1.33 images. The frontend and API connect local checkpoints.

| File | Contents |
|---|---|
| [Training summary](segmentation/run_summary.json) | Thirty-epoch curve, selected versus final epoch, checkpoint hash. |
| [Frozen inputs](protocol-binding.json) | Protocol, training manifest, grouped split and training-source hashes. |
| [Geometry summary](geometry-summary.json) and [per-image rows](geometry-rows.csv) | 229 historical geometric images and camera strata. |
| [Injected-defect results](defect-summary.json) | Synthetic classes, 515 evaluation crops and confusion matrix. |
| [Risk summary](risk-summary.json) and [per-seed results](risk-by-seed.csv) | 767 fitting images, 773 development images, 78 review slots. |
| [Real-pair summary](pairs-summary.json) and [per-pair results](real-pair-selection.csv) | 78 same-eye pairs, whole-image fallback and suggestion counts. |
| [Reader status](reader-summary.json) | Both sheets remain blank; missing observations are preserved. |
| [Inference verification](inference-verification.json) | Scores and CPU timing on eight validation and four paired images. |
| [Browser verification](browser-verification.json) | First capture, retake, confirmation, finish, reload and export. |

Local `segmentation/best.pt`, `segmentation/last.pt`, `defect_classifier.joblib`, `training-split.csv`, `disc-features.csv` and `training-sources/` are excluded from Git. Source snapshots match `protocol-binding.json`. Application records are stored separately under `runs/capture_app_local/`. Browser all-Y ratings are UI fixtures, not expert observations.

See the [runbook](../../docs/operations/capture-runbook.en.md) for recalculation and application startup. Protected disease-test inference remains zero.
