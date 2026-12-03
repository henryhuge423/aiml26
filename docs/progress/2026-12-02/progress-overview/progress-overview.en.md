# Eye Sentinel Progress Overview, Mechanistic Audit, and Global Health Narrative Review

December 2, 2026 · Resource-aware active acquisition and on-demand local reading for glaucoma screening · [中文](progress-overview.zh.md) · [English PDF](progress-overview.en.pdf) · [中文 PDF](progress-overview.zh.pdf)

## 1. Executive Summary and Unified Architecture

**Eye Sentinel has moved from passive image-quality scoring to a field-grounded glaucoma screening and specialist-triage workflow.** Community glaucoma programs in low- and middle-income countries (LMICs) face three genuine clinical bottlenecks: capture errors (blur, glare, uneven lighting) under tight operator time, cross-camera and cataract-haze generalization failures, and severely scarce ophthalmologist review capacity. Earlier controlled experiments established that adding a whole-image quality score ($q$) or local optic-disc sharpness gave essentially zero diagnostic gain at matched review workload, and that fixed quality cutoffs failed across cameras (rejecting 18/18 reference-good HRF photographs). Through December 2, 2026, two lines of work were developed (Figure 1; *subsequent engineering audit:* our [six-benchmark audit](../robust-stage2-audit/robust-audit.en.md) later measured plain-CPU inference at only 0.10 s/eye for 100% `B0 + ResNet-50` and showed 320px full-field input matches native optic-disc crops, so local clinics should run AI 100% offline locally and focus remote high-resolution uploads strictly on the ~10% human-reviewed specialist queue rather than claiming ResNet-50 compute or cloud-AI bandwidth bottlenecks):

1. **Stage 1 — At the Camera (Robust First-Read & Task-Directed Retake):** Paired-degradation fine-tuning of the lightweight EfficientNet-B0 backbone across all 15,480 disease training photographs cuts zero-retake first-shot errors on 6,217 degraded cross-source images by **122** (optical degradation) and **150** (persistent cataract-like haze). When retakes are permitted, learning the expected screening benefit of refocusing, adjusting exposure, or adjusting framing cuts errors on 770 reserved AIROGS test images at 462 matched retakes from 144 (detail-value baseline) to **108** (misses reduced from 127 to 83), and enables tunable miss-vs-false-referral control (miss weights 1×–4×) under partial improvement across 18 sources.
2. **Stage 2 Baseline Ablation (Conditional Local Update vs. Native Disc Pixels):** Building a shared conditional update on top of the 320-pixel global score $z_0$ showed that reading only the 30% most uncertain cases reproduces every binary classification of 100% reading (0 differences) across **6,217 expansion-evaluation** and **6,965 disease-evaluation** photographs—reducing errors from **1,234 / 854** to **1,170 / 802** (native) and **1,179 / 819** (thumbnail crop). Native vs. thumbnail crops differed by only 9 / 17 errors, and Section 5 plus our follow-up [end-to-end controlled study](../certifiable-zero-upload/certifiable-zero-upload.en.md) establish that AI screening does not require native-resolution optic-disc crops.

![Unified two-stage resource-aware screening workflow addressing capture time at the camera (left) and mobile uplink plus compute constraints (right).](fig1-system-overview.en.png){width=99%}

### Plain-Language Glossary of Terms, Metrics, and Evaluation Scopes

| Term / Scope | Plain-language meaning in this report |
|---|---|
| **Misses (FN) & False Positives (FP)** | A **miss (false negative)** is a glaucoma case labeled normal—the primary risk of irreversible blindness in low-resource screening. A **false positive** is a healthy eye referred unnecessarily, consuming scarce ophthalmologist slots. Total error weights both equally. |
| **AUROC & Brier score** | **AUROC** measures how well scores rank diseased eyes above healthy eyes (0.5 = random, 1.0 = perfect). **Brier score** is the mean squared error between predicted probabilities and 0/1 labels (lower = better probability calibration and accuracy). |
| **Sensitivity at 95% specificity** | The clinical benchmark metric from the AIROGS glaucoma challenge: the fraction of true glaucoma cases detected when false referrals are strictly capped at 5% (higher = better). |
| **Native vs. thumbnail local crop** | Both span the **exact same physical area** around the optic disc (1.25 predicted disc diameters, displayed at 320×320). The **thumbnail crop** upsamples pixels already received in the 320px thumbnail (**0 extra bytes**); the **native crop** extracts original pixels from the camera file (307,200 raw RGB bytes, or ~9.1 KiB JPEG-85). |
| **Full-field fallback & reuse** | When a source image is already tightly pre-cropped around the optic disc (e.g., ACRIMA 72%, RIM-ONE DL 54%) or localization falls back, the crop box equals the full `[0, 0, 320, 320]` field. Its native view is pixel-identical to the received thumbnail, so existing pixels are reused at zero native-packet cost for both sparse and all-native modes. |
| **Expansion (6,217) & Disease (6,965) scopes** | Two retrospective multi-source evaluation scopes with **zero source-photo overlap** with the 15,480 training and 2,046 validation photos. They share **4,728** photographs (covering **8,454** unique evaluation images in union): Expansion covers 18 sources including RIM-ONE DL (485) and a third-party G1020 mirror (1,004); Disease covers 17 sources including development and original reserved sets, excluding those two external additions. |

## 2. Stage 1 Progress: Robust First-Read and Task-Directed Active Capture

Community fundus photography by non-specialist workers frequently produces blur, glare, uneven lighting, or eyelid occlusion. Stage 1 asks two questions: **how much can paired-degradation training harden the lightweight first-read classifier before any retake, and how should limited retake opportunities be allocated when another shot is possible?**

![Stage 1 results. A: Misses and false positives at 462 matched retakes on 770 reserved AIROGS test images. B: Cost-tunable retakes on 6,217 cross-source CoFe partial-improvement replay as miss weight rises from 1 to 4. C: Zero-retake first-shot errors and AUROC for the paired-degradation robust EfficientNet-B0 (+600 updates).](fig2-camera-stage.en.png){width=99%}

1. **Task-directed active retakes on reserved AIROGS test data (Figure 2A):** With the prior EfficientNet-B0 frozen (seed 20261115, update 2,400; validation 95%-specificity cutoff 0.599103), gradient-boosted regression heads use 28 regional luminance/sharpness descriptors, the current disease logit, and 32 PCA dimensions of the global embedding to predict Brier reduction from refocusing, adjusting exposure, or adjusting framing. On **770 previously reserved AIROGS test images** at **462 matched retakes**, single-action task value makes **136 errors** versus 152 for detail-value (−16, 95% CI `[−29, −2]`). Allowing reassessment after each shot (**sequential task value**) cuts errors to **108** versus 144 for sequential detail-value (−36, 95% CI `[−53, −20]`), cutting misses from 127 to **83**.
2. **Cross-source stress test with partial improvement and failure (Figure 2B):** To model realistic field noise, CoFe-Net optical degradation was paired with a 20% action-failure rate and 25%–50% residual artifact retention; a harder condition added persistent ArcNet cataract-like haze unaffected by camera actions. On **6,217 cross-source images** at **3,735 matched retakes**:
   - *Under CoFe optical degradation:* Two-step task value on the prior backbone made 1,327 errors versus 1,378 for detail-value (−51, 95% CI `[−1.23, −0.42]` pp). Inside the newly trained evidence-fusion head, training actions directly on equal-weight classification consequences ($w=1$) reduced errors from 1,404 (detail) to **1,372** (−32, 95% CI `[−1.04, −0.03]` pp). Raising miss weight from 1 to 4 reduced misses from **565 to 525** (false positives 807→864), giving screening programs an explicit blindness-vs-referral dial.
   - *Negative/bounded findings preserved transparently:* Under persistent ArcNet cataract haze, task-value retakes no longer beat detail-value (−1 to +6 errors); multi-view history fusion offered no consistent gain over keeping only the latest view (−5 CoFe, +16 ArcNet); two-step camera planning matched immediate one-step value (within 1–3 errors); and 16-state / 35-state joint camera-plus-second-reader planners did not consistently outperform fixed "capture-then-read" workflows.
3. **Paired-degradation robust backbone (Figure 2C):** Starting from EfficientNet-B0 update 2,400, paired clean-plus-degraded training over all 15,480 training photographs ran for **1,200 additional updates**. Mean source-level Brier on the 2,046 clean validation images improved from **0.0839 to 0.0599**, selecting **additional update 600**. With zero retakes at threshold 0.5 across 6,217 degraded cross-source first shots, errors dropped by **122** under CoFe (1,505→1,383; AUROC 0.834→0.853) and **150** under ArcNet (1,885→1,735; AUROC 0.765→0.793). This checkpoint serves as the frozen global encoder in Stage 2.

| Stage 1 experiment | Evaluation set and protocol | Comparator errors (FN / FP) | Proposed errors (FN / FP) | Delta and 95% CI |
|---|---|---:|---:|---|
| Sequential task-directed retake | 770 reserved AIROGS test, 462 retakes | Detail value: 144 (127 / 17) | **108 (83 / 25)** | **−36** `[−53, −20]` |
| Cost-tunable retake ($w=1$) | 6,217 images (18 sources), CoFe, 3,735 retakes | Fusion + detail: 1,404 (542 / 862) | **1,372 (565 / 807)** | **−32** `[−1.04, −0.03]` pp |
| Cost-tunable retake ($w=4$) | Same cohort, 4× miss penalty | Fusion + detail: 1,404 (542 / 862) | **1,389 (525 / 864)** | −17 misses, weighted −66 |
| Robust backbone (CoFe, 0 retakes) | 6,217 degraded first shots, thr = 0.5 | Prior B0: 1,505 (666 / 839) | **1,383 (685 / 698)** | **−122**, AUROC +0.019 |
| Robust backbone (ArcNet, 0 retakes) | 6,217 hazy first shots, thr = 0.5 | Prior B0: 1,885 (1,309 / 576) | **1,735 (1,012 / 723)** | **−150**, AUROC +0.028 |

A zero-install interactive web demonstration (`site/index.html`) and local capture workbench (`app/`) implement automatic quality analysis, action ranking, before/after comparison, and real-pair image-selection calibration (60/60 Real Fundus, 17/18 HRF), with 35 automated and browser workflow checks passing.

## 3. Stage 2 Progress: 30% Local Reading Reproduces All-Native Classifications

In rural tele-ophthalmology, uploading 0.8–2 MB native fundus photographs for every patient overwhelms cellular links, while running multi-scale deep ensembles on every eye strains clinic compute. The latest milestone (`canonical_conditioned`) introduces a **shared global-conditioned update head (`ConditionedFundus`)** that connects thumbnail screening, zero-upload local re-reading, and on-demand native optic-disc supplementation in one diagnostic equation:

$$z_0 = \operatorname{logit}(p_{B0}) + g_\theta(x_0), \qquad z_v = z_0 + a_v\,\Delta_\theta(x_0, e_v).$$

Here $p_{B0}$ is the robust EfficientNet-B0 score on the 320px thumbnail, $x_0$ packs thumbnail-available descriptors (intensity/sharpness features, compressed global embedding, predicted disc geometry, original image dimensions, and distilled quality), $e_v$ is the local ResNet-50 optic-disc representation (32 PCA dimensions plus local logit), and $a_v \in \{0, 1\}$ marks whether a local call was executed. Native and thumbnail crops share both the ResNet-50 encoder and the residual head $\Delta_\theta$, with no resolution indicator fed to the model.

![Stage 2 budget curves and bounded-update mechanism. A–B: Classification errors vs. additional local R50 calls on Expansion (6,217) and Disease (6,965) scopes. C: Global logit confidence $|z_0|$ vs. uncertainty percentile on Disease scope, showing all 172 label-flipping cases fall inside the top 24.6%.](fig3-sparse-and-mechanism.en.png){width=99%}

| Information processing (fixed 0.5 threshold) | Expansion errors (6,217) | Disease errors (6,965) | Additional R50 calls | Native packets (Exp / Dis) | Binary diffs vs. 100% |
|---|---:|---:|---:|---:|---:|
| Shared global judgment ($z_0$ baseline) | 1,234 | 854 | 0% (0 / 0) | 0 / 0 | 218 / 172 |
| **Sparse thumbnail reading (zero upload)** | **1,179** | **819** | **30%** (1,866 / 2,090) | **0 / 0** | **0 / 0** |
| **Sparse native supplementation (on demand)** | **1,170** | **802** | **30%** (1,866 / 2,090) | **1,396 / 1,707** | **0 / 0** |
| All-native reading (same reuse rule) | 1,170 | 802 | 100% (6,217 / 6,965) | 5,246 / 6,202 | Reference |
| *Control: 2-model global 320px (`global_pair`)* | *1,225* | ***792*** | *100% global R50* | *0 / 0* | *Separate global pair* |

Both sparse operating points were verified by **actual selective execution** (`run_sparse_native_inference_20261202.py`) under one canonical codec environment (Pillow 13.0 / JPEG 8.0 / libjpeg-turbo 3.1.3, contiguous NCHW 32-image batches): ResNet-50 ran solely on the selected 30% of cases, and original high-resolution files were opened solely for non-equivalent native requests.

### Three Key Mechanistic Findings (Figure 3)

1. **Why 30% reading reproduces 100% of binary classifications (Figure 3C):** Because $\Delta_\theta$ acts as a learned residual update, its magnitude is tightly bounded: 99% of cases satisfy $|\Delta_{\text{native}}| \le 2.43\text{–}2.51$ logits (median 0.60–0.64). At the 30% uncertainty cutoff ($|p_0 - 0.5|$), global confidence already reaches $|z_0| = 2.06$ (Expansion) and $2.73$ (Disease). Consequently, **all 218 / 172 cases whose binary decision changes under all-native reading fall within rank 29.05% / 24.64%**. Confident cases beyond 30% cannot cross the 0.5 boundary and safely skip both local inference and image upload.
2. **Simple uncertainty ranking decisively beats the learned request-value GBDT (Figure 3A–B, yellow curve):** A gradient-boosted tree trained to predict per-case local and pixel gains made **1,213 / 833 errors** at 30% calls—43 / 31 errors worse than simple $|p_0 - 0.5|$ uncertainty (1,170 / 802)—and similarly trailed uncertainty under dual-budget LP allocation (1,204 / 833 vs. 1,170 / 802 at 60% calls / 30% packets). The canonical deployment therefore uses zero-training-cost uncertainty ranking.
3. **A critical baseline: `global_pair` (Figure 3A–B, green dotted line):** Simply running a second full-image ResNet-50 on the *already-received 320px thumbnail* (zero disc cropping, zero native bytes) achieves **792 errors** (Brier 0.0843, AUROC 0.9546) on Disease Evaluation—**beating** 100% all-native optic-disc reading (802 errors, Brier 0.0891, AUROC 0.9523)—and achieves better Brier on Expansion Evaluation (0.1463 vs. 0.1482), though higher threshold-0.5 error count (1,225 vs. 1,170). Section 5 investigates why.

## 4. Visual Example and Clinical Tradeoff: Blindness Prevention vs. Referral Load

In global health screening, equal-weight errors at a fixed 0.5 threshold can mask clinically crucial shifts between missed disease and over-referral. Figure 4 (left) shows a true glaucoma-positive photograph from PAPILA (original $2576 \times 1934$; predicted disc diameter ~462 px native vs. ~57 px in the 320px thumbnail):

- From the 320px thumbnail alone, the shared global head predicts $p_0 = 0.593$ (correctly positive);
- Cropping and upsampling that 57-pixel disc from the thumbnail blurs fine vessel kinking and neuroretinal rim boundaries, dropping the score to $p_{\text{low}} = 0.495$ and **introducing a false negative (missed glaucoma)**;
- Fetching the 320×320 native optic-disc crop restores vessel and rim crispness, raising the score back to $p_{\text{native}} = 0.532$ and **recovering the true positive**.

![PAPILA positive example across the three inputs (left) and clinical tradeoff across evaluation cohorts (right: A, sensitivity at 95% specificity; B, misses vs. false positives on Disease Evaluation at fixed threshold 0.5).](fig4-example-and-clinical.en.png){width=99%}

### Why Both Fixed-0.5 Counts and Sensitivity at 95% Specificity Matter

| Scope and processing | Errors (0.5) | FN | FP | Brier | AUROC | Sens.@95% | Sens.@90% |
|---|---:|---:|---:|---:|---:|---:|---:|
| Expansion / Shared global $z_0$ | 1,234 (19.9%) | 567 | 667 | 0.1523 | 0.8755 | 55.6% | 68.8% |
| Expansion / 30% thumbnail (0 pkts) | 1,179 (19.0%) | 597 | 582 | 0.1491 | 0.8780 | 57.3% | 69.2% |
| Expansion / 30% native (1,396 pkts) | **1,170 (18.8%)** | 581 | 589 | **0.1482** | 0.8788 | 56.8% | **70.2%** |
| Expansion / 100% all-native | 1,170 (18.8%) | 581 | 589 | 0.1482 | **0.8798** | **58.7%** | **70.3%** |
| Disease / Shared global $z_0$ | 854 (12.3%) | 354 | 500 | 0.0921 | 0.9487 | 72.6% | 85.0% |
| Disease / 30% thumbnail (0 pkts) | 819 (11.8%) | 384 | 435 | 0.0899 | 0.9507 | 74.1% | 86.2% |
| Disease / 30% native (1,707 pkts) | **802 (11.5%)** | 358 | 444 | **0.0893** | 0.9512 | **74.6%** | **86.4%** |
| Disease / 100% all-native | 802 (11.5%) | 358 | 444 | 0.0891 | **0.9523** | 74.5% | 86.4% |

Two complementary clinical facts emerge clearly:

1. **Threshold-free clinical discrimination improves genuinely:** At the standard 95% specificity operating constraint (5% false-referral cap), native local reading lifts glaucoma detection from **72.6% to 74.5%** on Disease Evaluation (**74.6%** at sparse 30%) and from **55.6% to 58.7%** on Expansion Evaluation (70.2% at 90% specificity for sparse 30%). Relative to upsampled thumbnail crops, native pixels directly recover **16 / 26 missed glaucoma cases** at threshold 0.5 (with +7 / +9 false positives).
2. **At fixed threshold 0.5, net error reduction comes primarily from cutting false referrals:** Because the learned local update has a slight negative mean shift (−0.209 / −0.145 native; −0.287 / −0.243 low-res), local reading slashes false positives by **78 / 56 cases** (directly easing rural referral congestion) while slightly raising raw misses over global-only (567→581; 354→358). Clinical deployment must therefore calibrate thresholds on validation data to local miss-cost priorities—rather than leaving the cutoff at 0.5—to convert the ROC gain into fewer missed cases.

## 5. Deep Mechanistic Audit: Where Do the −64 / −52 Error Reductions Actually Come From?

To ensure scientific rigor—and avoid misattributing model-ensembling gains to native high-resolution pixels—we stratified `canonical_conditioned` decisions by resolution and localization fallback, and audited every major dataset individually (Figure 5). This revealed three material findings not surfaced in earlier summaries:

![Deep mechanistic audit. A: Error changes stratified by full-field fallback vs. low-resolution (<1,000 px) vs. high-resolution (≥1,000 px) non-fallback images. B: Clean native AUROC and error deltas across the 13 largest Expansion sources (≥60 images), highlighting pre-cropped fallback sources and the G1020 mirror zero-shot anomaly.](fig5-mechanistic-audit.en.png){width=99%}

| Mutually exclusive stratum | Expansion (6,217) | Native − Global | Native − Low | Disease (6,965) | Native − Global | Native − Low |
|---|---:|---:|---:|---:|---:|---:|
| **1. Full-field fallback (320×320, 0 native px)** | 971 | **−45 (70.3%)** | 0 | 763 | **−35 (67.3%)** | 0 |
| **2. Low-res non-fallback (max side $< 1{,}000$ px)** | 2,488 | −11 | +4 | 3,749 | −15 | −4 |
| **3. High-res non-fallback (max side $\ge 1{,}000$ px)** | 2,758 | **−8** | **−13** (−17 FN) | 2,453 | **−2** | **−13** (−20 FN) |
| **Total (2,000-group paired bootstrap 95% CI)** | **6,217** | **−64** `[-1.50, -0.56]` pp | **−9** `[-0.38, +0.10]` pp | **6,965** | **−52** `[-1.13, -0.37]` pp | **−17** `[-0.48, -0.03]` pp |

1. **Roughly 70% of the total error reduction comes from two-backbone ensembling on full-field fallbacks, not zooming or native pixels:** In Stratum 1—where the crop equals the entire 320px thumbnail and **zero native bytes** are added—combining ResNet-50 with EfficientNet-B0 removes **45 / 35 errors** (**70.3% / 67.3%** of the entire gain). Pre-cropped optic-disc datasets drive this effect: **ACRIMA** (509/705 fallbacks, **−42 errors**) and **RIM-ONE DL** (261/485 fallbacks, **−12 errors**).
2. **On truly high-resolution full-field cameras ($\ge 1{,}000$ px), native pixels reverse thumbnail upsampling blur—but total gain over global-only remains small:** Cropping and upsampling the 320px thumbnail on high-resolution photos actually *degrades* accuracy relative to global-only (+5 / +11 errors; +18 / +21 misses). Native optic-disc pixels cleanly reverse that blur penalty (**−13 / −13 errors**, recovering **17 / 20 misses** vs. low-res, led by HYGD −8 and ODIR-5K −2). Yet native beats global-only by only −8 / −2 errors on this stratum because the standalone local ResNet-50 (`original_native` AUROC 0.8228 / 0.8962) is substantially weaker than the robust global EfficientNet-B0 (0.8772 / 0.9490), and freezing both encoders while compressing 2,048 local features to 32 PCA components bottlenecks fine-grained disc features.
3. **The third-party G1020 mirror depresses aggregate Expansion metrics (Figure 5B, red bar):** Across the 11 other two-class sources with $\ge 60$ images, clean native AUROC ranges from **0.802 to 0.996** (AIROGS 0.966, LAG 0.985, Kaggle Eye 0.996, ODIR-5K 0.906, KEH 0.963, FIVES 0.923). By contrast, the unseen **third-party G1020 mirror** (1,004 images, 16.1% of Expansion) scores **0.504 AUROC** (near-random zero-shot transfer) and accounts for **361 of 1,170 Expansion errors (30.9%)**, explaining why aggregate Expansion AUROC (0.880) trails Disease Evaluation (0.952), which excludes that mirror.

## 6. Data Governance, Checkpoint Accounting, and Verified Resource Efficiency

Association-group and payload-hash deduplication confirm **zero actual source-photograph overlap** between the **15,480 training images** (15 sources), **2,046 validation images**, and **8,454 unique evaluation images** (union of Expansion 6,217 and Disease 6,965; overlap 4,728). Training is led by AIROGS-Light (7,198), LAG (2,887), ODIR-5K (2,185), Kaggle Eye (955), KEH (918, counting its identical GFID/Harvard mirror once), Chákṣu (517), GRAPE (317), BEH (200), FIVES (176), plus six smaller sources (127). Auxiliary supervision uses Chákṣu contours (414/103) for disc localization, FIQS/EyeQ/FunPiQ (100 masks) for distilled quality features, and Real Fundus (60+60 pairs) plus HRF (18 pairs) for real-photo ranking calibration.

![Conditional-head validation curve distinguishing selected update 600 from final update 1,600 (left), and verified compute and communication savings at zero binary classification difference (right).](fig6-training-and-resources.en.png){width=99%}

### Checkpoint Ledger (Selected Checkpoints Distinguished from Final Updates)

| Model component | Training pool | Final update | Selected update | Selection criterion & validation metric |
|---|---|---:|---:|---|
| Robust global EfficientNet-B0 | 15,480 clean + degraded pairs | +1,200 | **+600** | Clean val (2,046) mean source Brier: 0.0839 → **0.0599** |
| Local ResNet-50, Stage 1 (2× disc) | 15,480 (50% native / 50% low) | 4,000 | **2,500** | Dual-resolution source-mean val Brier: **0.1073** |
| Local ResNet-50, Stage 2 (1.25× disc) | 15,480 refined crops | 2,000 | **2,000** | Same criterion; final update was best (0.1264) |
| **Conditional head (`ConditionedFundus`)** | 15,480 (50% global / 25% nat / 25% low) | 1,600 | **600** | Three-state val mean Brier: **0.0589** (final: 0.0598) |
| Task-capture value heads (Stage 1) | 767 AIROGS val (24,544 states) | 150 trees | **150 trees** | Internal 231-image holdout errors + Brier |

### Resource Accounting and Practical Deployment Scope (Figure 6B)

- **Compute calls:** Selective execution reduced ResNet-50 calls from 6,217 / 6,965 to **1,866 / 2,090** (−70.0%). *Practicality boundary:* Later plain-CPU benchmarking ([six-benchmark audit](../robust-stage2-audit/robust-audit.en.md)) confirmed 100% `B0 + ResNet-50` takes only **0.10 s/eye** locally without a GPU, so ResNet-50 compute is not a clinic desktop bottleneck; selective-call savings matter operationally only if Stage 2 is later replaced by a heavy foundation model or metered API.
- **Native-packet accounting:** Under fixed 320×320×3 raw RGB accounting with shared full-field reuse, native packets fell from 5,246 / 6,202 to **1,396 / 1,707** (−73.39% / −72.48%), while high-res clinical originals ($\ge 1{,}500$ px, $n=200$) average 807.7 KiB vs. 9.8 KiB for 320px JPEG-85 thumbnails. Because clinics with local PCs/phones can run AI completely offline, network upload matters genuinely only for transmitting full-resolution images of the ~10% human-reviewed specialist queue (−90% remote sync).

## 7. Innovation Audit and Global Health Pitch Assessment

This section directly evaluates **how strong our scientific novelty is today** and **whether Eye Sentinel tells a compelling Global Health story**.

### 1. Honest Novelty Matrix

| Pillar | Assessment | Evidence & clear boundary |
|---|---|---|
| **1. Rigorous falsification of passive quality gating** | **Strong** | Across 18 three-seed runs and two backbones, whole-image $q$ and local sharpness yielded ~0 review gain, and fixed $q$ cutoffs failed 18/18 on HRF—a rare, quantitative warning against naive LMIC screening pipelines. |
| **2. Task-directed, cost-tunable active capture** | **Promising (simulated actions)** | −36 errors (misses 127→83) on 770 reserved AIROGS test images; −32 to −51 errors on cross-source CoFe partial improvement with 1×–4× miss-weight control; deployed as an interactive web workbench. Key gap: retake transitions are simulated rather than recorded from live clinical operator actions. |
| **3. Shared conditional update & decoupled data/compute reading** | **Clean systems design; confounded pixel novelty** | Unifies zero-upload local re-reading and on-demand native supplementation in one residual head with verified 70% compute and 73%–98% bandwidth savings at 0 binary diffs. However, Section 5 shows **67–70% of the error drop stems from full-field fallback ensembling**, overall native-vs-thumbnail gain is small (−9 / −17 errors), `global_pair` beats all-native on Disease scope (792 vs. 802), and learned request-value trees lost to simple uncertainty. |

### 2. Can We Deliver a Compelling Global Health Story / Pitch?

**Our verdict differs sharply by audience—and distinguishing the two is essential:**

- **For a Global Health course presentation, capstone defense, or clinical/NGO stakeholder pitch — YES, it is already a standout story.**
  Most student and AI-for-global-health projects stop at chasing static AUROC on curated datasets. Eye Sentinel tells an honest, field-grounded narrative backed by an interactive prototype:
  - **One-sentence pitch (tightened after our six-benchmark audit):** *"In low-resource clinics where capture quality varies and ophthalmologists are scarce, glaucoma AI should run offline locally to guide useful retakes, screen accurately across cameras and blur/haze, and direct limited (~10%) human ophthalmologist review toward the highest-risk borderline cases."*
  - **Three-act narrative arc:**
    1. *Act 1 — Challenging naive assumptions:* Show why static quality thresholds break across cameras (HRF 18/18 rejected) and why passive quality scores fail to save missed cases.
    2. *Act 2 — Acting at the camera & robust offline local screening:* Show paired-degradation robust + field-adaptive screening (later pushed in our [six-benchmark audit](../robust-stage2-audit/robust-audit.en.md) to **81.0% Sens@95%Spec** clean and −152 / −214 degraded errors at 0.10 s/eye on plain CPU without native disc cropping) plus a live demo of `site/index.html`.
    3. *Act 3 — Targeted 10% human ophthalmologist triage:* Under a realistic 85% sensitivity / 95% specificity grader, show how 10% targeted review cuts clean missed glaucoma in half (**92.5% combined sensitivity**) and lifts degraded sensitivity by **+9.1 to +11.2 pp**, syncing full-resolution originals only for the 10% reviewed queue (−90% remote upload).

- **For a top-tier ML / medical-imaging journal or conference (MICCAI, ML4H, CHIL, *Lancet Digital Health*) — NOT YET sufficient until four focused gaps are closed:**
  1. **Eliminate the fallback/ensembling confound and beat `global_pair` (Priority #1):** Report pre-cropped datasets (ACRIMA, RIM-ONE DL) separately from true full-field high-resolution cameras (PAPILA, ODIR-5K, HYGD, FIVES, Chákṣu, GRAPE). Unfreeze or jointly train a stronger high-resolution disc branch (removing the 32-dim PCA bottleneck) so native optic-disc pixels decisively outperform both low-res crops *and* the zero-upload `global_pair` thumbnail ensemble on high-resolution cohorts.
  2. **Connect Stage 1 and Stage 2 into one end-to-end benchmark:** Plug the paired-degradation robust backbone into Stage 1 retakes and evaluate Stage 2 on real/simulated capture outputs, yielding one unified frontier across retakes, bytes transferred, compute calls, and missed glaucoma.
  3. **Align operating points to clinical blindness-prevention targets:** Calibrate thresholds on validation data for fixed referral caps (e.g., 95% specificity) or train the conditional update head with asymmetric miss weights so local reading directly reduces missed glaucoma cases rather than raising fixed-0.5 FN.
  4. **Add prospective real-action validation and handle the G1020 mirror explicitly:** Collect a focused real same-eye dataset (100–200 eyes) logging operator adjustment actions, camera metadata, and ophthalmologist reference labels, and report G1020 mirror (zero-shot AUROC 0.504) transparently as a domain-shift stress test rather than pooling it into headline error rates.

---

Reproducibility and primary artifacts: figure script [build_progress_overview_20261202.py](../../../../tools/build_progress_overview_20261202.py); Stage 2 canonical run [canonical_conditioned](../../../../runs/native_roi_20261202/canonical_conditioned/); Stage 1 runs [task_capture_test](../../../../runs/task_capture_test_20261201/), [multiview_acquisition](../../../../runs/multiview_acquisition_20261202/), and [robust_backbone](../../../../runs/robust_backbone_20261202/); earlier December 2 topic reports are preserved intact under the [2026-12-02 index](../README.en.md).
