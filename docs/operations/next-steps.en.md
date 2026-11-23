# Next experiments and evaluation

Updated November 22, 2026 · [中文](next-steps.md)

The frozen disc-quality and JustRAIGS experiment is fully executed and closed; see the [completed results](../progress/2026-11-22/disc-experiment-results.en.md). Independent geometry failed, predicted-disc ranking captured one fewer historical miss, and the matched interval crossed zero. This approach does not advance to independent disease testing or crop/resolution retraining. Eight trusted JustRAIGS matches received the prespecified descriptive assessment. The items below are later project research directions, not pending tasks in this experiment.

Both disease architectures now have three matched seeds at 2,400 updates. Review allocation, second-model and quality increments, shortlisting, and reader-gain experiments are complete. See the [research synthesis](../progress/2026-11-21/research-synthesis.en.md) and [experiment protocol](../progress/2026-11-21/experiment-protocol.json).

Prioritize independent validation of stacked classification plus uncertainty, which reduces misses and false positives versus E uncertainty in all three fixed-budget seeds. E and R complete workflows are the primary controls; the mechanism experiments below explain the gains.

For work without specialist readers, follow the [optic disc and JustRAIGS implementation plan (Chinese)](../superpowers/plans/2026-11-22-optic-disc-quality-justraigs.md) for the automated analyses in steps 2 and 3. It uses existing expert contours and labels for comparisons of real photos, matched local blur, and fixed-capacity error ranking.

1. Define site referral resources and actions after review. Evaluate final misses, false positives, and each workload. Match the main model, disease threshold, and capacity when independently comparing uncertainty, negative-call priority, and second-model ranking with unchanged call quotas.
2. Complete the blinded disc packet with two independent readers, grading full disc visibility, cup and neuroretinal-rim assessability, and local focus. Materials are in `runs/research_followup_20261121/disc_visibility_review/`. Give readers only images and blinded-worksheet; keep analysis-key separate until annotation is complete.
3. If local diagnostic deficits are supported, compare resolution, disc crops, and size-matched crop controls before adding a combined branch. Train localization using training cases or audited annotations; include localization failures and compute costs.
4. Compare five-source validation AUROC selection against AIROGS sensitivity at 95% validation specificity. Prespecify selection and calibrate within model validation, without selecting weights from development outcomes.
5. Collect consecutive patients' same-eye first photos, retakes, and independent references, covering poor-quality positives and negatives under the same conditions. Use observed reader decisions for net corrections and referral outcomes; constant reader accuracy remains a sensitivity assumption.
6. Freeze weights, thresholds, review rules, cohort, tie order, and disposition before reserved and external evaluation. Reserved tests were not scored in this round.

Dataset payloads, frozen manifests, and training-pipeline paths remain unchanged. See the [November 15 analysis](../progress/2026-11-15/completed-experiments/completed-results.en.md) and [November 18 calibration study](../progress/2026-11-18/calibrated-defocus.en.md) for earlier evidence.
