# Documentation guide

English | [中文](README.md) · [Repository README](../README.md)

Eye Sentinel studies active capture, offline 320 px screening, and targeted specialist review for community glaucoma screening. The December 3 readiness review explains the workflow, the CPU benchmark, and the simulated 10% review policy. [December 3 review and workflow](progress/2026-12-03/README.en.md)

## Core evidence reports

- **December 3, 2026:** [Readiness review, finalized workflow diagrams, and portable demo release](progress/2026-12-03/README.en.md).
- **December 2, 2026:** [Paired-degradation Stage-2 training, six-benchmark audit & 10% human-review triage](progress/2026-12-02/robust-stage2-audit/robust-audit.en.md), [320 px equivalence & certifiable bounded residual](progress/2026-12-02/certifiable-zero-upload/certifiable-zero-upload.en.md), [progress overview & mechanistic audit](progress/2026-12-02/progress-overview/progress-overview.en.md), and [cross-source partial retake replay](progress/2026-12-02/partial-acquisition.en.md) ([full day index](progress/2026-12-02/README.en.md)).
- **December 1, 2026:** [Task-directed screening-value acquisition](progress/2026-12-01/task-directed-acquisition/task-acquisition.en.md) (54 action regression heads; 770-image held-out test sequential errors 144 → 108), [active capture & interactive workbench](progress/2026-12-01/active-capture.en.md), and [initial workflow & disc localization](progress/2026-12-01/capture-workflow.en.md) ([day index](progress/2026-12-01/README.en.md)).
- **November 11 – November 30, 2026:** Earlier milestones—[disc actions](progress/2026-11-30/disc-actions.en.md), [capture feasibility & fixed-q failure](progress/2026-11-29/capture-feasibility.en.md), [disc quality & JustRAIGS](progress/2026-11-22/README.en.md), [three-seed backbone synthesis](progress/2026-11-21/README.en.md), [18-run completion analysis](progress/2026-11-15/completed-experiments/README.en.md), and [data expansion review](progress/2026-11-13/README.en.md)—are preserved intact in the [progress report index](progress/README.en.md).

| Category | Entry point | Contents |
|---|---|---|
| Progress reports | [Index by date](progress/README.en.md) | All bilingual Markdown, PDF, LaTeX, figures, and summary data (Nov 11 – Dec 3). |
| Readiness & final workflow | [December 3 index](progress/2026-12-03/README.en.md) | Public-health framing, evidence boundaries, workflow PNG/SVG, and release links. |
| Planned work | [Next steps](operations/next-steps.en.md) | Field integration, a remote specialist portal, and prospective clinical validation. |
| Stage-2 & local screening runbooks | [Robust Stage-2 & 10% triage](operations/robust-stage2-runbook.en.md) · [Certifiable ResDisc](operations/certifiable-resdisc-runbook.en.md) · [Native ROI](operations/native-roi-runbook.en.md) · [Multi-view](operations/multiview-acquisition-runbook.en.md) | Reproducing paired-degradation robust Stage-2, 10% triage, bounded-residual training, 320 px equivalence, and cross-source audits. |
| Active-capture runbooks | [Task capture](operations/task-capture-runbook.en.md) · [Active capture](operations/active-capture-runbook.en.md) · [Capture workflow](operations/capture-runbook.en.md) | Reproducing action-value training, held-out replay, and the local workbench. |
| Demo packaging | [Standalone bundle](../tools/demo_bundle/README.md) · [Portable archives](../tools/demo_bundle/PORTABLE.md) | Exporting ONNX/NumPy CPU inference models and building Win/Mac/Linux archives. |
| Core training & verification | [Training runbook](operations/training-runbook.en.md) · [Disc verification](operations/disc-experiment-runbook.en.md) · [Readiness](operations/training-readiness.en.md) · [Protocol](operations/training-protocol-2026-11-09.en.md) | Base training cohorts, frozen protocols, and read-only verification scripts. |
| Code, configs & runs | [Tools](../tools/README.en.md) · [Shared modules](../training/README.en.md) · [Configs](../configs/README.en.md) · [Runs](../runs/README.en.md) | Script entry points, shared code, frozen configs, and tracked numerical summaries. |
| Experiment plans | [Plan index](superpowers/README.en.md) | Implementation plans and completed outcomes. |
| Data research | [Expansion research](research/data-expansion-2026-11-11.md) | November 11 source review, with [outline](research/data-expansion/outline.yaml) and [field definitions](research/data-expansion/fields.yaml). |
| Historical records | [Historical index](historical/README.en.md) | Earlier proposals, audits, training snapshots, and archived operational notes. |
| Repository layout | [Directory guide](DIRECTORY.en.md) | Full map of code, data, documentation, runs, and release outputs. |

Folders under `progress/` use `YYYY-MM-DD`. Related work on one date shares a directory with lowercase hyphenated topic names; main reports provide matching `.en`/`.zh` `.md`, `.pdf`, and `.tex` files. Historical reports retain their original findings and wording, and dataset/training paths remain unchanged.
