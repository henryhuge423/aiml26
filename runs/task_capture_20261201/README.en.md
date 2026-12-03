# Task value and sequential acquisition · December 1, 2026

[中文](README.md) · [English report](../../docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.en.md) · [PDF](../../docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.en.pdf)

Policy training uses 767 images from the original AIROGS validation partition; evaluation uses 773 development images. Six input/target combinations each train three seeds and three actions: 54 regression heads, each with 150 fixed iterations. The disease network remains at update 2,400.

| File | Contents |
|---|---|
| [Training summary](training-summary.json) | Internal association-group selection, six combinations, three seeds and hashes. |
| [Evaluation summary](evaluation-summary.json) | Single and sequential acquisition, matched budgets, stopping, seeds and paired intervals. |
| [Matched budgets](equal-budget.csv) | Errors, misses, false positives and detail by policy and budget. |
| [Image decisions](selected-decisions.csv) | Selected states and predictions at 464 single and 928 sequential captures. |
| [Input binding](protocol-binding.json) | Protocol, manifests, disease weights and source fingerprints. |
| [Verification](verification.json) | Trained heads, data roles, capture counts and recomputed outcomes. |
| [Related work](literature-context.json) | Europe PMC records for three quality-assessment and acquisition-guidance studies. |

Models, per-image features and simulation caches remain local. See the [runbook](../../docs/operations/task-capture-runbook.en.md).
