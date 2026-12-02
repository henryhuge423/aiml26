# Improving screening value with limited capture budgets: task-directed fundus acquisition

December 2, 2026 · [中文](multiview-acquisition.zh.md) · [English PDF](multiview-acquisition.en.pdf)

**Research direction: obtain more diagnostic information from a limited number of captures.** The system predicts screening benefit from adjusting focus, illumination or reflection. After receiving another photograph, it combines the observations already obtained and reallocates the next capture. Camera actions, disease evidence and screening decisions form a trainable workflow.

## Completed progress

This round extracts and uses all **15,480 photographs from 15 disease training sources** to fit three diagnostic evidence models. Acquisition fitting uses **1,882 original validation photographs, two partial-correction conditions and 3,764 episodes**. Each episode supports **16 observed histories**, retaining action order and the photographs seen along the way. Evaluation uses the existing **6,217-image, 18-source** cross-source cohort.

Previously, local-degradation replay on 770 reserved AIROGS test photographs yielded 108 errors with sequential task value and 144 with detail value, at the same 462 additional captures. This round extends the study to partial correction, action failures, persistent haze and the information retained in earlier photographs.

The method centers on **diagnostic value of actions**: classification consequences directly supervise camera-action learning, while sequential observations and disease, quality and geometric information from different datasets support evidence acquisition. Capture budgets determine available opportunities directly.

At the same 3,735 additional captures, the new diagnostic head with detail actions changes errors from 1,884 to 1,705 under persistent haze and from 1,378 to 1,409 under partial correction. This comparison includes both diagnostic learning and the threshold change. Within the new model, observed-history fusion yields five fewer and 16 more errors, respectively. The useful development direction currently centers on diagnostic representations and action objectives, while fusion remains a component to improve.

The separately trained backbone makes **122 fewer errors under partial correction and 150 fewer under persistent haze** on the same 6,217-image first observations at a common 0.5 threshold and no retakes. It improves diagnostic representations under degradation; action learning determines how additional capture resources are used.

Within the same fusion model, training actions directly on classification errors changes partial-correction errors from **1,404 to 1,372** at the same 3,735 additional captures. Increasing miss weight also changes the balance of misses and false positives. This directly advances task-directed acquisition in this round.

\newpage

## Equal captures: diagnosis, memory and actions

Each condition evaluates the same 6,217 photographs. Source-specific allocations provide roughly 0.6 additional captures per photograph, totaling **3,735 captures**. New evidence models use a common probability threshold of 0.5; prior models retain 0.599103. The first two rows describe the previous system. The remaining rows compare evidence and actions within the same new model.

| Policy | Partial correction: errors (misses / false positives) | Persistent haze: errors (misses / false positives) |
|---|---:|---:|
| Prior model + detail | 1378 (647 / 731) | 1884 (1508 / 376) |
| Prior model + task | 1327 (610 / 717) | 1883 (1485 / 398) |
| Current view + detail | 1409 (559 / 850) | 1705 (881 / 824) |
| Mean probability + detail | 1413 (557 / 856) | 1734 (897 / 837) |
| Evidence fusion + detail | 1404 (542 / 862) | 1721 (869 / 852) |
| Current view + task | 1409 (562 / 847) | 1712 (909 / 803) |
| Evidence fusion + task | 1394 (547 / 847) | 1752 (921 / 831) |

![Classification error at matched capture budgets; each condition uses 6,217 cross-source photographs.](budget.en.png){width=99%}

- **Fusion under the same queue**：partial correction -5 errors; 95% interval [-0.37, +0.21] percentage points; persistent haze +16 errors; 95% interval [-0.16, +0.64] percentage points.

- **Action value after fusion**：partial correction -10 errors; 95% interval [-0.63, +0.29] percentage points; persistent haze +31 errors; 95% interval [+0.00, +1.02] percentage points.

- **Combined memory and action learning**：partial correction -15 errors; 95% interval [-0.70, +0.19] percentage points; persistent haze +40 errors; 95% interval [+0.11, +1.18] percentage points.

Differences are candidate minus control; negative values mean fewer errors. Paired intervals resample known image-association groups 2,000 times with fixed allocations. The three new evidence strategies under detail-directed actions share exactly the same per-image acquisition order.

\newpage

## Learning capture allocation for explicit screening objectives

An additional **18 action regression heads** predict reductions in “miss weight × misses + false positives,” with a continuous Brier term weighted by 0.1. Weights 1, 2 and 4 specify three research objectives. Evidence models, probability thresholds and total capture counts are fixed; the action-value objective changes.

| Evidence / miss weight | Partial correction: misses / false positives | Persistent haze: misses / false positives |
|---|---:|---:|
| Current view / 1 | 553 / 832 | 905 / 818 |
| Current view / 2 | 537 / 872 | 878 / 856 |
| Current view / 4 | 527 / 898 | 856 / 908 |
| Evidence fusion / 1 | 565 / 807 | 937 / 790 |
| Evidence fusion / 2 | 547 / 859 | 912 / 837 |
| Evidence fusion / 4 | 525 / 864 | 884 / 867 |

![Misses and false positives at the same 3,735 additional captures. Numbers indicate miss weights; each condition uses 6,217 photographs.](cost-tradeoff.en.png){width=98%}

For fusion, actions trained on equal-weight classification errors reduce partial-correction errors from detail allocation's **1,404 to 1,372**, a difference of 32; the paired 95% error-rate interval is [−1.04, −0.03] percentage points. Under persistent haze, errors change from 1,721 to 1,727. Raising miss weight from 1 to 4 changes fusion misses from **565 to 525** and **937 to 884**, while false positives change from 807 to 864 and 790 to 867, respectively.

Capture models can therefore respond to an explicit screening objective and change the allocation of misses and false positives at fixed resources. Weights are adjustable research settings. Results retain all three weights, both evidence strategies and five budgets.

\newpage

## Roles of the available datasets

| Disease source | New evidence fitting | Action fitting | Acquisition evaluation |
|---|---:|---:|---:|
| ACRIMA | 0 | 0 | 705 |
| ODIR-5K | 2,185 | 277 | 330 |
| Kaggle Eye Diseases | 955 | 144 | 133 |
| AIROGS-Light | 7,198 | 767 | 768 |
| AIROGS original RG | 3 | 0 | 0 |
| BEH | 200 | 33 | 67 |
| CHAKSU | 517 | 0 | 0 |
| CRFO | 43 | 0 | 13 |
| FIVES | 176 | 27 | 145 |
| Fundus-AVSeg | 21 | 0 | 15 |
| GRAPE | 317 | 0 | 108 |
| HRF | 16 | 0 | 6 |
| HYGD | 0 | 0 | 737 |
| KEH | 918 | 153 | 305 |
| LAG | 2,887 | 481 | 963 |
| LES-AV | 14 | 0 | 4 |
| MSHF | 30 | 0 | 9 |
| PAPILA | 0 | 0 | 420 |
| Glaucoma mirror | 0 | 0 | 1,004 |
| RIM-ONE DL | 0 | 0 | 485 |
| **Total** | **15,480** | **1,882** | **6,217** |

Disease sources retain their label definitions: AIROGS labels referral need, while other sources include glaucoma diagnosis and optic neuropathy. Inverse-square-root source-class sampling lets smaller sources contribute to updates. PAPILA, ACRIMA, HYGD, RIM-ONE DL and the mirror corpus provide evaluation. Chaksu contributes disease training photographs and disc contours.

Quality and geometry provide additional supervision. Existing models use FIQS human quality scores and EyeQ grades. The 100 FunPiQ pixel annotations train the frozen quality features used in this fusion model. Chaksu disc localization uses 414 fitting and 103 selection photographs, with 229 separate geometric evaluation photographs. The 60 Real Fundus pairs provide existing quality-ranking calibration; 18 HRF pairs provide cross-source ranking replay. Eight reliably matched JustRAIGS photographs retain structural signs for interpreting regions of interest.

The GFID / Harvard copy matches official KEH files and is used under KEH. The original 5,000-image AIROGS candidate pool shares the Light parent source; three retained independent RG photographs enter disease training. Copy releases and original-image pools retain their source identities and image counts.

\newpage

## What the new backbone does on degraded first observations

After 1,200 additional training updates, the selected additional update **600** runs on the same 6,217-image, 18-source degraded first observations, with **no additional captures**. Training uses analytic full-field blur, illumination, reflections and persistent colored haze. This table evaluates the CoFe / ArcNet authors' replay scenarios.

| Threshold rule / backbone | Partial: errors (misses / false positives) | Haze: errors (misses / false positives) |
|---|---:|---:|
| Common 0.5 / prior | 1505 (666 / 839) | 1885 (1309 / 576) |
| Common 0.5 / new | 1383 (685 / 698) | 1735 (1012 / 723) |
| Validation calibration / prior | 1468 (779 / 689) | 1960 (1542 / 418) |
| Validation calibration / new | 1394 (1006 / 388) | 1825 (1511 / 314) |

![Misses and false positives on the same first observations after calibration to original validation negatives' 95th percentiles; each condition uses 6,217 photographs.](robust-first-view.en.png){width=98%}

Each backbone is calibrated to the original AIROGS validation negatives' 95th percentile: 0.599103 for the prior model and **0.714355** for the new one. Only original validation photographs fit thresholds. New-minus-prior calibrated error counts are **-74 and -135**. Common 0.5-threshold results also show the roles of representation and calibration.

This training line provides new diagnostic representations. Acquisition comparisons in this report use the prior fixed backbone and new evidence model; subsequent work extracts action features from the new backbone and trains capture value.

\newpage

## Method and developing contribution

Disease representations, probabilities and pixel quality describe each observation. The fusion network reads current and mean observed representations, the range and dispersion of observed predictions, and attempted actions. Dropping past photographs with probability 30% during fitting lets the same network support a current-only comparison.

An internal 30% association-group holdout selects update **400** by mean source-specific Brier loss, followed by three-seed fitting. Brier is the squared difference between a probability and its label. Acquisition regressors learn three-fold group-out-of-fold Brier reductions from adding an observation. At inference, only already acquired photographs enter the model; predicted benefit ranks the next capture.

A separate training line completed **1,200 additional updates**, initialized from the prior disease model at update 2,400. It uses clean/degraded pairs from the 15,480-image training split and selects on the original 2,046 validation photographs. The selected checkpoint is additional update **600**; the final checkpoint is additional update 1,200. On the same clean validation photographs, mean Brier across 14 sources changes from the prior model's **0.0839** to **0.0599**, weighting each source equally. This model supplies a new backbone for subsequent acquisition feature extraction.

Acquisition results use partial-correction replay generated with the CoFe / ArcNet authors' code on the previously evaluated cohort. The separate backbone line validates on the original clean validation photographs. These results describe acquisition policy and disease training, respectively. The next step connects the new robust representations to the same acquisition workflow and extends the study to more real same-eye photographs, measuring how diagnostic value accumulates across captures.

The paper can center on **diagnostic-information-driven active photography**: disease labels teach which evidence matters, quality labels describe obscured information, acquisition models learn how to obtain it, and evidence fusion retains observations whose capture cost has already been paid. Fundus quality feedback and dynamic feature acquisition provide context; the concrete study concerns fundus camera actions and their effects on screening decisions.

Related work: [fundus quality feedback, Wang et al., 2025](https://doi.org/10.1038/s41598-025-10859-5); [dynamic feature acquisition, Kachuee et al., 2019](https://doi.org/10.1109/TNNLS.2018.2880403); [CoFe-Net](https://arxiv.org/abs/2005.05594); [ArcNet](https://github.com/liamheng/Annotation-free-Fundus-Image-Enhancement).

[Runbook](../../../operations/multiview-acquisition-runbook.en.md) · [Complete results](../../../../runs/multiview_acquisition_20261202/evaluation-summary.json) · [Per-image verification](../../../../runs/multiview_acquisition_20261202/verification.json)
