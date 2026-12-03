# Active image acquisition · December 1, 2026

[中文](README.md) · [Research report](../../docs/progress/2026-12-01/active-capture.en.md) · [PDF](../../docs/progress/2026-12-01/active-capture.en.pdf) · [Website](../../site/index.html)

Six regional-detail and action-gain regressors used 4,968 scenarios from 414 training images and 1,236 scenarios from 103 held-out images. With exactly 742 adjustments, gain selection recovered 5.82 more detail points than defect-type selection. Local-degradation replay on 773 AIROGS development images reduced first-capture total errors from 222 to 164 using 464 adjustments.

| File | Contents |
|---|---|
| [training-summary.json](training-summary.json) | Six targets, fixed 150 iterations, scenario counts and prediction error. |
| [protocol-binding.json](protocol-binding.json) | Input and source hashes; local training-sources preserves the original code. |
| [equal-budget-summary.json](equal-budget-summary.json) · [CSV](equal-budget.csv) | Equal-capacity comparisons at 371, 742 and 1,113 adjustments, with paired intervals. |
| [disease-summary.json](disease-summary.json) | 773 AIROGS development images, fixed disease model and 464 adjustments. |
| [ranker-summary.json](ranker-summary.json) | Sixty calibration pairs, 60 Real Fundus replay pairs and 18 HRF replay pairs. |
| [real-pair-summary.json](real-pair-summary.json) | Exploration with the synthetic-detail regressor alone; website preference uses real-pair calibration. |
| [browser-verification.json](browser-verification.json) | Portable/served pages, three uploads, automatic screening and export. |

Local action-gain and capture-ranker artifacts, training caches and per-image predictions are excluded from Git. JPEG previews and frozen demonstration data are in `site/`. The application connects preceding localization, whole-quality and disease checkpoints to the new models. Observations are optional.

See the [runbook](../../docs/operations/active-capture-runbook.en.md). Further experiments can extend local defect maps, sequential actions and local disease-branch training.
