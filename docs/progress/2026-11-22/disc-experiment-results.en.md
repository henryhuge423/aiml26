# Optic-disc quality and JustRAIGS: completed experiments

November 22, 2026 · [中文](disc-experiment-results.zh.md) · [English PDF](disc-experiment-results.en.pdf)

## Conclusion and completion

**This frozen approach does not advance to independent disease testing or resolution/disc-crop retraining.** Independent localization failed acceptance. With the same 78 slots, predicted-disc metrics captured one fewer historical miss on average than disease scores alone. The primary matched-photograph interval crossed zero. Local defocus changed scores, but does not establish an anatomical regional benefit for the current locator or support disease retraining.

Label auditing, independent geometry acceptance, complete regional measurement, paired defocus, matched photographs, feature availability, and equal-capacity ranking have all been executed. Data-limited feature comparisons received their prespecified descriptive conclusions. Geometry, benefit, and retraining decisions are closed, with no pending computations. The [first training report](disc-experiment-startup.en.md) preserves the initial snapshot; this report presents the completed follow-through.

Disease analyses use AIROGS-light-v2 from **expanded_20261113**: 767 val photographs for thresholds and ranking fits, and 773 boundary photographs for evaluation, including 380 referable positives, 393 negatives, and 772 known association groups. Primary analyses retain EfficientNet-B0 (E) and ResNet-50 (R), seeds 20261115–20261117, at update 2,400. Each threshold is the validation-negative 95th percentile; scores strictly above it are positive. Reserved disease-test inference remains **zero**.

## Independent geometry acceptance failed

The locator completed 20 epochs and 340 updates on 517 audited Chákṣu project-train photographs and official majority-expert contours, freezing epoch 20. All **336 official Test photographs and contours** were acquired. The existing SIFT/geometric association method screened 85,530 historical unique file hashes; 105 photographs had confirmed or unresolved associations and two were acceptance duplicates, leaving **229** eligible images. This is an image-association audit; patient IDs remain unknown.

![Dashed lines show the 90% proportion and 0.5 expert-diameter center-error criteria.](disc-geometry.en.png){width=98%}

All 229 images returned locations, but only **169/229 (73.8%)** had an intact crop covering at least 95% of expert-disc area, below the required 90%. The 90th percentile of center error divided by expert diameter was **0.828**, above 0.5. Bosch/Forus/Remidio denominators were 39/24/166, with 32/16/121 adequate crops and five cut crops overall. Subsequent measurements and defocus therefore describe **exploratory predicted-region results**, rather than validated anatomical disc locations.

\newpage

## Matched photographs and paired local defocus

All **1,540** validation/development measurement rows were retained. Both equal-size regions were usable in 1,496 images; 37 lacked a control, and seven predicted-disc crops had inadequate field coverage. Local crops were resized to 128×128 for luminance, green-channel contrast, and log Laplacian variance; whole-image measurements retained the historical padded 320×320 method. Laplacian variance describes high-frequency detail; larger logged values generally indicate greater sharpness, rather than expert assessability.

All 26 original whole-image-q matched pairs had the primary metric. Shared misses minus correct positives had a local log-sharpness difference of **-0.100 [-0.361, 0.154]**, without a clear decrease. Shared misses retain the earlier validation-selected definition: E and R both negative in at least two matched seeds. Defocus and ranking retain update 2,400. Mean paired differences in local luminance, contrast, input-space diameter, and off-disc sharpness were −0.030, −0.020, −1.15 pixels, and −0.206.

Across all 380 development positives, the 26 shared misses had median local sharpness −7.629, versus −7.893 in the other 354; their whole-image q was also higher. This population comparison differs from the matched-pair mean and shows why selection matters. The 26 negative controls had median local sharpness −7.720 and overlapped both positive groups in range.

![Bars show paired 95% bootstrap intervals. Panels have different units; positive defocus effects mean a greater score decrease at the predicted-disc location.](disc-real-and-defocus.en.png){width=98%}

Defocus included **729/773 (94.3%)** photographs: 352/380 positives and 377/393 negatives. Two locations and two strengths produced four variants per image; six frozen checkpoints completed **17,496 variant inferences**. Circular soft masks shared radius, total weight, and Gaussian settings. Each model's 16 original-image anchors exactly matched archived scores, with maximum difference **zero**. CPU normalization and archived batch membership preserved the original inference procedure.

At sigma=2 pixels, logit(off-disc score)−logit(predicted-disc score) was **E 0.408 [0.272, 0.544], R 0.518 [0.316, 0.717]**. Weak effects were E/R 0.241/0.151, with the same direction. However, the strong predicted-disc region also lost **0.065 [0.020, 0.109]** more actual log sharpness. Together with failed geometry acceptance, this supports only a predicted-region effect under equal Gaussian settings.

Strong E defocus caused predicted-disc/off-disc positive-to-negative transitions of 18/12, 31/19, and 31/13, with denominators 308, 313, and 305 originally positive eligible referable images. Among 377 eligible reference negatives, post-defocus false positives were 21/18, 19/18, and 14/17; original counts were 17, 22, and 17.

\newpage

## Exactly 78 slots: no local-quality gain

E and its disease threshold remain fixed. Baseline error risk uses threshold-centered disease log odds z, abs(z), and z². Alternatives add q_eyeq, three whole-image metrics, three predicted-disc metrics, three off-disc metrics, or q plus predicted-disc metrics. Median imputation, scaling, and C=1 logistic regression use val only, targeting any referral error. Every method ranks all 773 development images and selects exactly 78, breaking ties by sample ID.

| Scheme | Mean misses captured | Mean false positives captured | Mean AP |
|---|---:|---:|---:|
| Disease scores | 25.67 | 6.00 | 0.378 |
| + whole-image q | 25.33 | 5.67 | 0.386 |
| + whole-image metrics | 23.67 | 5.67 | 0.381 |
| + predicted-disc metrics | 24.67 | 5.67 | 0.370 |
| + off-disc metrics | 23.33 | 5.67 | 0.356 |
| q + predicted-disc metrics | 24.33 | 5.67 | 0.370 |


Average precision (AP) measures identification of all historical errors across the risk ordering. Misses are considered against 380 reference positives and false positives against 393 negatives. Captured historical errors are list entries, not proof that readers will correct every case.

![Solid points show three-seed mean differences, bars shared-group bootstrap intervals, and hollow points the individual seeds.](disc-ranking.en.png){width=98%}

Predicted-disc metrics changed misses captured by **−1.00 [−3.00, +1.67]**, with seed differences **−1, −5, +3**; mean false-positive capture changed by −0.33. Differences versus whole-image/off-disc metrics were +1.00 [−1.67, +2.67]/+1.33 [−2.00, +3.67], without a clear advantage. Adding predicted-disc metrics when q was already present gave **−1.00 [−3.00, +2.00]**.

Twenty development images lacked a usable region pair, including 13 positives and no shared misses; all remained in the primary denominator. Restricting evaluation to 753 images with both regions, while retaining the same validation fits and selecting 76 images, gave predicted-disc minus baseline **−1.33 [−3.33, +1.67]**, preserving the conclusion.

All methods and seeds share **2,000 association-group resamples**. Each resample selects the ceiling of 10% of its photo count, then averages the three fixed seeds equally. Intervals use the 2.5th and 97.5th percentiles and describe current development-sample variation, keeping trained seeds and validation fits fixed. Matched-photograph resampling preserves complete pairs and connections through either member's association group.

\newpage

## JustRAIGS features: availability assessment completed

The official CSV passed MD5 verification and contains 101,423 rows. The initial filename-only join could not connect local renamed images. This round recovered official TRAIN identifiers through **previously confirmed same-photo association edges**, rechecking original and local file hashes. Ten candidate photographs yielded **eight matched boundary positives** after two sharing an official identifier were isolated; 1,530 remained unmatched and two ambiguous duplicates. No new fellow-eye link crossed val/boundary roles.

Official rules retain graders agreeing with final RG and preserve feature disagreements and missingness. The primary superior-or-inferior rim abnormality was present in six images, explicitly absent in zero, and missing in two. The required 20 association groups per stratum were unavailable. None of the ten other features supported a comparison interval; raw denominators and missing counts were saved. This round establishes **matching feasibility and descriptive availability**, without attributing misses or defocus sensitivity to a specific feature.

Matched positives had median q 0.615 and shared-miss fraction 1/8; the 372 positives without a successful match had q 0.582 and fraction 25/372. Matches reflect the scope of existing original-image audits rather than representative sampling. No additional JustRAIGS image archive was acquired to expand this round.

## Close the experiment using the prespecified criteria

| Decision | Outcome |
|---|---|
| Independent geometry | Failed crop coverage and center-error criteria |
| Benefit with 78 slots | Failed two additional mean misses, positive interval, and no losing seed |
| Matched-image plus defocus mechanism | Matched interval crosses zero; simulated effect also depends on geometry and actual sharpness dose |
| Primary JustRAIGS feature comparison | Descriptive audit complete; no explicitly absent control stratum |
| Disease retraining or independent disease testing | Do not advance this frozen approach |

Training, acquisition, auditing, measurement, inference, analysis, and checks are complete. **Training completion and a simulated effect do not establish a useful local disease branch.** A different locator or resolution approach would need a new protocol and unused geometry acceptance data; it is not a pending step of this frozen experiment.

Twenty-five tests passed. Configuration, checkpoints, per-image data, risk scores, original reruns, shared bootstrap weights, and commands are archived. Core denominators and intervals can be recomputed. Historical training reports and pipeline paths were preserved. [Machine-readable results](../../../runs/disc_quality_20261122/completion/summary.json) · [Per-image ranking](../../../runs/disc_quality_20261122/completion/ranking_scores.csv) · [Frozen configuration](../../../configs/disc_quality_20261122/protocol.json).
