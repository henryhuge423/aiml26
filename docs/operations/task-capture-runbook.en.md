# Task-value acquisition experiment

December 1, 2026 · [中文](task-capture-runbook.md)

This experiment learns the screening value of refocusing, exposure adjustment, and eye-opening or framing adjustment from the current image. It compares single adjustments, repeated observation, and cost-based stopping. See the [task-value acquisition report](../progress/2026-12-01/task-directed-acquisition/task-acquisition.en.md).

Run from the repository root:

```powershell
tools/training_python.cmd tools/run_task_capture_20261201.py
tools/training_python.cmd tools/verify_task_capture_20261201.py
python tools/report_task_capture_20261201.py
```

The original reserved-test entrypoint is `tools/training_python.cmd tools/evaluate_task_capture_test_20261201.py`; recomputation uses `tools/training_python.cmd tools/verify_task_capture_test_20261201.py`. All 770 test images were evaluated this round, with three-seed weights, threshold and budgets recorded before inference. Results are in `runs/task_capture_test_20261201/`.

`--stage prepare` generates cumulative capture states and fixed disease-network predictions, caching each image separately. `--stage train` fits candidates and three-seed final regressors. `--stage evaluate` recomputes matched budgets, sequential policies, stopping, and paired intervals. The default executes all three stages. Existing per-image caches support continuation. Changes to data, simulation or disease weights require a new run directory and cache. Protocol and implementation fingerprints are saved in `protocol-binding.json`.

Policy training uses 767 images from the original AIROGS disease-validation partition, with an additional association-group internal selection split. Evaluation uses 773 development images and retains the preceding experiment's fixed degradation scenarios. The disease network remains at update 2,400 and threshold 0.599103; this round fits acquisition policies.

`runs/task_capture_20261201/` stores training and evaluation summaries, matched-budget CSV, per-image selected decisions, verification and literature context. `cache/`, `scenario-index.csv` and six model files remain local. Single-adjustment evaluation allows one action per image; sequential evaluation allows three distinct actions. Stopping costs are in predicted classification-loss reduction units.

New bilingual Markdown, LaTeX, PDFs and figures share a new topic directory under the dated progress folder. Page previews are saved in `.build/task_capture_20261201/report/` for visual review. Historical reports and application weights retain their paths.
