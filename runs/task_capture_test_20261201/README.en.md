# Task-value acquisition: 770 reserved test images

[中文](README.md) · [Report](../../docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.en.md)

770 previously reserved AIROGS test photographs: 385 positive, 385 negative, 770 known association groups. Selected weights, threshold and budgets were recorded before inference. Test data do not enter fitting.

At 462 matched additional captures, single-action task value makes 136 errors versus detail value's 152. Sequential task value makes 108 versus sequential detail value's 144. Paired association-group 95% error-difference intervals are −29 to −2 and −53 to −20.

[Summary](evaluation-summary.json) · [Matched budgets](equal-budget.csv) · [Image decisions](selected-decisions.csv) · [Fixed inputs](protocol-binding.json) · [Verification](verification.json). The full test manifest, per-image features and caches remain local. Entrypoints are `tools/evaluate_task_capture_test_20261201.py` and `tools/verify_task_capture_test_20261201.py`.
