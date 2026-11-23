# Project directory guide

English | [中文](DIRECTORY.md)

The Eye Sentinel repository occupies `team_project/` within the course workspace. Documentation is organized into progress, current operations, research, and historical records. Dataset and training-program paths retain their locations.

| Location | Contents and entry points |
|---|---|
| `README.md`, `README.en.md` | Project goals, latest results, and main entry points. |
| `proposal-1106.pdf` | Current project proposal. |
| `docs/README.md`, `docs/README.en.md` | [Documentation guide](README.en.md). |
| `docs/progress/YYYY-MM-DD/` | Bilingual progress reports, PDFs, LaTeX, figures, and summaries by date. |
| `docs/progress/2026-11-22/` | [Completed disc-quality experiment and initial training snapshot](progress/2026-11-22/README.en.md), with two bilingual report sets and separate evidence/delivery records. |
| `docs/progress/2026-11-21/` | [Matched-architecture and review research](progress/2026-11-21/README.en.md), including summaries, candidate protocols, and the blinded-packet inventory. |
| `docs/progress/2026-11-15/` | [Dated progress index](progress/2026-11-15/README.en.md). `completed-experiments/` holds the 18-run completion analysis, ten bilingual figures, and full statistics; the date root retains the earlier quality-analysis snapshot. |
| `docs/progress/2026-11-13/` | [Combined dataset and degradation experiment materials](progress/2026-11-13/README.en.md), with `data-review/`, `training-results/`, and `experimental-analysis/`. |
| `docs/operations/` | Current runbook, readiness checks, protocol, and next steps in both languages. |
| `docs/superpowers/` | [Existing experiment plan index](superpowers/README.en.md); original report and tool paths are preserved. |
| `docs/research/` | Data-expansion research and structured outlines. |
| `docs/historical/` | [Dated audits and earlier operations](historical/README.en.md), earlier dataset introduction, and speaker notes. `planning/` retains original designs and execution plans. |
| `configs/` | [Configuration index](../configs/README.en.md), organizing frozen protocols and training settings by version and date. |
| `training/` | [Shared module index](../training/README.en.md): data, models, training, quality, review, and disc measurements. |
| `tools/`, `tests/` | [Script entry points by experiment and stage](../tools/README.en.md), with automated checks. |
| `data/` | [Data guide](../data/README.en.md), source files, manifests, and audits. |
| `models/` | [Model resource guide](../models/README.en.md), local initialization, teacher, and trained weights. |
| `runs/` | [Run index](../runs/README.en.md). Status, selected derived values, and bootstrap weights are tracked; photographs, model checkpoints, and caches remain local. |
| `notes/` | Early research, feasibility reviews, and course-review notes. |
| `archive/`, `references/` | Earlier proposals and local reference materials. |
| `.envs/` | Local execution environment. |
| `tmp/`, `.cache/`, `.build/`, `.test_tmp/` | Temporary files, caches, PDF renders, and check artifacts. |

Topic directories use lowercase names with hyphens; progress folders use dates. Historical text is retained, with references updated when moved. Raw data, weights, complete logs, environments, and temporary artifacts stay local. GitHub shares code, configurations, documents, PDFs, figures, and selected summaries.
