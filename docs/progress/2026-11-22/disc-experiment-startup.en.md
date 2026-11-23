# Optic-disc quality experiments: plan review and first locator training

November 22, 2026 · [中文](disc-experiment-startup.zh.md) · [English PDF](disc-experiment-startup.en.pdf)

## Current assessment

**The first automatic optic-disc locator completed 20 epochs and 340 optimizer updates on 517 photographs. Epoch 20 is frozen.** Whether local quality helps capture historical referral misses still requires independent geometry acceptance, matched photographs, local defocus, and equal-capacity ranking. This round completed sample freezing, archived disease-prediction verification, label auditing, and locator training.

The [November 21 synthesis](../2026-11-21/research-synthesis.en.md) and all six bilingual main files match their archived delivery hashes. Each disease architecture already has three matched seeds; the primary comparison uses update 2,400. On the same **773 AIROGS development photographs** with 78 review slots, mean misses outside the review list were 27.3 for E uncertainty, 12.7 for E negative-call priority, and 7.3 for two-model negative-call priority. E denotes EfficientNet-B0. These counts describe historical errors outside the selected list; final errors after review also depend on reader judgments.

Whole-image quality has not added a stable benefit. The [November 22 implementation plan](../../superpowers/plans/2026-11-22-optic-disc-quality-justraigs.md) therefore asks whether whole-image statistics dilute local information before investing in higher-resolution or disc-crop disease models. This order follows the existing evidence. A locator identifies where the optic nerve leaves the eye; sharpness metrics describe pixels; JustRAIGS features describe structural findings used by experts for referral. Each has a separate role.

## Frozen analysis population

| Data role | Photographs | Purpose |
|---|---:|---|
| AIROGS model validation, val | 767 | Disease thresholds, feature transformations, ranking fits |
| AIROGS rule development, boundary | 773 | Retrospective evaluation; 380 positives, 393 negatives |
| Chákṣu project-training subset | 517 | Disc center and diameter regression |

The release remains **expanded_20261113**. Manifest and release SHA-256 hashes were checked. All six disease-prediction sets were verified across their original sources by sample, source, label, and association group before filtering AIROGS. Known validation and development association groups do not cross roles. Each architecture and seed uses the validation-negative 95th percentile (higher) as its threshold, calls positive strictly above it, and retains q_eyeq as the whole-image quality score. This round performed **zero** reserved disease-test inferences.

\newpage

## Source amendment and completed training

AutoMorph's public configuration names GAMMA_REFUGE/training, but provides no image-level training roster sufficient to audit overlap with protected project roles and geometry acceptance data. Its code license is Apache-2.0. REFUGE Download and REFUGE2018 endpoints returned HTTP 403 during this attempt. The frozen protocol records the resulting amendment: use the already-audited Chákṣu project-training subset for the independent contour-training route.

All 517 images belong to official Chákṣu Train and project train. No project val, boundary, or test Chákṣu photographs were used. Targets come from official **Disc/Majority** consensus masks, whose foreground is 255. Camera counts are Remidio 426, Forus 47, and Bosch 44. Only necessary annotation blocks were obtained from the official ZIP using exact HTTP ranges; each member's CRC32 and output SHA-256 were recorded. Every mask matches its photograph's dimensions.

There are 517 known photograph-association groups, with no available patient IDs. Existing image-association exclusions are inherited from the frozen release; new acceptance photographs and available patient relationships still need separate auditing. Because training is dominated by Remidio, geometry acceptance must report camera-specific denominators and failures.

| Setting or record | Actual value |
|---|---|
| Initialization | Project-verified ImageNet EfficientNet-B0 |
| Input and targets | Padded 320×320; normalized center and log(D/320) |
| Budget | 20 epochs; 17 updates per epoch, 340 total |
| Photograph draws | 10,340; the same 517 training images each epoch |
| Optimizer and loss | AdamW; learning rate and weight decay 0.0001; Smooth L1 |
| Seed | 20261122; no additional image augmentation |
| Batch and precision | Effective batch 32; microbatch 8 with accumulated gradients; FP32 |
| Device and time | RTX 3060 Laptop GPU; 136.4 seconds |
| First / final training loss | 0.012387 / 0.001330 |
| Checkpoint rule | Fixed epoch20.pt; no validation-based epoch selection |

Microbatches accommodate the local 6 GB GPU. Batch-normalization statistics are also computed on eight images, so this is not equivalent to a full 32-image forward batch. Training loss measures fit to the three regression targets; it does not measure external localization accuracy or glaucoma detection. Original-coordinate inference checks returned valid locations on six training photographs; one center error was approximately 0.55 expert-disc diameters. Independent geometry acceptance remains necessary.

\newpage

## JustRAIGS audit and next experiments

The official CSV is 9,205,084 bytes and matches Zenodo's published MD5. The actual table contains **101,423 rows: 3,270 RG and 98,153 NRG**. RG means referable glaucoma. Feature interpretation follows the official website: retain graders agreeing with the final RG decision, preserve unresolved feature disagreement as missing, and do not treat zero entries on NRG photographs as confirmed absence.

**None of the 1,540 analysis photographs has a verified JustRAIGS match.** Official labels use identifiers such as TRAIN000000; local filenames use class-specific identifiers such as EyePACS-TRAIN-RG-759. Existing metadata provide no verified crosswalk. Numeric suffixes cannot establish photograph identity. The CSV is available, but usable feature counts remain zero. The present finding is a feasibility and missingness audit; no JustRAIGS image archive was downloaded in this CSV-only round.

The next stages retain the frozen locator.

1. **Independent geometry acceptance.** Acquire and audit at least 100 usable official Chákṣu Test photographs with complete reference contours. At least 90% must yield locations; at least 90% of all acceptance images must have a 2D-wide crop covering at least 95% of expert-disc area; the 90th percentile of center error divided by expert diameter among successful locations must be at most 0.5. This stage is pending.
2. **Freeze regional measurements.** Retain localization and control failures on all 767+773 images. Disc and off-disc crops share dimensions and resizing, excluding background and crop edges. Load the original 26 matched case-control pairs only after complete measurements are frozen. Their groups retain the earlier validation-selected checkpoint definition; the main defocus experiment retains disease update 2,400.
3. **Run three controls.** Matched photographs estimate the association between local sharpness and shared misses. Defocus compares two locations using identical mask geometry and blur settings. Error ranking is fitted only on val and selects exactly 78 of all 773 development photographs. Original-image reruns must differ from archived scores by at most 0.0001 before formal defocus inference. Missing localizations remain in the ranking denominator.

Disc ranking must capture at least two additional historical misses on average versus disease scores alone, with a paired 95% interval above zero, no seed losing misses, and at most one fewer false positive captured on average. After geometry acceptance, either this ranking criterion or directional intervals supporting both matched-image and local-defocus primary effects permits subsequent higher-resolution and crop disease-model training. None of these effect estimates is available in this round.

Ten engineering tests passed, covering complete identifiers, duplicate IDs, missing and disputed features, protected roles, coordinate round trips, and empty or border masks. Training budget, checkpoint hashes, and previous report hashes were independently checked. Original data and historical report paths were preserved.

Artifacts: [evidence snapshot](startup-evidence.json), [frozen protocol](../../../configs/disc_quality_20261122/protocol.json), [completed training](../../../runs/disc_quality_20261122/locator/run_summary.json), and [label audit](../../../runs/disc_quality_20261122/justraigs_audit.json).
