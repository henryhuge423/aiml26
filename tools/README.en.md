# Tool entry points

English | [中文](README.md) · [Project directory guide](../docs/DIRECTORY.en.md) · [AI agent handoff](../HANDOFF.md)

Scripts retain dated filenames and original locations to preserve training fingerprints and historical references. Shared computations live in [training/](../training/README.en.md); this directory provides CLI entry points for data preparation, training, evaluation, verification, report generation, and demo packaging. Run commands from the repository root.

## Push the manuscript to Overleaf

Commit LaTeX and figure changes in `docs/final-report/overleaf`, then run the commands below from `team_project`. The script reads the local `.secrets/overleaf.token` and pushes `main` to [GlauCoDoc – Group 11 Final Report](https://www.overleaf.com/project/6b1ba6d693403a8d083172d1) using Git. If the remote has concurrent changes, pull and review them before retrying.

```powershell
.\tools\push_overleaf.ps1 -DryRun  # Check authentication and whether Git can push
.\tools\push_overleaf.ps1          # Push committed changes
```

## Finalized three-stage workflow (December 1–6, 2026)

| Component | Main entry points | Runbook |
|---|---|---|
| **Stage 2: paired-degradation robust models, 6-benchmark audit & 10% triage** | `train_robust_backbone_20261202.py`, `train_robust_certifiable_20261202.py`, `evaluate_robust_certifiable_20261202.py`, `evaluate_human_review_triage_20261202.py`, `build_robust_audit_report_20261202.py` | [Robust Stage-2 runbook](../docs/operations/robust-stage2-runbook.en.md) |
| **Stage 2: clean certifiable bounded residual & 320 px equivalence** | `train_certifiable_resdisc_20261202.py`, `evaluate_certifiable_resdisc_20261202.py`, `evaluate_unified_pipeline_20261202.py`, `build_certifiable_report_20261202.py` | [Certifiable ResDisc runbook](../docs/operations/certifiable-resdisc-runbook.en.md) |
| **Stage 1: task-directed active capture (54 heads, 770-image AIROGS test)** | `run_task_capture_20261201.py`, `evaluate_task_capture_test_20261201.py`, `verify_task_capture_20261201.py`, `verify_task_capture_test_20261201.py`, `report_task_capture_20261201.py` | [Task capture runbook](../docs/operations/task-capture-runbook.en.md) |
| **Stage 1: cross-source partial retake (6,217 images, 18 sources) & multi-view fusion** | `prepare_publication_cohort_20261201.py`, `cache_publication_acquisition_20261201.py`, `train_publication_value_20261201.py`, `evaluate_publication_acquisition_20261202.py`, `verify_publication_acquisition_20261202.py`, `run_multiview_research_20261202.py`, `train_cost_sensitive_acquisition_20261202.py` | [Multi-view acquisition runbook](../docs/operations/multiview-acquisition-runbook.en.md) |
| **Native ROI & dual-budget ablations** | `prepare_native_roi_20261202.py`, `train_native_roi_20261202.py`, `run_canonical_roi_20261202.py`, `run_sparse_native_inference_20261202.py`, `verify_native_roi_20261202.py`, `run_joint_evidence_20261202.py` | [Native ROI runbook](../docs/operations/native-roi-runbook.en.md) |
| **Local workbench, static replay & portable ONNX packaging** | `serve_capture_app.ps1`, `train_capture_models_20261201.py`, `train_active_capture_20261201.py`, `train_capture_ranker_20261201.py`, `build_active_website_20261201.py`, `export_demo_inference.py`, `package_demo.py`, `package_portable_demo.py`, `package_model_release.py`, `verify_workbench_redesign.py`, `verify_workbench_viewport.py` | [Active capture runbook](../docs/operations/active-capture-runbook.en.md) · [Portable demo guide](demo_bundle/PORTABLE.md) |
| **Code submission ZIP packaging** | `package_code_submission.py` | [AI agent handoff](../HANDOFF.md) |

## Earlier experiments (November 11–30, 2026)

| Experiment | Main entry points | Reports & runbooks |
|---|---|---|
| **Nov 22–30 disc quality & JustRAIGS** | `probe_disc_sources_20261122.py`, `audit_justraigs_disc_20261122.py`, `prepare_disc_locator_20261122.py`, `train_disc_locator_20261122.py`, `measure_disc_quality_20261122.py`, `stress_disc_20261122.py`, `analyze_disc_quality_20261122.py`, `verify_disc_completion_20261122.py`, `analyze_disc_actions_20261130.py` | [Disc experiment runbook](../docs/operations/disc-experiment-runbook.en.md) |
| **Nov 21 matched architectures & review** | `run_research_followup_20261121.py`, `analyze_research_followup_20261121.py`, `prepare_disc_review_20261121.py`, `verify_research_delivery_20261121.py` | [Nov 21 reports](../docs/progress/2026-11-21/README.en.md) |
| **Nov 18 same-eye calibration & backbones** | `run_calibrated_defocus_20261118.py`, `evaluate_calibrated_defocus_20261118.py`, `analyze_matched_backbones_20261118.py`, `audit_gray_zone_20261118.py` | [Progress index](../docs/progress/README.en.md) |
| **Nov 15 six conditions & three seeds** | `start_followup_experiments_20261115.ps1`, `run_followup_experiments_20261115.py`, `evaluate_followup_20261115.py`, `analyze_completed_followup_20261115.py`, `verify_completed_followup_20261115.py` | [Training runbook](../docs/operations/training-runbook.en.md) |
| **Nov 13 data expansion & overlap audits** | `audit_*_overlap_20261113.py`, `freeze_expansion_training_20261113.py`, `start_expansion_experiments_20261113.ps1`, `evaluate_expansion_20261113.py`, `verify_expansion_delivery_20261113.py` | [Nov 13 reports](../docs/progress/2026-11-13/README.en.md) |

Read-only verification scripts (`verify_*.py`) recompute primary metrics from saved derived records without overwriting reports. `training_python.cmd` invokes a local `.envs/training` Windows Python environment when present; on other systems, invoke `python` directly from an environment installed with `requirements.txt`.
