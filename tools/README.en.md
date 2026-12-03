# Tool entry points

English | [中文](README.md) · [Project directory guide](../docs/DIRECTORY.en.md)

Scripts retain dated filenames and original locations to preserve training fingerprints and historical references. Shared computations live in [training/](../training/README.en.md); this directory handles acquisition, execution, analysis, and delivery. Run commands from the repository root.

## Current disc-quality experiment

See the [execution and read-only verification guide](../docs/operations/disc-experiment-runbook.en.md) for commands and data requirements.

| Purpose | Entry point |
|---|---|
| Source metadata and selective ZIP reads | `probe_disc_sources_20261122.py`, `disc_source_io_20261122.py` |
| Freeze and label audit | `audit_justraigs_disc_20261122.py`, `join_justraigs_verified_20261122.py` |
| Locator training | `prepare_disc_locator_20261122.py`, `train_disc_locator_20261122.py` |
| Independent geometry and regional measurement | `prepare_disc_geometry_20261122.py`, `measure_disc_quality_20261122.py` |
| Defocus inference and final analysis | `stress_disc_20261122.py`, `analyze_disc_quality_20261122.py` |
| Training and complete numerical verification | `verify_disc_training_20261122.py`, `verify_disc_completion_20261122.py` |
| Report building | `report_disc_startup_20261122.py`, `report_disc_results_20261122.py` |

Complete numerical verification is read-only by default. Training checks require local images and checkpoints; numerical checks use the published derived records. Report building is separate, and routine verification does not rebuild historical main reports.

## Other experiments

Task-value and sequential acquisition: `run_task_capture_20261201.py` prepares states, trains candidates and three-seed policies, and evaluates matched and sequential budgets. `verify_task_capture_20261201.py` recomputes primary outcomes; `report_task_capture_20261201.py` builds bilingual reports and page previews. See the [runbook](../docs/operations/task-capture-runbook.en.md).

| Experiment | Main entry points and reports |
|---|---|
| November 21 matched architectures and review | `run_research_followup_20261121.py`, `analyze_research_followup_20261121.py`, `prepare_disc_review_20261121.py` · [Reports](../docs/progress/2026-11-21/README.en.md) |
| November 18 same-eye calibration and backbones | `run_calibrated_defocus_20261118.py`, `evaluate_calibrated_defocus_20261118.py`, `analyze_matched_backbones_20261118.py` · [Progress index](../docs/progress/README.en.md) |
| November 15 six conditions and three seeds | `start_followup_experiments_20261115.ps1`, `run_followup_experiments_20261115.py`, `evaluate_followup_20261115.py` · [Completed analysis](../docs/progress/2026-11-15/completed-experiments/README.en.md) |
| November 13 data expansion | `freeze_expansion_training_20261113.py`, `start_expansion_experiments_20261113.ps1`, `evaluate_expansion_20261113.py` · [Reports](../docs/progress/2026-11-13/README.en.md) |

`training_python.cmd` uses the local `.envs/training` environment. `push_github.ps1` pushes to the project repository using local credentials; `-Direct` temporarily bypasses Git proxy settings without changing global configuration.
