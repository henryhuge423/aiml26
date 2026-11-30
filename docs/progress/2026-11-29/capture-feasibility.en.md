# Feasibility of the instructor's suggestions: retake decisions and light experiments

November 29, 2026 · [中文](capture-feasibility.zh.md) · [English PDF](capture-feasibility.en.pdf)

## Recommended direction and findings

**Prioritize suggestions 1, 3, and 4 together: estimate whether another capture can recover diagnostic information, then decide when to stop or seek specialist assessment.** Best-image selection from suggestion 5 is a useful baseline. Super-resolution requires more work and should not lead the project. Suggestion 2 already received a completed experiment on November 22; the current locator and benefit criteria failed.

The instructor accepts careful null results but asks for stronger novelty. That is a reasonable requirement; model complexity alone will not satisfy it. This round supports using quality to select between captures, while exposing failure of an absolute threshold across sources. It does not show that learned q improves on simple sharpness. A stronger research question concerns **the diagnostic information expected after a specific capture action**, rather than the quality of the current photograph alone.

| Suggestion | Feasibility and evidence | Recommendation |
|---|---|---|
| 1. Iterative capture guidance | Real paired photographs support two-capture replay; no video or action logs | High priority: one retake and stopping rules |
| 2. Optic-disc quality | Existing independent localization and equal-capacity ranking failed | Pause the current method; a new locator needs a new protocol |
| 3. Artifact-specific instructions | Exposure and sharpness prompts are feasible; causes remain unidentified | Prototype prompts and obtain cause/action labels |
| 4. Auto-classify, retake, or seek assessment | One-retake cost decisions are implemented; clinical retake value is unknown | High priority: the core workflow |
| 5. Selection, fusion, super-resolution | Selection is simple; only 4/12 registration pairs passed the current gate | Require selection baselines; lower fusion/SR priority |

This round completed data availability checks, paired selection, one-retake replay, rule-based prompts, registration/fusion examples, 45 cost scenarios, and code verification. There was no new training or disease inference. Reserved disease-test inference remains zero.

\newpage

## What the available data can establish

**Real Fundus: 120 real low/high-quality pairs.** The [RFormer paper](https://arxiv.org/abs/2201.00466) introduces this clinical restoration resource. This analysis reuses archived quality scores and image measurements, without a glaucoma reference diagnosis. A known better image enables a selection experiment; it does not establish that an instruction will produce that image in the field.

**HRF quality subset: 18 same-eye pairs from 18 subjects.** The [official description](https://www5.cs.fau.de/research/data/fundus-images/) explicitly describes repeated examination after a poor capture, primarily involving local or global loss of sharpness. This is closer to retaking than longitudinal follow-up. It is distinct from HRF's 45-image disease-category segmentation subset; this round did not establish diagnostic label links between them.

**The local GRAPE audit: 631 photographs, 144 patients, 263 eye groups.** Of these, 196 eye groups have multiple visits, but every local disease label is positive. Between-visit images can reflect disease change, so they are not immediate retake sequences. Fellow eyes also cannot be stacked as one eye's super-resolution inputs. Patient referral can combine findings from both eyes while preserving each eye's diagnosis and anatomy.

**FunPiQ: 100 local pixel-quality masks each from EyeQ, BRSET, and mBRSET.** Labels are background, good, usable, and bad, rather than blur/darkness/occlusion causes. All 100 EyeQ masks match locally imported original filenames, but all originals belong to official EyeQ test. Only file/annotation availability was checked; no model was evaluated and these cases are not reassigned to training or threshold development. Coordinate systems and identity links need a separate audit; original-image connections for the other two sources were not established here.

The instructor's narrow-quality explanation remains a hypothesis. Among 773 AIROGS development photographs, q_eyeq's 10th/50th/90th percentiles are 0.340/0.643/0.843, but the manifest contains no expert overall-quality annotations. Numerical score variation does not demonstrate sufficient variation in diagnostic assessability or an ability to predict errors.

[EyeQ](https://github.com/HzFu/EyeQ) already addresses three-level quality classification. [FunPiQ](https://arxiv.org/abs/2606.25915) addresses local quality through anatomical visibility, and RFormer studies real-image restoration and downstream structure analysis. Local quality or restoration alone therefore provides a weak novelty argument. This was a targeted primary-source review, without an exhaustive search or a claim of being first.

\newpage

## Selection works better than a transferable stopping threshold

Quality scores come from the historical **formal_v3 quality_student validation-selected best checkpoint**, rather than EyeQ v1 or a new final-epoch comparison. Sharpness is green-channel Laplacian variance; contrast is green-channel standard deviation. Both retain the archived 320×320 measurement procedure.

A fixed hash ordering divides the 120 Real Fundus pairs into 60 calibration and 60 replay pairs. Every pair was previously explored, so this is reproducible replay, **not fresh independent validation**. The cutoff maximizes balanced accuracy on calibration high/low labels only, with the median tied candidate as the fixed tie rule. The 18 HRF pairs do not fit this round's cutoff.

| Selection rule | Real Fundus replay, 60 pairs | HRF cross-source replay, 18 pairs |
|---|---:|---:|
| Higher q | 60/60 | 16/18 |
| Higher sharpness | 60/60 | 17/18 |
| Higher contrast | 40/60 | 8/18 |
| Random single image, expectation | 30/60 | 9/18 |

q selects the reference better image in 100% and 88.9% of pairs, with exact binomial 95% intervals [94.0%, 100%] and [65.3%, 98.6%]. Intervals assume independent pairs; patient IDs were unavailable for Real Fundus here. In HRF, sharpness succeeds on one additional pair; both methods fail on one pair and none favors q alone. Learned quality has not shown an advantage over simple sharpness.

![Lines join the two captures within each pair. The dashed cutoff uses Real Fundus calibration only.](capture-quality.en.png){width=95%}

The gate is **q≥0.7544**. The workflow retains the best observed image, allows one retake below the gate, and seeks quality assessment if the best image still fails. When the poor image comes first in the 60 Real Fundus replay pairs, there are 60 retakes, 57 reference better images accepted, and three unresolved pairs. Averaging equally over both capture orders gives 31.5 expected retakes, 28.5 fewer than always taking two images; 57 reference better images are accepted. Ungated best-of-two selection selects all 60 better images.

HRF's reference better-image q values are 0.290–0.431: all 18 pairs retake and remain unresolved. This is a cross-source stopping-rule failure. Passing a quality gate does not establish correct diagnosis, and a quality-assessment fallback is not an observed specialist referral or an avoided referral.

\newpage

## Three actions require an estimate of retake value

The one-retake decision is implemented. Let $L_A$ be the expected loss of the current automatic decision, $C_S$ the comprehensive cost of specialist assessment, and $C_R$ the retake cost. Let $\rho$ be the probability of obtaining a usable capture and $R_{good}$ its remaining diagnostic loss. Failure goes to specialist assessment:

$$L_R=C_R+\rho R_{good}+(1-\rho)C_S.$$

The system minimizes over $L_A,L_R,C_S$: auto-classify, retake, or seek assessment. When $R_{good}<C_S$, retaking beats immediate specialist assessment if

$$\rho>\frac{C_R}{C_S-R_{good}}.$$

For example, with $L_A=12,C_S=10,C_R=1,R_{good}=2$ in relative loss units, retaking becomes preferable above 12.5% success probability. At $\rho=0,0.25,0.5,1$, minimum expected losses are 10, 9, 7, and 3. If the current automatic risk is already small, automatic classification can remain preferable even when another capture would succeed.

![Minimum expected loss in 45 assumed scenarios. Panels vary residual risk after successful capture. Current automatic loss is 12 and specialist cost is 10.](capture-cost.en.png){width=95%}

This is cost sensitivity analysis, not clinical efficacy. Calibrated disease probability and false-negative/false-positive costs can define $L_A$, but raw screening scores are not target-population probabilities. Same-eye capture data and reference diagnoses must estimate $\rho$ and $R_{good}$. Existing curated pairs lack repeated failures and cannot estimate field success rates. The main example retains residual loss; the zero-risk panel is an optimistic limiting scenario.

This gives quality a concrete role: estimating **recoverability and the value of a capture action**. A fixed low-q-to-retake mapping does not yet estimate that value. Low quality can also reflect media opacity that refocusing cannot fix; action effectiveness requires post-action images and reader assessment.

Specialist quality/diagnostic assessment, clinical referral after a positive decision, and retake counts must be recorded separately. A clinical evaluation should report patient-level final misses, false positives, referrals, and costs. This photograph-level replay does not provide those outcomes.

\newpage

## Light tests of prompts and multi-image fusion

Rule-based prompts use the calibration better images' 10th and 90th percentiles: outlying luminance prompts an exposure check, low sharpness prompts a focus/opacity check, and low contrast prompts an illumination check. Prompts are generated only below the q gate and can overlap.

All 60 poor Real Fundus replay images trigger a sharpness prompt; 12 appear dark, 12 bright, and 13 low-contrast relative to calibration. All 18 poor HRF images trigger sharpness prompts, but 16 also appear dark and 16 low-contrast. Source differences affect these rules too. These counts are not artifact-classification accuracy because cause labels are missing. The measurements do not support an occlusion-specific instruction such as opening the eye wider; the prototype offers checks.

Registration uses the first 12 Real Fundus replay pairs in the original pair-ID order, without selecting by results. Images are padded/resized to 768×768. SIFT features, a 0.75 ratio filter, and 3-pixel RANSAC fit a homography. The engineering gate requires at least 12 inliers, ≥50% inlier fraction, ≥50% valid overlap, and projected area ratio 0.5–2.

**Four of 12 pairs pass.** Their median inlier fraction is 70.3%; the median of pairwise median reprojection errors is 0.709 pixels. Errors use fitted inliers, not independent optic-disc or vessel alignment acceptance. The other eight pairs do not support the current automatic fusion workflow.

![Real Fundus 00003 and 00009. Each row: poor capture, better capture, registered poor capture, q-weighted fusion. The last two columns are engineering demonstrations.](registration-examples.png){width=98%}

The demonstration blends overlapping pixels with normalized q weights and retains the better image elsewhere. It adds no spatial resolution, and the better image is already an input. Similarity to that same input is not diagnostic-benefit evidence. Super-resolution needs stable same-eye registration, complementary sampling, and independent structural evaluation. Fellow-eye images cannot be stacked this way. Prioritize single-image, best-single-image, and prediction-fusion baselines.

\newpage

## A testable innovation argument and next tasks

Suggested title: **Estimating retake value and stopping acquisition for glaucoma screening under a limited capture budget.** The hypothesis is that missing diagnostic regions, executable capture actions, and capture history predict the value of another image better than current quality alone, improving final decisions at fixed resources. Whether this is sufficiently novel still requires a broader related-work review.

**Task 1: establish acquisition baselines.** This round completed 138-pair selection and fixed-gate replay. Next, group by device and known patient, comparing always-two captures, sharpness selection, q selection, and task-assessability selection. Freeze stopping cutoffs on development sources. Existing pairs support two captures; they do not establish video guidance or multistep reinforcement learning.

**Task 2: label actions and recoverability on a small sample.** Ask two blinded readers to assess the existing 18 HRF and 60 Real Fundus replay pairs for disc coverage, rim/cup assessability, possible artifact cause, and recovery of information between captures. Record causes separately from quality grades. Start with logistic regression or a small classifier and a sharpness baseline. Do not invent performed actions from low/high labels. New capture records should include actions, time, device, and failed retakes, with both disease-positive and negative cases.

**Task 3: connect recoverability to costs.** Compare fixed-q routing, disease-uncertainty routing, and action-value three-way routing, allowing one retake and retaining the best image. Ablate regional information, action information, and capture history. The primary clinical endpoint is final missed disease at fixed total cost against independent reference diagnosis, with constraints on false positives and referrals. Paired-data endpoints remain better-image selection, blinded assessability improvement, and retake workload.

Freeze expansion criteria before new evaluation: versus simple sharpness selection, the paired interval for net diagnostic-assessability improvement should exclude zero and directions should agree across sources. Clinical expansion additionally requires fewer misses at equal cost without exceeding a prespecified referral ceiling. Resume the local disease branch only after independent localization acceptance; train multiframe super-resolution only after registration and anatomical consistency acceptance.

The useful message for the instructor is that **selection and stopping need different evidence; an available better image does not establish field recoverability; simple sharpness remains a strong baseline.** Each finding leads to a concrete hypothesis that can fail.

## Reproduction and delivery

[Results](feasibility-results.json), [pair records](paired-replay.csv), [registration](registration.csv), [cost scenarios](cost-sensitivity.csv), [annotation availability](annotation-availability.csv), [primary-source review](source-review.json), and the [next protocol](capture-protocol.json) are archived together. The [experiment script](../../../tools/research_capture_feasibility_20261129.py) recomputes the results; [cost/stopping decisions](../../../training/retake_policy.py) passed 14 targeted and existing review tests. Both languages, figures, and PDF pages were reviewed; LaTeX sources are retained. Historical reports and training/data paths were preserved.
