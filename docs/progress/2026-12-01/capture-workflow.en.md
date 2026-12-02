# One retake, local optic-disc quality, and a complete capture workflow

December 1, 2026 · [中文](capture-workflow.zh.md) · [English PDF](capture-workflow.en.pdf)

**This round delivered a working capture and screening prototype, two trained models, and paired recalculation.** Qualified disc crops increased from 169/229 to 221/229. After correcting localization, simple local measurements still did not improve identification of the existing classifier's errors. The application connects real checkpoints to first capture, targeted suggestions, one retake, same-eye selection, readability confirmation, and record export. Expert gradability ratings and the effect of guided retakes in continuous acquisition remain unmeasured.

## What q should measure and decide

The [November 30 analysis](../2026-11-30/disc-actions.en.md) supported selection between same-eye photographs, while whole-image q and local sharpness did not improve disease-error ranking. A previous Real Fundus cutoff, q≥0.7544, rejected all 18 HRF reference better photographs. That cutoff is therefore not used to stop acquisition in this application.

Quality is recorded as separate observations with explicit roles:

1. **Disc location and coverage.** Segmentation locates the disc. A crop approximately two disc diameters wide must remain within the photograph and contain at least 90% fundus foreground for reliable local measurement. This engineering condition is separate from the operator's confirmation that the entire disc is in the field.
2. **Local sharpness.** The logarithm of green-channel Laplacian variance is measured on a consistently resized 128×128 crop. Higher values indicate stronger edge variation under this measurement. Compare it only when both same-eye photographs have reliable local regions. Otherwise, compare both photographs using 320×320 whole-image sharpness. Sharpness alone does not establish structural gradability.
3. **Exposure and visible defects.** Brightness, contrast, dark pixels and clipped highlights support suggestions about focus, framing, exposure or obstruction, alongside the trained defect classifier. Several suggestions may appear, but the classifier was trained on individually injected defects; suggestions do not establish the clinical cause.
4. **Target-structure gradability.** Record Y, N or U for the entire disc, superior neuroretinal rim, inferior rim and cup boundary. The application displays a disease call only when all four are Y. N or U leads to retake or human assessment. A clearly visible abnormal structure can still receive Y.

A defect suggestion or an explicit unreadable rating after the first capture prompts a retake. Missing confirmation first prompts inspection of the original. One additional photograph is allowed, and earlier photographs are retained. Confirmed gradability takes priority, followed by same-eye sharpness; ties retain the earlier image. When the budget is exhausted or the operator finishes with unresolved gradability, the record goes to human assessment. Injected-defect suggestions do not override an operator's positive gradability confirmation.

\newpage

## Training and geometric evaluation

**Segmentation replaced center-and-diameter regression.** The experiment reused 517 previously audited Chákṣu project-training photographs and official majority disc contours. A deterministic split by known image-association group assigned 414 images to training and 103 to validation, with no group overlap. Patient identity remains unknown; this is not evidence of patient independence. The model combines an ImageNet-initialized EfficientNet-B0 encoder with multiscale segmentation layers at 224×224 input resolution. Position, scale and flips were changed jointly for photographs and masks; image brightness was also varied. AdamW used learning rate 0.0002 and batch size 8. The loss combined foreground-weighted binary cross-entropy and Dice overlap loss. Training completed 30 epochs and 1,560 updates.

Selection used mean soft Dice on the 103 held-out images only. Dice measures agreement between predicted and expert regions; values near 1 indicate greater overlap. Soft Dice uses continuous pixel predictions. **Epoch 29 was selected at validation Dice 0.9667; the final epoch 30 reached 0.9633.** Subsequent evaluation used epoch 29.

Geometric evaluation reused the 229 Chákṣu official Test photographs examined on November 22. A qualified crop must remain inside the original image and cover at least 95% of the expert disc. This is repeated development evaluation, not a new independent acceptance set.

| Camera | Images | Previous qualified crops | New qualified crops |
|---|---:|---:|---:|
| Bosch | 39 | 32 | 39 |
| Forus | 24 | 16 | 24 |
| Remidio | 166 | 121 | 158 |
| Total | 229 | 169 (73.8%) | 221 (96.5%) |

The 90th percentile of center error, divided by true disc diameter, fell from 0.8278 to 0.0263. All 229 photographs yielded a location. Eight crops still exceeded the image boundary, all from Remidio. The model passed the original geometric criteria; continuous acquisition on new devices remains to be assessed.

![Left: qualified crops on the same geometric images; the dashed line is the 90% criterion. Right: validation soft Dice on 103 held-out training-cohort images; the marker identifies selected epoch 29.](training-geometry.en.png){width=96%}

**Injected local defects.** Expert-centered 128×128 crops from those photographs were used to generate five versions: unchanged, defocused, darkened, brightened and stripe-obstructed. Unchanged means no added defect, not clinically certified good quality. A gradient boosting classifier used seven brightness and sharpness features, with 2,070 training crops and 515 validation crops held out by the same groups. Balanced accuracy was 99.0%. This measures recognition of the injected defects, not identification of real causes or the effectiveness of suggested actions.

\newpage

## Does corrected localization add useful quality information?

Regional measurements were recalculated for 767 AIROGS-light-v2 validation images and 773 development images. The three EfficientNet-B0 disease seeds retained their update-2,400 checkpoints and existing thresholds; there was no disease retraining. Error-risk models were fitted on the 767 validation images only. Development evaluation included 380 referable and 393 nonreferable photographs, with exactly 78 reviewed per method. Values below are averages across the three seeds. Error AUROC measures whether errors rank ahead of correct decisions; 0.5 represents chance ranking.

| Error-risk inputs | Error AUROC | Misses captured | Total errors after review |
|---|---:|---:|---:|
| Disease score | 0.8809 | 25.67 | 34.00 |
| Disease score + whole q | 0.8804 | 25.33 | 34.67 |
| Disease score + new local measures | 0.8810 | 25.00 | 35.33 |
| Disease score + whole q + new local measures | 0.8801 | 24.00 | 36.33 |
| Disease score + off-disc measures | 0.8764 | 24.00 | 36.00 |

Adding new local measurements captured **1.33 fewer misses** than disease score plus whole q, with paired 95% interval **[−3.33, +0.67]**. Error-AUROC change was −0.00025, with interval [−0.00361, +0.00380]. Intervals used 2,000 resamples of 772 known association groups while holding all three seeds, fits and rankings fixed; they do not include refitting uncertainty. Reserved disease-test inference remained zero.

**This weakens the explanation that correcting localization alone would make simple local quality improve disease-error ranking.** Disc location is useful for capture, but these brightness, contrast and sharpness measurements do not justify retraining a disease branch. Whether structures are gradable and whether an acquisition action can restore them remain separate questions.

### Seventy-eight real pairs and the scope of suggestions

The experiment reused 60 explored Real Fundus pairs and 18 HRF same-eye pairs, each containing a reference poorer and a reference better photograph.

| Rule selecting the reference better image | Real Fundus, 60 pairs | HRF, 18 pairs |
|---|---:|---:|
| Higher whole q | 60/60 | 16/18 |
| Higher whole sharpness | 60/60 | 17/18 |
| New local selection with whole-image fallback | 60/60 | 17/18 |

Both local measurements were available for 57 Real Fundus pairs. Three pairs used whole-image sharpness for both photographs, restoring selection to 60/60. HRF required no fallback. Local quality still showed no advantage over simple whole-image sharpness.

Suggestions appeared on 43/60 reference poorer and 19/60 reference better Real Fundus images; corresponding HRF counts were 13/18 and 1/18. Reference quality is not a label for the true defect cause, so these counts are not artifact-detection sensitivity or false-positive rates. They show why suggestions cannot replace gradability ratings. These pairs lack complete repeated-failure sequences and linked glaucoma reference diagnoses, and cannot estimate onsite retake success or final missed referrals.

\newpage

## Frontend and complete workflow

The application treats one eye as one record: enter acquisition information, upload the first photograph, inspect the disc region and suggestions, record the retake action, compare images, open the original to confirm structures, finish and export. The current interface is Chinese; desktop and mobile widths have been inspected.

![Frontend replay using real same-eye photographs. The reference poorer image is on the left and the better image on the right. Green boxes show automatically located regions. Operator confirmations have not yet been entered, so the page shows pending human assessment.](frontend-retake.png){width=96%}

The backend retains photographs, operator observations, actions, timestamps, quality measures, model scores and checkpoint hashes. Records bind subject, eye and device. The second upload must identify the retake action; a third upload is rejected. Closed records cannot accept new images or edited confirmations. A worse retake may leave the first image selected. Refresh restores the current record, and JSON export preserves every attempt.

Real local models are connected: this round's epoch-29 segmenter and defect classifier, the formal_v3 validation-selected whole-q checkpoint, and the seed-20261115 disease model at update 2,400. Its threshold, 0.599103, is the negative-score 95th percentile on 767 AIROGS validation photographs. This research threshold is not onsite population calibration, and model scores are not disease probabilities.

Run `./tools/serve_capture_app.ps1` from the project root, then open <http://127.0.0.1:8000>. The default uses CPU inference. Installation, recalculation, checkpoint locations and local storage are documented in the [runbook](../../operations/capture-runbook.en.md).

\newpage

## Verification and the next evidence needed

**Thirty-two relevant tests passed.** They cover the one-retake limit, unresolved quality never producing a negative call, retention of a better first image, consistent whole-image fallback, invalid uploads preserving budget, confirmation edits, closure, persistence and export, alongside existing disc and cost policies. Chromium exercised real-image first capture and retake, four confirmations, finishing, reload and JSON download. The mobile page had no horizontal overflow and the browser reported no runtime errors. Its all-Y confirmations were UI fixtures and were not entered into the expert reader sheets.

CPU checks used eight AIROGS validation photographs and four Real Fundus replay photographs. Disease input tensors matched the shared training data reader exactly. Maximum absolute differences between CPU and archived GPU scores were 0.000305 for disease and 0.000125 for whole q; all eight disease calls remained unchanged. Mean complete CPU inference time for the eight images was 0.305 seconds, including localization, quality and disease computation, excluding cold checkpoint loading and network upload. This is a small measurement on this machine.

**Structural ratings and continuous capture records are the next essential data.** The two independent sheets for 156 anonymous images remain entirely blank. A new reader-analysis program is ready: the primary endpoint remains both superior and inferior rims rated Y; N/U count as failure and blanks are counted separately. It reports recovery, reverse loss, net paired intervals, paired tests and reader agreement by source and reader without filling missing observations. The application's all-four-Y stopping condition is stricter than this research endpoint.

An onsite evaluation should retain consecutive first captures, one retake and failed attempts, including actual actions and elapsed time, and compare targeted suggestions with routine retakes. Two readers should independently assess net structural recovery. Once disease reference diagnoses are connected, compare misses, false positives and per-person acquisition costs at equal human-assessment workload. Existing pair selection identifies the clearer reference image; a preselected better image cannot be attributed to the guidance.

The November 29 three-way cost function remains available for scenario analysis. The application does not treat q as retake-success probability or substitute an assumed onsite success rate. Once continuous acquisition supports estimates of success and residual diagnostic loss after success, expected costs can compare direct interpretation, one retake and human assessment.

This round completed the retake engineering workflow, necessary localization and defect training, and a development test of local-quality increment. Further effort should focus on expert structural gradability and actual guided acquisition. Current evidence still does not support another disease-training or local-transmission branch based on simple local measures.

Per-image results and summaries are listed in the [run directory](../../../runs/capture_20261201/README.en.md). Training configurations, frozen artifact hashes and historical results remain separate. Original photographs, weights and full local records are excluded from Git. This report's Markdown, PDF, LaTeX and figures are delivered together.
