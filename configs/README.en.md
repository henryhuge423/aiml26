# Experiment configurations

English | [中文](README.md)

Configuration directories identify experiment versions and dates. Their paths and frozen contents remain unchanged. Reports distinguish budget-end checkpoints from validation-selected checkpoints.

| Directory | Purpose |
|---|---|
| `task_capture_20261201/` | Screening-value training, internal selection, three seeds and sequential capture budgets. |
| `disc_quality_20261122/` | [Frozen disc-quality protocol](disc_quality_20261122/protocol.json): data roles, locator training, geometry, defocus, ranking, and stopping criteria. |
| `research_followup_20261121/` | Fixed-budget configurations completing two ResNet-50 seeds. |
| `calibrated_defocus_20261118/`, `backbone_20261118/` | Same-eye calibrated defocus and architecture controls. |
| `followup_20261115/` | Six-condition queue with three matched seeds. |
| `expanded_20261113/` | Original/expanded data and mixed-degradation controls. |
| `formal_v3/` and root JSON files | Earlier formal training and quality-model configurations. |

[Documentation](../docs/README.en.md) · [Tools](../tools/README.en.md) · [Run records](../runs/README.en.md).
