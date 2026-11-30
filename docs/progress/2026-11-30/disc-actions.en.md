# When is it worth another look at the optic disc?

November 30, 2026 · Glaucoma screening feasibility study · [中文](disc-actions.zh.md)

**Keep the optic disc in the project and test whether one more same-eye capture restores a previously unreadable rim or cup.** Additional local detail reproduced expert-marked disc pixels more faithfully. On a separate cohort with glaucoma labels, the existing classifier performed better when the same bandwidth was available for transmitting the whole photograph. The next experiment should measure what a reader can recover after a specific capture action.

### Can local quality identify classification errors?

On November 22, the locator met the crop criterion on 169 of 229 Chákṣu photographs with expert outlines (73.8%, target 90%). On 773 AIROGS-light-v2 development photographs with 78 review slots, adding predicted-disc measurements captured one fewer historical miss on average (paired interval −3.00 to +1.67). That result leaves the value of correctly located disc detail open. [Previous geometry and disease study](../2026-11-22/disc-experiment-results.en.md)

We recomputed error-detection AUROC from the archived per-image rankings. Chance ordering gives 0.5. Whole-image quality alone reached **0.532**, and predicted-disc sharpness alone reached **0.500**. Error risk fitted from the disease score reached **0.881**. Adding whole-image quality gave **0.880**. Further adding local luminance, contrast and sharpness gave **0.879**, an increment of **−0.0015** with a paired 95% interval of **[−0.0049, +0.0020]**. Keeping the lowest-risk 695 of 773 photographs left 34.7 and 35.7 errors on average for the latter two policies.

![Classification error among photographs retained at five coverage levels. Each curve averages three fixed training seeds.](risk-coverage.en.png){width=94%}

The 10th, 50th and 90th percentiles of whole-image quality were 0.340, 0.643 and 0.843. Predicted-disc log sharpness had percentiles of −8.70, −7.74 and −6.99. These scores use different scales, and whole-image versus local sharpness uses different spatial resolutions. Testing the restricted-quality-range explanation requires blinded rim and cup gradability ratings on both this cohort and a consecutively acquired field sample.

\newpage

## What does an 8 KiB transmission preserve?

The uniform packet carries a 320-pixel JPEG. The regional packet carries a 192-pixel thumbnail and a JPEG crop from a 512-pixel canvas, approximately two disc diameters across. The tile receives up to 40% of available bytes and the thumbnail uses the remainder. The 8,192-byte per-photo ceiling includes a 16-byte header. The receiver reconstructs the image from the packet. This budget represents a simulated link.

**Expert contours isolate fidelity inside the true disc.** For the 229 Chákṣu geometry-evaluation photographs retained after image-association screening, we used the majority expert mask and calculated mean absolute RGB error on the 512-pixel reference canvas (0–255 intensity units). Mean disc error changed in the same direction for all three cameras. [Dataset and annotations](https://pmc.ncbi.nlm.nih.gov/articles/PMC9898274/)

| Packet | Mean bytes | Inside-disc error | Outside-disc field error | Lower disc error than uniform |
|---|---:|---:|---:|---:|
| Uniform whole image | 7,986 | 3.03 | 1.74 | Reference |
| Thumbnail + expert disc | 7,994 | 2.13 | 2.01 | 229/229 |
| Thumbnail + predicted region | 7,992 | 2.18 | 2.02 | 223/229 |

Expert placement reduced mean disc error by about 30% while increasing error elsewhere in the fundus. Even partial overlap may improve this pixel metric. The 223/229 result measures fidelity. Grading a rim notch requires a separate reader endpoint.

**Disease performance was evaluated on different photographs.** AIROGS-light-v2 provided 767 validation photographs for fitting and thresholds, plus 773 development photographs (380 referable, 393 nonreferable). Each EfficientNet-B0 seed used the frozen checkpoint at update 2,400. All methods shared the same images. Twenty images without a valid pair of local and control regions reverted to uniform encoding. Counts below average three seeds at each seed’s original 95th-percentile validation-negative threshold.

| Input to frozen classifier | Mean bytes | Misses / 380 | False positives / 393 | Disease AUROC |
|---|---:|---:|---:|---:|
| Original image | — | 46.3 | 19.3 | 0.976 |
| Uniform whole image | 8,078 | 17.7 | 115.0 | 0.929 |
| Regional packet, base only | 4,994 | 16.7 | 195.3 | 0.867 |
| Identical base + predicted disc | 8,108 | 20.7 | 173.0 | 0.876 |
| Thumbnail + equal-size off-disc tile | 8,104 | 21.7 | 163.3 | 0.879 |

Adding the disc tile to its own base corrected 34.7 errors and introduced 16.3, a net reduction of **18.3** (95% interval 9.3–28.3), with 4.0 additional misses. Compared with uniform encoding at the same ceiling, the disc packet produced **61.0 extra errors** (48.0–74.4). Compared with the off-disc packet it produced 8.7 extra errors (−1.3 to +19.0), leaving anatomical specificity unresolved. Recalibrating each codec on its validation negatives gave 151.0 misses and 18.0 false positives for uniform versus 202.7 and 22.7 for disc packets.

\newpage

## Which decision can use quality?

**Choosing between two real captures.** We located the predicted region in both photographs of 60 previously explored Real Fundus replay pairs and 18 cross-source HRF same-eye pairs. Both local sharpness estimates were available for every pair. The sharper predicted region selected the reference better image in **60/60 and 17/18** pairs. Whole-image sharpness made identical choices on every pair. The learned whole-image score selected **60/60 and 16/18**. HRF mainly represents sharpness defects. The earlier absolute threshold calibrated on Real Fundus rejected all 18 HRF reference better images. These pairs establish a useful selection benchmark. They lack linked glaucoma outcomes and operator actions. [HRF data description](https://www5.cs.fau.de/research/data/fundus-images/) · [Previous capture and cost study](../2026-11-29/capture-feasibility.en.md)

**Calling a second model for one in five images.** On the validation set we fitted a ridge regression to the observed reduction in errors when switching from EfficientNet-B0 to ResNet-50. Each policy switched exactly 155/773 development images. A disease-score-only policy yielded 40.0 misses and 18.3 false positives. Adding local quality and predicted diameter gave 40.3 and 20.0, or **2.0 additional total errors** (−2.7 to +7.0). The first model alone yielded 46.3 and 19.3, and universal second-model use yielded 47.3 and 18.7. A dedicated high-resolution disc branch and on-device latency remain untested.

**Choosing which packet to send.** The selector used an on-device disease score for the original photograph. It sent a disc packet when a validation-fitted ridge regression predicted an error reduction over uniform encoding. Adding local features to the disease-score selector changed the error count by **−0.3** (−3.0 to +2.7). Compared with sending all images uniformly, the change was **+1.7** (−2.0 to +5.7). Both routing experiments used fixed regularization. Their exploratory utility gives equal weight to missed cases and false positives. A field study should explicitly constrain misses.

The November 29 cost replay illustrates what a field study needs to measure. Suppose expert review costs 10, one repeat costs 1, a successful repeat leaves residual loss 2, and a failed repeat goes to expert review. A repeat beats immediate expert review when its success probability exceeds 1/(10−2), or 12.5%. Immediate classification remains a third candidate. A dataset constructed to include a better photograph in every pair cannot estimate this field probability.

\newpage

## The next validation

1. **Disc gradability and one repeat capture (suggestions 1 and 2).** Shuffle the existing 78 pairs’ individual photographs and hide model scores and reference quality. Two readers independently grade full disc coverage, visibility of superior and inferior rim and cup boundary, and reason for uncertainty. Count both unreadable-to-readable and reverse transitions per eye. Compare whole-image sharpness, regional selection, and collecting both images. Report agreement and source-specific paired intervals. Estimate field success from consecutive attempts, including failed repeats.
2. **Artifact guidance and three actions (suggestions 3 and 4).** Start with two verifiable prompts, recenter after a truncated disc and refocus after local blur. Allow multiple causes and separately record persistent opacity. Log eye, device, operator, action, time and outcome, allowing one repeat. Compare immediate classification, classification or expert review, and one repeat as a third option. Tabulate repeats, expert reviews, final misses and false positives per 100 people across relative cost scenarios. Compare guided versus usual repeats to identify the effect of the prompt.
3. **Multiple captures and super-resolution (suggestion 5).** Use best single same-eye image and mean prediction as baselines. Only 4/12 prior pairs met registration criteria. Pixel fusion requires independent agreement at rim and vessel landmarks. Fellow-eye information can inform a patient-level referral decision while preserving each eye’s anatomy.

The proposed contribution is to predict which action restores which unreadable structure under a one-repeat limit. Compare net recovery against simple sharpness, then evaluate misses at equal review burden. A null paired reader result would justify closing this approach. Prior studies have examined glaucoma-specific gradability and compression effects on cup-to-disc assessment. [Chuter et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC10829806/) · [Beauregard et al.](https://pubmed.ncbi.nlm.nih.gov/10793995/)

For a transmission-first experiment, randomly present uniform whole frames, thumbnails plus expert tiles, and thumbnails plus predicted tiles on the same display. Measure agreement with the high-resolution reference on rim grading, and record peripheral findings lost. Separate versions of the same eye across reads, mask encoding labels and compare outcomes within eyes. If expert placement fails to improve target-structure gradability at the same byte ceiling, close this codec experiment. If it helps, test whether the automatic locator preserves the gain.

**Reader material is ready.** The [grading instructions](reader-instructions.md) accompany 156 anonymized native-resolution photographs and two response sheets in different orders. The pairing key is stored separately. The [preparation script](../../../tools/prepare_capture_readers_20261130.py) verifies decoded pixel equality. Before reading, lock the primary endpoint as both superior and inferior rim gradable (both Y). Count N and U as not meeting this endpoint and report missing ratings separately. Tabulate positive and reverse transitions by source and reader, and report disagreements. Reference poor-to-better ordering does not establish capture chronology. Expert ratings are pending.

### Reproduction and uncertainty

Disease comparison intervals use 2,000 paired resamples of 772 known association groups with seeds, fits and realized selections held fixed. Patient identities are incomplete. Reserved disease-test inference was zero. Original reruns differed from archived scores by less than 0.00004 with no changed calls. Run the [image experiment](../../../tools/disc_transmission_20261130.py) with geometry, disease and pairs, then the [analysis](../../../tools/analyze_disc_actions_20261130.py). [Summary and intervals](summary.json) · [Per-seed decisions](decision-metrics.csv) · [Capture pairs](capture-disc-pairs.csv)
