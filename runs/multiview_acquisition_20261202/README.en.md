# Multi-source diagnosis and observed-history evidence fusion

[中文](README.md) · [Bilingual report index](../../docs/progress/2026-12-02/README.en.md)

All 15,480 disease training photographs supervise the new evidence model. Two degradation conditions on 1,882 original validation photographs supervise acquisition value. Each episode retains 16 observed histories; action targets come from three-fold association-group cross-fitting. Three evidence seeds share the internally selected update 400. Evaluation uses the existing 6,217-image, 18-source cohort.

The [runbook](../../docs/operations/multiview-acquisition-runbook.en.md) describes launch, recomputation and recovery. [Training](training-summary.json), [matched-budget evaluation](evaluation-summary.json), [source budgets](source-budget.csv), [dataset roles](dataset-roles.csv) and [per-image verification](verification.json) retain the evidence.

Features, photographs and weights remain local. Historical output paths remain in place. Paired-degradation backbone training lives separately in `../robust_backbone_20261202/`.
