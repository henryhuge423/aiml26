# Disc-quality experiment execution and verification

English | [中文](disc-experiment-runbook.md) · November 22, 2026

This round is complete. The [completed report](../progress/2026-11-22/README.en.md) and [run directory guide](../../runs/disc_quality_20261122/README.en.md) explain failed geometry acceptance, no ranking benefit, and the decision against disease retraining.

## Recompute published numbers from a Git checkout

Git includes reports, the frozen protocol, and the scores, measurements, and bootstrap weights required for numerical verification. These checks read records without loading original photographs or model checkpoints. The project Python environment needs PyTorch, NumPy, pandas, SciPy, scikit-learn, Pillow, and OpenCV. Run from the project root:

```powershell
Get-Content runs/disc_quality_20261122/completion/pipeline_status.json
tools/training_python.cmd -m pytest -q tests/test_disc_quality_20261122.py tests/test_review_policy.py
tools/training_python.cmd tools/verify_disc_completion_20261122.py
```

Verification recomputes 229 geometry observations, 1,540 measurement rows, 729 defocus pairs, original-score agreement, mask dose, 78-slot capacity, and primary paired intervals. It is read-only by default and preserves archived reports and records.

## Execution order used in this round

The entries below document training and analysis. Re-execution needs original photographs, official labels, historical association audits, and archived disease checkpoints. Use the read-only commands above for routine verification. Changed data, configuration, or rules require a new experiment directory and protocol.

| Stage | Project Python script |
|---|---|
| Freeze and initial label audit | `tools/audit_justraigs_disc_20261122.py --freeze` |
| Locator data preparation | `tools/prepare_disc_locator_20261122.py` |
| Locator training | `tools/train_disc_locator_20261122.py --smoke`, then omit `--smoke`; interrupted runs use `--resume` |
| Independent Test acquisition and association audit | `tools/prepare_disc_geometry_20261122.py` |
| Confirmed same-photo label join | `tools/join_justraigs_verified_20261122.py` |
| Geometry and regional measurements | `tools/measure_disc_quality_20261122.py` |
| Local defocus | `tools/stress_disc_20261122.py --smoke`, then omit `--smoke` after original-score reproduction passes |
| Matched, feature, and ranking analysis | `tools/analyze_disc_quality_20261122.py` |

All stages accept `--config configs/disc_quality_20261122/protocol.json` and write under `runs/disc_quality_20261122/`. `completion/` contains subsequent completed results; the root retains initial training inputs and audits. Inference preserves archived CPU normalization, contiguous NCHW layout, and batch membership. All six models exactly reproduced 16 original anchors each.

## Reports and historical records

`tools/report_disc_startup_20261122.py` and `tools/report_disc_results_20261122.py` build reports from saved results. Figure/PDF tooling additionally needs Matplotlib, PyMuPDF, Pandoc, XeLaTeX, and the host fonts. Build products go to `.build/`; final Markdown, PDF, LaTeX, and figures remain in the dated progress folder. Routine verification does not rebuild historical reports.

Configurations, manifests, checkpoints, and output paths are preserved. Download caches, source photographs, segmentation masks, weights, and blinded-reader images remain local. Published per-image records contain public research-image identifiers and derived numbers.
