# Next experiments and evaluation

Updated December 2, 2026 · [中文](next-steps.md)

The research question is **how limited capture opportunities can obtain more diagnostic information**. This round uses all 15,480 disease training photographs to fit new evidence models, learns actions over 16 observed histories, and completes 1,200 additional paired-degradation backbone updates. See the [dated reports](../progress/2026-12-02/README.en.md) and [runbook](multiview-acquisition-runbook.en.md).

Next, connect robust disease representations to acquisition, broaden action-training sources, and learn values that reflect misses, false positives and capture cost. Miss weights 1, 2 and 4 are already compared as adjustable task objectives. Selection, fusion and stopping can each support sequential observations; advance them according to their effects on diagnostic outcomes.

The current objective is to learn the next capture's screening value from the current image, then allocate single or sequential captures by predicted benefit. Six combinations and three seeds have completed 54 regression heads. At 462 matched captures on 770 reserved test images, sequential task value makes 108 errors versus detail value's 144. See the [task-value report](../progress/2026-12-01/task-directed-acquisition/task-acquisition.en.md) and [runbook](task-capture-runbook.en.md). Existing action value, real same-eye selection and the website support the complete acquisition workflow.

Historical localization, disc quality and JustRAIGS results remain in the [November 22 report](../progress/2026-11-22/disc-experiment-results.en.md); the first website and improved localization remain in the [earlier December 1 report](../progress/2026-12-01/capture-workflow.en.md). They provide controls for new questions, configurations and output directories.

Both disease architectures now have three matched seeds at 2,400 updates. Review allocation, second-model and quality increments, shortlisting, and reader-gain experiments are complete. See the [research synthesis](../progress/2026-11-21/research-synthesis.en.md) and [experiment protocol](../progress/2026-11-21/experiment-protocol.json).

Next, train robust representations, diagnostic costs and acquisition value together, and add real same-eye observations. Compare misses, false positives, local detail and computation at equal capture counts, using existing detail value, uncertainty and both disease architectures as controls.

Current entrypoints are `run_task_capture_20261201.py` for training/development and `evaluate_task_capture_test_20261201.py` for the selected policy's reserved test. Verification and reporting scripts are listed in the runbook; preceding website and real-pair calibration entrypoints remain available.

1. Jointly train local representations, disease classification and action value with existing disc contours and disease-training images. Compare frozen features, a trainable local branch and the joint network.
2. Model partial improvement, exposure overshoot and obstruction introduced by reframing. Learn the distribution of action benefit and the success of an individual attempt.
3. Extend diagnostic objectives to different miss weights and capture costs. Compare immediate reassessment, short-horizon planning and selection among observed photographs.
4. Analyze actions across data sources and cameras. Record device settings, adjustments and before/after same-eye photographs to build direct action supervision.
5. Connect trained screening value and sequential decisions to the website, showing actions, predicted gains, observed improvement and final screening changes.
6. Evaluate capture cost, referral volume and review workload together, exploring misses, false positives and acquisition time across resource settings. The original 770-image reserved test was evaluated this round; subsequent methods can continue development exploration and identify their new evaluation data separately.

Dataset payloads, frozen manifests, and training-pipeline paths remain unchanged. See the [November 15 analysis](../progress/2026-11-15/completed-experiments/completed-results.en.md) and [November 18 calibration study](../progress/2026-11-18/calibrated-defocus.en.md) for earlier evidence.
