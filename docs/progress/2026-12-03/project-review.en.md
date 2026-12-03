---
title: "Eye Sentinel: research and readiness review"
date: "December 3, 2026"
---

## Where the project stands

Eye Sentinel has a working same-eye capture prototype and several retrospective benchmarks. The sharpest research question is what to change when a community operator has time for one more retinal photo. The proposed workflow has three decisions: choose a retake action while the participant is present, score the photos locally, and give a limited specialist queue to cases where review is likely to help. The current workbench demonstrates capture and comparison using the earlier frozen model. The task-value policy, newer robust classifier, and specialist allocation were evaluated separately.

| Evidence | Result and interpretation |
|:--|:--|
| Held-out AIROGS replay | On 770 images and 462 simulated additional captures per policy, the sequential task-value policy cut errors from 144 to 108 versus the detail-first policy. The single-action comparison was 152 to 136. |
| Cross-source replay | On 6,217 images with 3,735 simulated retakes per condition, two-step task value improved on local detail by 51 errors under CoFe optical degradation and by one error after persistent ArcNet haze was added. Immediate and two-step estimates performed similarly. |
| Robust local reader | Trained with 15,480 photos. On the 6,965-image, 17-source clean evaluation, the adaptive model achieved AUROC 0.9614, 81.0% sensitivity at 95% specificity, and Brier score 0.0786. Results on real same-eye pairs were mixed. At the selected threshold, the 18 HRF pairs had six classification changes before and after robust training. On 120 Real Fundus pairs the robust variant had six changes compared with two for B0. |
| Specialist review | With 697 of 6,965 clean images reviewed by a simulated reader at 85% sensitivity and 95% specificity, borderline-negative priority changed sensitivity/specificity from 84.8%/93.3% to 92.5%/92.8%. Two-sided uncertainty produced 88.0%/95.8%. The queue is an image-level workload assumption. |

At the shared threshold of 0.735, the observed clean-cohort operating point was 84.8% sensitivity and 93.3% specificity. The 81.0% number comes from sweeping thresholds on the evaluation cohort. The distinction belongs on slides and in figure captions. Keep the G1020 mirror sensitivity analysis beside cross-source findings, and give the ArcNet results with the correct full-cohort or mirror-excluded denominator. The observed 0.10 s per eye is a CPU benchmark on the tested machine. Upload savings depend on what a deployment already sends to a specialist.

Internal evidence: [AIROGS held-out replay](../2026-12-01/task-directed-acquisition/task-acquisition.en.md), [cross-source replay](../2026-12-02/partial-acquisition.en.md), and [robust models and review audit](../2026-12-02/robust-stage2-audit/robust-audit.en.md).

## Public health relevance and novelty

The WHO attributes distance vision impairment or blindness to glaucoma in 7.7 million people. This is a vision-loss estimate, separate from total glaucoma prevalence. A 2026 study updated country-level eye-care workforce estimates for 2023, reaching about 34 ophthalmologists per million worldwide. A global average cannot tell a district clinic who can read its images or how quickly a referred person can be seen. The project is best pitched as targeted case-finding at a primary-care or outreach site with a functioning confirmatory pathway. [WHO fact sheet](https://www.who.int/news-room/fact-sheets/detail/blindness-and-visual-impairment) · [2026 workforce study](https://doi.org/10.1016/j.ajoint.2026.100260)

Portable offline glaucoma AI, prompts to repeat low-quality imaging, and automated guidance already have prospective precedents. AIROGS and JustRAIGS also establish robust classification and referral justification as prior work. The differentiator to test is action-specific prediction of *screening benefit* under a fixed capture budget, including when to stop. Robust local inference supports that decision. Targeted specialist triage is a promising second contribution, with its balance of missed cases and excess referrals visible at the same review budget. [Offline smartphone study](https://doi.org/10.1038/s41433-023-02826-z) · [Primary-care trial](https://pmc.ncbi.nlm.nih.gov/articles/PMC12216711/) · [AIROGS](https://doi.org/10.1109/TMI.2023.3313786) · [JustRAIGS](https://pmc.ncbi.nlm.nih.gov/articles/PMC12882781/)

A 2026 Rotterdam Study paper also externally validated the AIROGS winning classifier for perimetric glaucoma. That raises the bar for claims about the classifier alone. [Rotterdam Study](https://doi.org/10.1016/j.ophtha.2026.10.030)

**Suggested opening.** The first retinal photo is blurry. The participant is still in the room, and the operator has time for one more. Eye Sentinel asks whether to refocus, change exposure, or improve framing, then studies whether that choice reduces missed screening cases under the same workload.

**Decisive next test.** Freeze the model, threshold, and review policy, then compare task-directed guidance with routine retakes and simple quality guidance on prospective same-eye captures. Include a new site or device and consecutive eligible participants. Collect operator time, gradability, attempts used, misses and excess referrals per 1,000 participants, and completed referrals against a masked clinical reference. Report performance by site, device, cataract status, and severity with uncertainty. Carry persistent ungradability forward as a separate outcome. A real timed reader study is needed before assigning specialist slots based on the simulated gains.
