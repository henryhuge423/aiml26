# Eye Sentinel: deriving useful screening improvements from the experiments

November 21, 2026 · [中文](research-synthesis.zh.md) · [English PDF](research-synthesis.en.pdf)

## Main finding and current progress

**Stacking the two disease scores, followed by uncertainty review, is the priority candidate for independent evaluation.** At 78 reviews it changes misses by **-11.67 [-17.01, -6.68]** and false positives by **-4.67 [-8.00, -0.67]** relative to E uncertainty; both decrease in all three fixed-budget seeds. It changes classification scores and review ordering together, so evaluate it as a complete workflow. Matched-classifier and unchanged-call-quota controls still identify where gains arise.

**The strongest next question is how to use limited review capacity to correct missed referrals, while routing missing diagnostic information to retakes or clinical examination.** Disease classification, human review, and acquisition quality address different problems. Connecting them through measurable decisions has stronger support than simply widening the whole-image quality gray zone.

We completed the two missing ResNet-50 seeds, each with 2,400 optimizer updates. Together with the archived third seed and three EfficientNet-B0 controls, they support a matched comparison. On the same 773 AIROGS development photos, with 78 reviews, the main model leaves **27.3 misses on average** when review prioritizes uncertainty. Assigning all reviews to its highest-scoring negative calls leaves **12.7**, and using both models to rank negative calls leaves **7.3**. These are errors outside review; false positives and final outcomes after reader decisions must also be counted.

| Completed work | Evidence and purpose |
|---|---|
| Disease and quality training | Historical disease and quality models are complete; the six-condition, three-seed November 15 study completed all 18 runs. |
| Degradation mechanisms | Matched blur exposure and calibration from same-eye photographs each have three seeds. Calibrated mild blur improved the AUROC change by +0.0151; referral benefit from real retakes has not been measured. |
| Matched architecture replication | Both architectures now have three matched seeds at 2,400 updates, with identical image draws and degradation exposure. |
| New review experiments | Switching classifiers, stacked classification, negative-call review, unchanged call quotas, quality increments, a 20% shortlist, and expected reader benefit. |
| Diagnostic-information assessment | A blinded review packet contains 78 development photographs; reader annotations are pending. |

The data release is **expanded_20261113**: 15,480 training, 2,046 model-validation, and 2,053 rule-development photographs. The main screening analysis uses 767 AIROGS validation photos and **773 development photos: 380 referable, 393 nonreferable, and 772 linked groups**. A positive AIROGS label means meeting the glaucoma referral standard. Other sources retain their diagnostic definitions and support secondary source and robustness analyses. Reserved test images have not been scored.

\newpage

## 1. Which part of the intervention helps?

This table uses update-2,400 weights and 78 reviews for every policy. E denotes EfficientNet-B0 and R denotes ResNet-50. Each classifier uses the 95th percentile of AIROGS validation-negative scores as its referral threshold; a score above it is positive. Uncertainty review ranks log-odds distance from that threshold. Seeds appear in the order 20261115, 20261116, and 20261117. Misses are out of 380 reference positives and false positives out of 393 reference negatives.

| Policy | Remaining misses, three seeds | Mean misses | Mean FP |
|---|---:|---:|---:|
| E uncertainty | 19 / 28 / 35 | 27.3 | 12.3 |
| E + whole-image quality | 22 / 28 / 34 | 28.0 | 12.3 |
| R uncertainty | 24 / 26 / 21 | 23.7 | 8.3 |
| Stacked classifier + uncertainty | 14 / 17 / 16 | 15.7 | 7.7 |
| E: negative calls only | 10 / 15 / 13 | 12.7 | 19.3 |
| E + R: negative calls only | 5 / 7 / 10 | 7.3 | 19.3 |
| 20% shortlist, then E + R | 5 / 9 / 10 | 8.0 | 19.3 |
| E + R, original call quotas | 14 / 24 / 26 | 21.3 | 12.3 |

Whole-image quality comes from the joint EyeQ/FTHNet model, clipped to 0–1 with larger scores indicating better estimated quality.

“E: negative calls only” takes the 78 highest E scores among all E-negative photos. The two-model policies fit logistic regression to the two log-odds scores on model validation, then rank development photos. Quality adds one whole-image quality score; fitting never uses development labels. The 20% shortlist first takes 156 E-negative photos using E, then lets the two-model score choose 78. The unchanged-quota policy preserves the quality policy's positive-call review list and negative-call capacity, changing only the negative-call order.

Shortlisting uses already computed R scores to simulate selection and assess the cost of fewer second-model calls. A deployed cascade would score only candidates; end-to-end speed still needs measurement.

![Each point is a trained seed. The left panel fixes update count; the right uses each classifier's weights selected by the established validation criterion.](routing-seeds.en.png){width=98%}

\newpage

## 2. Separate capacity allocation, model complementarity, and quality

![Filled points show three-seed means, hollow points show individual seeds, and lines show paired 95% linked-group bootstrap intervals. Negative differences mean fewer remaining misses.](routing-effects.en.png){width=96%}

With 78 reviews, the **call-allocation effect is -14.67 [-19.31, -9.35] misses**. Holding all reviews within negative calls, the second model adds **-5.33 [-9.31, -1.67] misses**, and whole-image quality then adds **+0.33 [-1.67, +1.33] misses**. Restricting the second model to a 156-photo shortlist changes misses by **+0.67 [-0.67, +2.00]** relative to scoring all negative calls. Intervals use 2,000 paired resamples of linked groups and match capacity within each resample. The three trained seeds and fitted policies remain fixed; the intervals do not include all retraining or refitting variation.

These controls separate three explanations. If changing allocation helps, begin with a policy that does not require another model. A second model must add value beyond main-model ranking at the same call allocation and capacity. Quality must add information after disease scores have entered the ranking. Comparing a new disease model plus quality against an older disease model cannot identify that last effect.

![Among E misses, counts flagged by R and missed by both. A positive R call provides another judgment under its threshold; it does not establish that a reader will correct the case.](complementarity.en.png){width=98%}

Mean AIROGS development AUROC is **E / R / stacked classifier = 0.9760 / 0.9780 / 0.9839**. AUROC measures overall positive-negative ordering; remaining misses measure the workflow at a specified threshold and capacity. Architecture and ImageNet initialization both change here, so their combined effect is estimated.

\newpage

## 3. Why a threshold gray zone is not optimal review

Let $a$ be the automatic call, with 1 positive, and $\eta(x)$ the estimated probability of a referable case given available information. If ideal review corrects every selected error, its value for one photo is

$$G(x)=C_{FN}\,\eta(x)\,\mathbf{1}[a=0]+C_{FP}\,(1-\eta(x))\,\mathbf{1}[a=1].$$

$C_{FN}$ and $C_{FP}$ represent the costs of a miss and a false positive. With fixed review capacity, selecting the largest $G$ minimizes expected remaining cost: total expected cost is the original cost minus the sum of selected gains. This follows directly for additive losses, assuming suitable probability calibration and costs.

A threshold chosen for 95% validation specificity is an operating point from reference-negative validation photos. Network scores also need not be calibrated probabilities in the screening population. A symmetric gray zone around that threshold therefore does not directly identify the cases most likely to be missed. High-scoring negative calls still contain referable cases. When reducing misses is the priority, moving some capacity from positive calls to those negatives can help before any additional model is introduced.

If a reader with sensitivity $s_e$ and specificity $s_p$ replaces every reviewed call, review value must subtract possible new reader errors:

$$G_{human}(x)=G(x)-C_{FN}\eta(x)(1-s_e)-C_{FP}(1-\eta(x))(1-s_p).$$

Replacing a correct positive call may introduce a miss; reviewing a missed positive can correct one. Reader performance should eventually be measured within selected case strata. Constant sensitivity and specificity support transparent sensitivity experiments until such observations exist.

The quality model estimates whole-image properties; disease classification needs information about the disc and cup. Quality can correlate with error, but it is neither disease-error probability nor review value. In the current score $s=-|\operatorname{logit}p-\operatorname{logit}t|+1-q$, quality can add at most one log-odds unit. Scores far from the referral threshold may remain outside review even at $q=0$. The November 18 pooled analysis found this geometric limitation for 46 of 124 original misses.

This reasoning connects to risk and coverage in [selective classification](https://arxiv.org/abs/1705.08500). [Learning to defer to an expert](https://arxiv.org/abs/2006.01862) also includes the expert's decisions in the loss. Without local reader decisions, this study implements expected gains and sensitivity analyses rather than fitting expert performance.

\newpage

## 4. Return to a screening-like prevalence

About half of AIROGS development photos are referable. The table changes class weights only, retaining within-class photos and score distributions, to represent the public AIROGS training prevalence of **3.2%**, with 100 reviews per 1,000. Values are means across three fixed seeds, per 1,000 photographs. The reader scenario retains the earlier assumptions of 86% sensitivity and 96.4% specificity, replacing every reviewed automatic call.

| Policy | Misses outside | FP outside | Expected misses | Expected FP |
|---|---:|---:|---:|---:|
| E uncertainty | 1.72 | 18.88 | 2.69 | 22.23 |
| E + whole-image quality | 1.67 | 18.06 | 2.68 | 21.40 |
| R uncertainty | 1.56 | 13.95 | 2.44 | 17.33 |
| Stacked classifier + uncertainty | 1.07 | 14.78 | 1.82 | 18.18 |
| E + R, original call quotas | 1.10 | 18.06 | 2.19 | 21.38 |
| E + R: negative calls only | 0.65 | 47.61 | 1.11 | 51.09 |
| E + R, total-error priority | 2.09 | 0.00 | 6.10 | 2.57 |
| E + R, expected gain; miss cost 10 | 1.19 | 5.84 | 2.56 | 9.09 |

![Lower values on both axes are better under the stated assumptions. Total-error priority, miss priority, and explicit error costs yield different operating points.](human-tradeoff.en.png){width=96%}

Reviewing only negative calls can preserve more referable cases while giving up review-based correction of automatic false positives. Total-error priority can instead send many correctly classified positives to a reader, reducing false positives while introducing new misses. The expected-gain policy with miss cost 10 incorporates both error costs and reader performance. **Ten is a sensitivity-analysis parameter, not a cost derived from clinical resources or outcomes.**

The unchanged-quota two-model policy changes remaining misses by **-0.57 [-1.14, -0.19] per 1,000** relative to quality review while retaining its positive-call review list. It is a candidate that isolates the additional model's effect more clearly. Class reweighting illustrates workload and prevalence; these are simulations on development photos, not measured clinical effects at a target site.

Under the reader assumption, two-model all-negative review prevents 1.59 final misses and adds 28.86 final false positives per 1,000 relative to E uncertainty: about 18.2 additional false positives per prevented miss. This ratio informs discussion of referral capacity.

\newpage

## 5. Address shared misses through diagnostic information

![Proposed workflow. The disease-review branch has development evidence; disc assessability, retakes, and clinical disposition require annotations and patient outcomes.](proposed-workflow.en.png){width=98%}

Both models use the same photos, 320 × 320 inputs, and whole-image binary labels. They have some complementary predictions but share limitations of missing image information and reference definitions. Images are padded to a square before resizing. If disc diameter is a fraction $d$ of that square's width, resizing to 320 leaves approximately $320d$ pixels across the disc. Localization annotations should measure this quantity before selecting a higher-resolution or local-disc architecture.

First test the mechanism: among photos with similar whole-image quality, do shared misses more often have an incomplete disc field, an unassessable cup, or insufficient local detail? The prepared packet contains **26 shared misses, 26 quality-matched correctly classified positive controls, and 26 negative controls**. A shared miss is negative under both architectures in at least two seeds using validation-selected weights. Original photos and the blinded worksheet are in the local run directory, with reference labels and model outcomes in a separate key. Reader judgments are pending, and this sampling design cannot estimate population prevalence.

If local-information deficits are supported, compare whole-image 320, higher-resolution whole images, localized disc crops at 320, and size-matched center or random-crop controls. Then test a combined whole-image and disc branch. Match training cases, effective batch size, and update count, while reporting compute and time separately. Train localization only on training cases or audited public annotations, and include localization failures in workflow evaluation.

Whole-image quality can inform exposure, framing, or retake prompts. Disc assessability needs separate reader annotations: the target is usable diagnostic information. Retakes have value when they add that information. Only same-eye first photos, retakes, and an independent clinical reference can verify this branch; image restoration or synthetic-degradation score improvements do not supply that evidence.

This also explains the boundary of degradation experiments. If a degraded photo is generated only from the original and independent noise, disease, original image, and degraded image form a Markov chain; the data-processing inequality says degradation cannot add disease information. Augmentation can help a model ignore nuisance changes, without guaranteeing recovery of lost structure. The November 18 analysis used E seed 20261117 at update 2,400: strong simulated blur lowered scores in 348/380 AIROGS positives. The same model lowered scores in 45/120 Real Fundus pairs and raised them in 75/120; these pairs lack glaucoma references. Simulated performance and real-photo score changes need separate evaluation.

\newpage

## 6. Experiment order and success criteria

**First, fix the screening question and workload definitions.** Make final missed referrals per 1,000 patients the primary endpoint; also report final false positives, direct referrals, reviews, retakes, and unassessable patients. Record referral resources separately from review capacity. Current photo-based results inform method choice; formal clinical evaluation should combine paired eyes and retakes by patient.

**Second, validate stacked classification and separate allocation from model increments.** Compare the stacked classifier with E and R uncertainty as complete workflows. Use the same classifier prioritizing negative calls and unchanged call quotas with a second model as mechanism controls. All-negative two-model review and a 20% shortlist are secondary. Match the classifier, disease threshold, and review volume for mechanism comparisons; report both error types and additional compute and referral costs.

**Third, complete blinded assessment and a localization pilot.** Two readers independently assess full disc visibility, cup and neuroretinal-rim assessability, and disc-region focus, with separate adjudication. Compare assessability in quality-matched cases and localization feasibility among shared misses. If local deficits do not differ, lower the priority of a disc branch and investigate reference labels, disease features, and threshold calibration.

**Fourth, align model selection with screening.** The current five-source AUROC mean rewards sources with different labels and image fields. Compare it against AIROGS sensitivity at a 95%-specificity validation operating point, using group cross-validation to set thresholds. Prespecify the two selection rules as separate controls and keep the five-source mean secondary. Avoid selecting successive weights from development outcomes. ACRIMA and HYGD remain for later external evaluation.

**Fifth, collect same-eye acquisition data with clinical references.** Enroll consecutive first-photo cases at the intended site and record framing, quality, diagnostic visibility, original calls, review, retakes, and final referrals. Real poor-quality negatives remain a specific gap: training has 72 poor-quality positives and three negatives; rule development has 12 positives and no negatives. Acquire both classes under the same conditions without binding quality to source or disease label again.

Define success as a clinically useful effect with its interval, such as fewer final misses under matched resources without exceeding a prespecified false-positive or referral limit. The site must determine that limit and error costs. If another model adds unstable benefit at comparable referral burden, use the simpler workflow. If retakes fail to improve assessability and referral outcomes, stop expanding that acquisition intervention.

Plan sample size for the endpoint. With zero errors, 59 independent positives and a separate 59 negatives place each one-sided 95% error-rate bound below 5%; this does not establish power for small policy differences. At 3.2% prevalence, 300 referable patients require roughly 9,300 participants. Power for paired policy comparisons also depends on the frequency of discordant outcomes.

\newpage

## 7. A defensible research story and deliverables

The project has moved toward a specific question: **which cases should receive scarce resources, and how do automatic and review decisions jointly determine referral?** Data expansion improves source coverage. Degradation controls explain particular score changes. Matched review controls show why call direction and capacity allocation belong in the decision. Complementary disease predictions and acquisition-quality information can then be tested separately.

The practical issue is reducing missed referrals while accounting for reader and referral costs. Replacing whole-image quality with diagnostic-region assessability as the acquisition target, and measuring what review is expected to correct, produces clear endpoints and hypotheses that can fail. Current evidence supports development methods and mechanisms; frozen policies, independent cases, and actual reader decisions must establish transferability.

Earlier results bound this story. Data expansion improved selected-weight LAG AUROC from 0.9498 to 0.9916 and KEH from 0.6249 to 0.9363, supporting improvement in covered sources. Restoring original-source sampling helped AIROGS while reducing some LAG performance. KEH consists of disc crops, whose whole-image quality is not directly comparable to full fundus fields. These findings support matching models to population and imaging conditions rather than interpreting pooled AUROC as a general clinical benefit.

Selected weights qualify the result. Under the established five-source AUROC selection rule, second-model all-negative ranking changes misses by −5, −8, and +1 versus main-model all-negative ranking. Its incremental gain therefore depends on selected weights, supporting an independent comparison of selection criteria. Stacked classification reduces misses versus E uncertainty in all three selected seeds, with no increase in false positives.

Main tables fix update 2,400. Validation-selected weights provide sensitivity analysis, with selected updates **20261115: E 2400, R 2400；20261116: E 1200, R 2100；20261117: E 2100, R 2100**. Selection retains the five-source validation AUROC mean and never uses development outcomes. Complete selected-weight review counts follow.

| Policy | Remaining misses, three seeds | Mean misses | Mean FP |
|---|---:|---:|---:|
| E uncertainty | 19 / 46 / 28 | 31.0 | 13.0 |
| E + whole-image quality | 22 / 45 / 31 | 32.7 | 12.3 |
| R uncertainty | 24 / 28 / 25 | 25.7 | 10.0 |
| Stacked classifier + uncertainty | 14 / 17 / 22 | 17.7 | 10.0 |
| E: negative calls only | 10 / 25 / 11 | 15.3 | 21.7 |
| E + R: negative calls only | 5 / 17 / 12 | 11.3 | 21.7 |
| 20% shortlist, then E + R | 5 / 17 / 11 | 11.0 | 21.7 |
| E + R, original call quotas | 14 / 35 / 28 | 25.7 | 12.3 |

Code provides supervised matched training, validation/development-only inference, posterior fitting, call-conditional expected review gain, and blinded packet generation. Nine targeted tests verify expected-cost ranking, new reader misses, prior correction, review capacity, and linked-group handling.

The first new seed resumed from a saved checkpoint after validation-loader memory pressure. Training loading retained the original protocol; validation now loads serially. Both loading modes produced identical tensors, labels, and ordering for 32 real validation photos. The 99 replayed updates exactly reproduce the original losses, gradients, and degradation records. Execution settings and verification hashes are retained in the results.

[Results and input hashes](research-results.json) · [Blinded packet inventory](disc-review-inventory.json) · [Next experiment protocol](experiment-protocol.json) · [Fixed candidate rules](frozen-development-candidates.json) · [Training](../../../tools/run_research_followup_20261121.py) · [Analysis](../../../tools/analyze_research_followup_20261121.py) · [Review gain](../../../training/review_policy.py) · [Packet preparation](../../../tools/prepare_disc_review_20261121.py)

Both report languages and all figures have Markdown and PDF versions, with the PDF's LaTeX source retained alongside them. Historical results and data-pipeline paths are preserved.
