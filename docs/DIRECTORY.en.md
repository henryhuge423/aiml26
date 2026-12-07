# Project directory guide

English | [中文](DIRECTORY.md)

The Eye Sentinel repository is organized into application code, training and evaluation pipelines, frozen configurations, bilingual documentation, and local-only data/weight workspaces. Paths referenced by training and data pipelines remain unchanged.

| Location | Contents and entry points |
|---|---|
| `README.md`, `README_ZH.md` | Default English project homepage ([README.md](../README.md)) and Chinese companion ([README_ZH.md](../README_ZH.md)), with the finalized workflow diagram, evidence summary, and release downloads. |
| `HANDOFF.md`, `requirements.txt` | [AI agent & reviewer handoff](../HANDOFF.md) (architecture map, verification commands, frozen checkpoints, and invariants) and full Python dependency specification ([requirements.txt](../requirements.txt)). |
| `docs/presentation/` | Group 11 final pitch: [original-style source and version guide](presentation/README.en.md), [PowerPoint with a smooth 25-second animation](presentation/Group11_eye_finalpresentation_original_style_animated.pptx), and [PDF](presentation/Group11_eye_finalpresentation_original_style_animated.pdf). Previous versions are in the [archive](../archive/presentation_versions/README.en.md). |
| `docs/course-guidelines/` | Local course guidelines for the final presentation and report. |
| `docs/historical/2026-11-06/` | [Original proposal](historical/2026-11-06/proposal-1106.pdf). |
| `app/`, `site/` | Local active-capture FastAPI workbench (`app/`) and standalone browser replay (`site/index.html`, English default with Chinese toggle). |
| `docs/README.en.md`, `docs/README.md` | [Documentation guide](README.en.md). |
| `docs/progress/YYYY-MM-DD/` | Bilingual progress reports, PDFs, LaTeX sources, figures, and summaries by date ([complete index](progress/README.en.md)). |
| `docs/progress/2026-12-03/` | [Readiness review, finalized bilingual workflow PNG/SVG, and portable demo summary](progress/2026-12-03/README.en.md). |
| `docs/progress/2026-12-02/` | [Paired-degradation robust Stage-2, 6-benchmark & 10% human-review audit, 320 px equivalence, progress overview, and cross-source partial retake](progress/2026-12-02/README.en.md). |
| `docs/progress/2026-12-01/` | [Task-directed screening-value acquisition, active capture workbench, and initial capture workflow](progress/2026-12-01/README.en.md). |
| `docs/progress/2026-11-29/`, `11-30/` | [Capture feasibility & fixed-q failure](progress/2026-11-29/README.en.md) and [optic-disc action analysis](progress/2026-11-30/disc-actions.en.md). |
| `docs/progress/2026-11-22/` | [Completed disc-quality & JustRAIGS experiment](progress/2026-11-22/README.en.md). |
| `docs/progress/2026-11-21/` | [Matched-architecture and review research](progress/2026-11-21/README.en.md). |
| `docs/progress/2026-11-15/` | [Three-seed 18-run completion analysis](progress/2026-11-15/README.en.md). |
| `docs/progress/2026-11-13/` | [Dataset expansion and initial degradation review](progress/2026-11-13/README.en.md), with `data-review/`, `training-results/`, and `experimental-analysis/`. |
| `docs/operations/` | Current runbooks, readiness checks, protocols, and [next steps](operations/next-steps.en.md) in English and Chinese. |
| `docs/superpowers/` | [Experiment plan index](superpowers/README.en.md). |
| `docs/research/` | Data-expansion research and structured outlines. |
| `docs/historical/` | [Dated audits and earlier operational documents](historical/README.en.md), dataset introduction, speaker notes, and `planning/`. |
| `configs/` | [Configuration index](../configs/README.en.md): frozen protocols and training/app configs by date. |
| `training/` | [Shared module index](../training/README.en.md): data, models, robust bounded residuals, active capture, quality, review, and disc localization. |
| `tools/`, `tests/` | [Script entry points](../tools/README.en.md), portable demo packaging (`tools/demo_bundle/`), and automated tests. |
| `data/` | [Data guide](../data/README.en.md), source manifests, and audits. |
| `models/` | [Model resource guide](../models/README.en.md), local initialization, teacher, and trained weights. |
| `runs/` | [Run index](../runs/README.en.md): tracked numerical summaries and verification JSONs; images, checkpoints, and caches stay local. |
| `notes/`, `archive/`, `references/` | Early course/research notes, archived proposal and presentation versions (`archive/proposal_versions/`, `archive/presentation_versions/`), and local references. |
| `.envs/`, `tmp/`, `.cache/`, `.build/`, `.test_tmp/` | Local Python environments, scratch files, caches, and release build outputs (gitignored). |

Topic directories use lowercase hyphenated names; progress folders use `YYYY-MM-DD`. Historical reports retain their original findings and wording. Raw datasets, model weights, complete logs, and build caches remain local.
