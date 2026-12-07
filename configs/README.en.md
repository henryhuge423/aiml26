# Experiment configurations

English | [中文](README.md) · [AI agent handoff](../HANDOFF.md)

Configuration directories identify experiment versions and dates. Their paths and frozen contents participate in reproducibility checks and remain unchanged. Reports distinguish budget-end checkpoints from validation-selected checkpoints.

| Directory | Purpose |
|---|---|
| `robust_workbench_20261203/` | Current 8-artifact local workbench binding (`app-models.json`): active capture + `Robust-B0` + `Robust-ResGlobal-320` / `Robust-ResDisc-2.0x` ($\tau_{95}=0.7351$, $\alpha_{\max}=2.5$) + 10% specialist triage cutoffs. |
| `native_roi_20261202/` | Canonical pixel-consistent optic-disc crop (`final-protocol.json`) and initial two-budget native-resolution request protocol (`protocol.json`). |
| `multiview_acquisition_20261202/` | Multi-source observed-history evidence fusion and paired-degradation backbone protocol. |
| `joint_evidence_20261202/` | Joint physical-retake vs. additional-reader dual-budget planner protocol. |
| `publication_acquisition_20261201/` | Cross-source 18-source partial-retake replay protocol (`protocol.json`) and paired bootstrap evaluation spec (`evaluation-20261202.json`). |
| `task_capture_20261201/` | Screening-value training (54 action heads), internal selection, three seeds, and sequential capture budgets. |
| `active_capture_20261201/` | Action-gain detail-prediction protocol (`protocol.json`) and earlier 6-artifact workbench binding (`app-models.json`, threshold 0.5991). |
| `capture_20261201/` | Initial optic-disc segmentation, defect classifier, and 4-artifact capture app binding. |
| `disc_quality_20261122/` | [Frozen disc-quality protocol](disc_quality_20261122/protocol.json): data roles, locator training, geometry, defocus, ranking, and stopping criteria. |
| `research_followup_20261121/` | Fixed-budget configurations completing two ResNet-50 seeds. |
| `calibrated_defocus_20261118/`, `backbone_20261118/` | Same-eye calibrated defocus and architecture controls. |
| `followup_20261115/` | Six-condition queue with three matched seeds (18 runs). |
| `expanded_20261113/` | Original/expanded data and 30% / 50% mixed-degradation controls. |
| `formal_v3/` and root JSON files | Earlier formal training and EyeQ quality-model configurations. |

[Documentation](../docs/README.en.md) · [Tools](../tools/README.en.md) · [Run records](../runs/README.en.md).
