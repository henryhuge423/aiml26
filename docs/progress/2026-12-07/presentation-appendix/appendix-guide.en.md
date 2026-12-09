---
title: "GlauCoDoc: presentation appendix guide"
date: "December 7, 2026"
---

The final presentation now has 17 slides. Eight English appendix slides follow the original nine-slide presentation and use its white background, green palette and Arial typography. Each appendix slide includes bilingual speaker notes with source paths. The original slide contents, speaker notes, media and animation parts are preserved byte for byte. The earlier deck and matching PDF are retained in `archive/presentation_versions/2026-12-07/pre-appendix/`.

## Slides 10–11: data and evaluation

The frozen `expanded_20261113` disease release contains 24,491 photographs. Positive labels retain each source's glaucoma or referral definition; these counts describe images rather than patients. KEH contributes optic-disc crops. Training includes AIROGS-light-v2, LAG, ODIR-5K, Kaggle eye diseases, KEH, Chákṣu, GRAPE, BEH, FIVES and six smaller sources.

| Role | Images | Positive images |
|:--|--:|--:|
| Training | 15,480 | 6,405 |
| Model validation | 2,046 | 823 |
| Rule development | 2,053 | 814 |
| Internal and added held-out tests | 3,470 | 1,292 |
| ACRIMA external test | 705 | 396 |
| HYGD external test | 737 | 540 |

File and RGB-pixel hashes, known patients and confirmed image families establish linked groups. The release audit reports zero cross-role group crossings. Patient independence can be established only where identifiers exist. Quality supervision is separate: FIQS and EyeQ support quality models, while disease training contains 72 real poor-quality positives from FIVES and MSHF, whose quality definitions differ.

The 6,965-image clean Disease evaluation combines rule development, internal/added tests, ACRIMA and HYGD: 3,042 positive and 3,923 negative images from 17 sources. It is a pooled evaluation, not wholly independent reserved testing. CoFe and ArcNet use a separate 6,217-image, 18-source replay cohort. Removing the 1,004-image G1020 mirror leaves 5,213 images. Real-pair consistency is assessed on 18 HRF defocus pairs and 120 Real Fundus low/high-quality pairs.

## Slides 12–13: architecture and training

Capture analysis localizes the optic disc with a 224-pixel EfficientNet-B0 segmentation model. It was trained on 414 Chákṣu images and selected at epoch 29 of 30 using 103 held-out images, with validation soft Dice 0.9667. Four local regions supply 28 image features. The workbench predicts detail gain for refocus, exposure and framing adjustments and ranks same-eye photographs.

The separate task-value policy estimates the expected reduction in Brier loss, $(p-y)^2$, after an adjustment. It combines local features, the current disease logit and a 1,280-dimensional image embedding reduced to 32 principal components fitted within training. Six input/target combinations, three actions and three seeds produce 54 candidate regression heads; the selected policy averages nine heads. Each fits 150 gradient-boosting iterations. The 767 policy-training photos produce 3,068 degradation scenarios and 24,544 cumulative action states. Internal selection uses 536 candidate-training and 231 evaluation photos before refitting on all 767.

The robust offline reader combines an EfficientNet-B0 global score with a ResNet-50 residual encoder. Global and residual embeddings contain 1,280 and 2,048 features. Both project to 256 dimensions; their interaction and five metadata inputs feed the fusion head. Its output is bounded:

$$\Delta=2.5\tanh(\mathrm{raw}/2.5),\qquad p=\mathrm{sigmoid}(z_0+\Delta).$$

The current routing uses ResGlobal for valid localization and ResDisc for fallback; in fallback the disc branch receives the full image. The update bound preserves the binary call when $|z_0-\mathrm{logit}(\tau)|\geq2.5$; it does not guarantee correctness. Robust B0 uses the validation-selected +600 update of 1,200 additional updates. Both robust residual branches use update 1,000 of 1,000. Their paired-degradation training uses clean/degraded consistency weight 0.25 and residual-square penalty 0.015 on 15,480 training photos with 2,046 validation photos.

## Slides 14–16: experimental results

Reserved AIROGS testing uses 770 images, equally divided between referable and nonreferable, with no overlap of known groups with policy training or development. Its fixed classifier threshold is 0.599103. At 462 simulated retakes per policy, single-action screening value reduces errors from 152 to 136. Sequential screening value reduces errors from 144 to 108, with a paired association-group bootstrap 95% interval of [−53, −20] for the error difference. Misses fall from 127 to 83 while false positives rise from 17 to 25. Sequential task value adjusts 354 images versus 404 for detail value. Actions remove their corresponding local synthetic defect; these results do not measure a physical retake's success rate.

The robust screening experiments use the shared threshold 0.735071, selected at 95% specificity on the 2,046-image validation set. On the pooled clean Disease evaluation, the robust adaptive reader achieves AUROC 0.9614 and Brier 0.0786. A separate ROC sweep gives sensitivity 81.0% at at least 95% specificity; the fixed-threshold operating point is 84.8% sensitivity and 93.3% specificity. At the fixed threshold, errors decrease from B0's 1,412 to 1,260 on CoFe and from 1,848 to 1,634 on ArcNet, with no retakes. Mirror-excluded robust AUROC is 0.9098 and 0.8572 respectively. Slide 15 takes all values directly from the result JSON, using consistent rounding.

Specialist triage uses the same 6,965 clean images and 697 reviewed image slots. A simulated reader with 85% sensitivity and 95% specificity replaces the AI call on reviewed images. Borderline-negative priority changes expected misses from 463 to 227.6, sensitivity from 84.8% to 92.5%, and specificity from 93.3% to 92.8%. Two-sided uncertainty yields 88.0% sensitivity and 95.8% specificity. Fractional counts are expectations, and the 10% budget describes images rather than demonstrated patient workload or clinical reader time.

## Slide 17: real pairs and practical validation

The real-pair comparison uses Robust ResGlobal versus B0. A flip means different calls on two photographs of the same eye, not a confirmed diagnostic error. HRF flips change from four to two at threshold 0.5; at 0.735 both models have six. Real Fundus changes from ten to fifteen at 0.5 and two to six at 0.735. These mixed findings support a prospective study with recorded actions and masked clinical labels.

The tested four-thread CPU runs B0 plus the residual reader in 102.6 ms per image. This excludes capture, localization, the complete quality pipeline and cold start. New-site validation should freeze the model and threshold, record actual retake actions, and measure missed cases, false referrals, operator time, persistent ungradability and completed referrals. A timed reader study is needed to assess specialist allocation.

## Sources and delivery

Primary records:

- Data: `data/prepared/expanded_20261113/release.json`.
- Retakes: `runs/task_capture_test_20261201/evaluation-summary.json`.
- Screening: `runs/robust_certifiable_20261202/five-benchmark-audit.json`.
- Review: `runs/robust_certifiable_20261202/human-review-triage-summary.json`.
- Workbench: `configs/robust_workbench_20261203/app-models.json`.

AUROC measures how well the model ranks positive images above negative images; higher is better. Brier measures mean squared score error; lower is better. A logit is the log odds of the model score. The December 1 acquisition report and December 3 project review supply context. Speaker notes retain exact paths.

Build source: `tools/append_presentation_appendix_20261207.py`. Delivery includes the full PPT and matching PowerPoint-exported PDF, this guide in English and Chinese Markdown/PDF/LaTeX, appendix previews, and a verification record. All appendix slides and both guide PDFs were reviewed before delivery.
