# Next steps: clinical integration and prospective validation

Updated December 6, 2026 · [中文](next-steps.md)

## Completed retrospective work (frozen)

All planned retrospective training, ablation, and packaging milestones are complete and documented under [docs/progress/2026-12-03/](../progress/2026-12-03/README.en.md) and [docs/progress/2026-12-02/](../progress/2026-12-02/README.en.md):

- **Stage 1 (active capture):** 54 screening-value action regression heads evaluated on 770 held-out AIROGS images (sequential errors 144 → 108 at 462 retakes) and cross-source CoFe/ArcNet partial-improvement replay (6,217 images, 18 sources, 1×–4× miss weights), plus real-pair selection calibration (Real Fundus 60/60, HRF 17/18).
- **Stage 2 (offline local screening):** Paired-degradation robust bounded-residual models (`Robust-ResGlobal-320` and `Robust-ResDisc-2.0x`) on standard 320 px input achieving AUROC 0.9614, swept 81.0% sensitivity at 95% specificity, and Brier 0.0786 on 6,965 clean 17-source images (observed 84.8% sens / 93.3% spec at frozen $\tau_{95}=0.735$), averaging 0.10 s per image on the benchmark CPU.
- **Stage 3 (10% specialist triage):** Verified under a realistic 85% sensitivity / 95% specificity simulated reader across clean, CoFe, and ArcNet cohorts, lifting clean combined sensitivity to 92.5% (borderline-negative priority) or 88.0% sens / 95.8% spec (gray-zone uncertainty). The deployment plan reserves remote image transfer for cases selected for specialist review.
- **Integrated local workbench & portable demo:** Latest bilingual offline CPU demo: [`demo-2026-12-06`](https://github.com/henryhuge423/aiml26/releases/tag/demo-2026-12-06), with the one-screen desktop layout, full-size sample browser and current final presentations. It integrates active capture, paired-degradation Robust Stage-2 (`Robust-B0`, `Robust-ResGlobal-320`, `Robust-ResDisc-2.0x`), validation-calibrated 10% specialist triage (`borderline_negative` and `gray_zone_uncertainty`), and local JSON review-packet export (`configs/robust_workbench_20261203/app-models.json`).

## Next steps before clinical deployment

1. **Build the remote specialist review loop (network layer).** Implement the clinician grading portal, resumable upload of the ~10% full-resolution review packets when connectivity is available, status tracking during pending review, and structured return of specialist dispositions to the clinic record.
2. **Run a prospective multi-site capture and reader validation study.** Freeze the integrated models, threshold ($\tau_{95}$ or site-calibrated referral cutoff), and 10% review rule, then enroll consecutive eligible participants at a new primary-care or outreach site with a confirmed referral pathway:
   - Compare task-directed guidance against routine retakes and simple quality prompts on real same-eye captures with logged adjustment actions and camera metadata.
   - Measure operator time, gradability, attempts used, misses and excess referrals per 1,000 participants, and completed referrals against a masked clinical reference.
   - Report stratified performance with uncertainty by site, camera, cataract status, and disease severity, carrying persistent ungradability forward as an explicit clinical outcome.
   - Evaluate specialist triage with real timed ophthalmologist readers rather than simulated grading accuracy alone.
3. **Expand real-world poor-quality training pairs and domain monitoring.** Collect paired real same-eye low/high-quality captures with logged adjustment actions across portable devices to close the remaining gap seen on complex real blur (Real Fundus 120 pairs) and monitor unseen-camera domain shifts (such as the G1020 mirror stratum).

Original datasets, frozen manifests, and historical training/report paths remain preserved. Earlier December 1–2 experiment records stay in [2026-12-01](../progress/2026-12-01/README.en.md) and [2026-12-02](../progress/2026-12-02/README.en.md).
