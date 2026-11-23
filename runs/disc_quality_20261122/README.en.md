# Disc-quality and JustRAIGS run records

English | [中文](README.md) · [All runs](../README.en.md)

All stages are complete. Geometry, ranking benefit, and mechanism criteria failed; the frozen approach does not advance to disease retraining or independent disease testing.

| Location | Contents |
|---|---|
| `protocol-binding.json` | SHA-256 and freeze time for the [protocol](../../configs/disc_quality_20261122/protocol.json). |
| `baseline_<seed>_val.csv`, `baseline_<seed>_boundary.csv` | Update-2,400 validation/development scores for three seeds and both architectures, q_eyeq, and reference metadata. |
| `locator/run_summary.json` | Completion of 20 epochs and 340 updates on 517 locator-training images; epoch 20 is frozen. |
| `justraigs_audit.json`, `locator-data-audit.json`, `training-verification.json` | Label, training-data, and coordinate checks belonging to the initial snapshot. |
| `completion/summary.json`, `completion/pipeline_status.json` | Completed analysis and decisions, with no pending jobs. |
| `completion/disc_features.csv` | All 1,540 regional measurements, including failures. |
| `completion/stress_predictions.csv`, `completion/stress_region_metrics.csv` | Six-checkpoint defocus scores and actual sharpness dose for 729 eligible images. |
| `completion/ranking_scores.csv`, `completion/ranking_by_seed.csv` | Image-level risks and fixed-capacity statistics for six schemes on 773 development images. |
| `completion/paired_bootstrap_weights.npz` | The 2,000 association-group bootstrap weights shared by ranking schemes. |
| `completion/matched_cases.json`, `completion/feature_strata.csv` | Estimates for 26 photograph pairs and descriptive JustRAIGS features. |
| `completion/numerical-verification.json` | Recomputed denominators, capacity, and primary intervals. |

The root JustRAIGS audit records zero matches from the initial filename-only join. `completion/justraigs_audit.json` records eight matches recovered through confirmed same-photo evidence. Both retain the facts from their respective stages.

[Bilingual completed report](../../docs/progress/2026-11-22/README.en.md) · [Read-only recomputation](../../docs/operations/disc-experiment-runbook.en.md). Original photographs, the official CSV, localization masks, checkpoints, and downloaded byte blocks remain local and are not tracked in Git.
