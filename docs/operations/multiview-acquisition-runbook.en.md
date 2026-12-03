# Multi-source diagnosis and observed-history evidence fusion

[中文](multiview-acquisition-runbook.md)

The new experiment lives in `runs/multiview_acquisition_20261202/`. All 15,480 disease training photographs supervise the new evidence model. Two degradation conditions on 1,882 original validation photographs supervise acquisition value. Actions can fail or improve photographs only partly.

Run from the project root:

```powershell
tools/training_python.cmd tools/cache_multiview_training_20261202.py
tools/training_python.cmd tools/run_multiview_research_20261202.py
```

The second command starts paired-degradation backbone training on the GPU, fits three evidence models and action regressors on the CPU, and evaluates the existing 6,217-image, 18-source replay cohort. Acquisition evaluation uses the previous disease backbone at update 2,400 with newly fitted evidence and action models. The separate robustness backbone does not enter this acquisition evaluation.

The cost experiment keeps the evidence model and classification threshold fixed, training action values at miss weights 1, 2 and 4. After backbone fitting, evaluate its first observations under the same degradations:

```powershell
tools/training_python.cmd tools/train_cost_sensitive_acquisition_20261202.py
tools/training_python.cmd tools/evaluate_robust_backbone_20261202.py
```

Action-cost results live in `cost_sensitive/summary.json` and `cost_sensitive/source-budget.csv`. Backbone first-observation results live in `runs/robust_backbone_20261202/evaluation-summary.json`, including a common 0.5 threshold and model-specific thresholds calibrated to the original AIROGS validation negatives' 95th percentile.

To recompute from existing features:

```powershell
tools/training_python.cmd tools/train_multiview_acquisition_20261202.py
tools/training_python.cmd tools/evaluate_multiview_acquisition_20261202.py
tools/training_python.cmd -m pytest tests/test_multiview_acquisition.py -q
python tools/report_multiview_acquisition_20261202.py
```

The evidence model reads observed disease representations, scores, pixel quality and attempted actions. It drops past photographs with probability 30% during training, allowing the same model to support a current-only comparison. Action regressors learn three-fold group-out-of-fold reductions in Brier loss. Each simulator condition and source receives matched capture counts. Evaluation separates fusion under an identical queue from the effects of action selection.

`dataset-roles.csv` records the role of every disease source. `supplementary-data-roles.json` records quality, contours, real quality pairs and structural annotations. `selection-summary.json` stores internal selection, `training-summary.json` stores completed fitting, and `source-budget.csv` and `primary-decisions.csv` retain the evaluation. This is an exploratory followup on a previously evaluated cohort.

Paired-degradation backbone training lives separately in `runs/robust_backbone_20261202/`. It starts from the prior disease weights and runs 1,200 additional updates using clean/degraded label losses and probability consistency. `best.pt` is selected by mean source-specific Brier on the original 2,046 validation photographs; `last.pt` is the final validated checkpoint. Inspect `status.json`, `validation-summary.json` and `stdout.log`. Resume with:

```powershell
tools/training_python.cmd tools/train_robust_backbone_20261202.py --resume
```

[December 2 progress directory](../progress/2026-12-02/README.en.md).
