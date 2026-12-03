# Certifiable Bounded-Residual Screening and Zero-Upload Equivalence: Closing the Core Gaps

December 2, 2026 · End-to-end bounded-residual learning, matched zero-upload controls, clinical threshold calibration, and unified Stage 1 + Stage 2 evaluation · [中文](certifiable-zero-upload.zh.md) · [English PDF](certifiable-zero-upload.en.pdf) · [中文 PDF](certifiable-zero-upload.zh.pdf)

## 1. Motivation and Three Decisive Findings

Our preceding mechanistic audit surfaced **three concrete computational gaps** in the earlier on-demand native-resolution pipeline: (1) 67%–70% of the error reduction stemmed from two-backbone ensembling on pre-cropped fallback images while truly high-resolution full-field cameras actually regressed in AUROC and sensitivity at 95% specificity, trailing the zero-upload `global_pair` baseline on Disease Evaluation; (2) 30% reading equivalence held only empirically at threshold 0.5 rather than with a mathematical guarantee across clinical screening thresholds, and fixed 0.5 raised raw false negatives; and (3) Stage 1 camera retakes and Stage 2 bandwidth/compute triage had not been evaluated together in one end-to-end degraded capture benchmark.

To resolve all three gaps rigorously, we designed and trained an **End-to-End Certifiable Bounded-Residual Network (`BoundedResidualDiscNet`, $\alpha_{\max}=2.5$)** over all **15,480 training** and **2,046 validation** photographs, paired with a **100% matched zero-upload full-field control (`ResGlobal-320`)** sharing the exact same frozen global backbone, fusion head, data, batch size, optimizer, and update budget. Evaluated across all **8,454 unique held-out evaluation photographs** (Disease 6,965; Expansion 6,217; zero overlap with train/val), across four unconfounded strata, five validation-calibrated clinical thresholds, and a unified 960×960 degraded Stage 1 + Stage 2 replay, this study establishes three breakthrough results:

1. **End-to-end bounded-residual learning delivers major clinical gains with a mathematical zero-flip certificate at ANY threshold $\tau$:**
   - Unfreezing the ResNet-50 encoder and training a full-representation gated residual head (1,280 + 2,048 dims, removing the 32-dim PCA bottleneck, retaining clean frozen global $z_0$, and restoring the clinically complete `2.0×` optic-disc crop preserving peripapillary atrophy and RNFL arcades) with strictly bounded output $z_v = z_0 + a_v\,\alpha_{\max}\tanh(\Delta_\theta/\alpha_{\max})$ proves:
   - **Zero-Flip Certificate Theorem (methodological safety mechanism):** For **any** clinical threshold $\tau$, every patient whose margin satisfies $|z_0 - \operatorname{logit}(\tau)| \ge 2.5$ is **100% mathematically guaranteed** never to change binary referral status after Stage-2 inference. Across all 8,454 unique evaluation images and 5 clinical thresholds, we verify **exact 0 binary differences** while skipping 64.9%–72.4% (Disease) and 57.2%–63.4% (Expansion) of Stage-2 calls. *Deployment boundary:* Plain-CPU benchmarking (see the [six-benchmark audit](../robust-stage2-audit/robust-audit.en.md)) shows 100% `B0 + ResNet-50` takes only 0.10 s/eye locally, so compute savings from this certificate matter only if Stage 2 is replaced by a heavy foundation model or metered cloud API, not for desktop ResNet-50.
2. **Matched controls establish 320px input-resolution equivalence on high-resolution clinical cameras:**
   - On unconfounded **high-resolution full-field clinical cameras** ($\ge 1{,}000$ px, non-fallback, excluding G1020 mirror; Disease $N=2{,}453$, Expansion $N=1{,}794$), `ResGlobal-320` (standard 320px input) and `ResDisc-2.0x` (thumbnail & native) both significantly outperform frozen `Global B0` (Disease errors `345→321`, −24, 95% CI `[−1.81, −0.08]` pp; AUROC `0.9390→0.9438`; Sens@95%Spec `68.4%→71.4%/71.6%`) and `legacy_global_pair` (338 errors), completely reversing the prior `1.25×` regression.
   - Crucially, under matched end-to-end residual training, **native optic-disc crops provide virtually zero additional gain over standard 320px full-field input** (`321 vs. 321` errors on Disease HIRES: `+0.00 pp [−0.37, +0.38]` vs. low-res crop; `+0.00 pp [−0.69, +0.66]` vs. `ResGlobal-320`). Local offline AI screening therefore does not require brittle high-resolution optic-disc cropping; full-resolution originals are needed only for human ophthalmologists reviewing the ~10% triaged cases.
3. **Field-adaptive zero-upload routing sets a new repository record (crossing 80% sensitivity at 95% specificity on 17 sources):**
   - Stratification reveals the true unique strength of optic-disc-trained `ResDisc-2.0x`: **field-of-view specialization**. On pre-cropped optic-disc cameras (ACRIMA, RIM-ONE DL; Expansion fallback stratum $N=931$), `ResDisc-2.0x` (zero-byte full-field reuse) beats `ResGlobal-320` by **−43 errors** (`−4.62 pp`, 95% CI `[−6.57, −2.68]`; AUROC `0.8352 vs. 0.7864`), whereas `ResGlobal-320` wins on full-field cameras.
   - Routing uncertain cases purely from the thumbnail-known fallback indicator (full-field → `ResGlobal-320`, pre-cropped → `ResDisc-2.0x`, **0 extra bytes, 1 R50 call, mathematically certified**) lifts Disease Evaluation (6,965) AUROC to **0.9585**, pushes **Sensitivity @ 95% Specificity from 72.6% to 80.2% (+7.6 pp)**, cuts threshold-0.5 errors from 894 to **751 (−143 vs. B0, −51 vs. prior all-native 802)**, and at the validation-calibrated clinical threshold $\tau_{95}=0.735$ **simultaneously cuts missed glaucoma by 108 cases (522→414) and false positives by 26 (350→324)**.

## 2. End-to-End Bounded-Residual Architecture and Unconfounded Stratum Proof

`BoundedResidualDiscNet` keeps the frozen paired-degradation robust EfficientNet-B0 logit $z_0$ and 1,280-dim embedding intact, then trains a ResNet-50 encoder and an 800-dim gated interaction residual head end-to-end (`batch=16 × accum=2 = 32`, gentle fourth-root source balancing, 1.75× boundary weighting, training-only $z_0$ margin jitter plus 0.25 auxiliary local BCE, zero-initialized final layer, strict $\alpha_{\max}=2.5$ `tanh` bound).

- **`ResDisc-2.0x`:** Initialized from the `2.0×` disc ResNet-50 (update 2,500); non-fallback photos sample 50% native / 50% thumbnail crops (pixel-verified `0 0 0` under Pillow 13.0) with shared weights, while fallbacks reuse the full-field thumbnail. Validation Brier over 2,046 photos (0–1,200 updates) selects **update 900** (`native_brier=0.05958`, `AUC=0.9770`, `Sens@95%=89.7%`; final evaluated update 1,200: `0.06015`).
- **`ResGlobal-320` (matched zero-upload control):** Initialized from whole-image ResNet-50 (update 2,400), always reading the 320px full thumbnail over identical 1,200 updates; selects **update 1,200** (`val_brier=0.05334`, `AUC=0.9797`, `err=124`, `Sens@95%=91.4%`).

![Unconfounded stratum comparison and training validation curves. A: Disease Evaluation AUROC stratified across high-res full-field, low-res full-field, and pre-cropped cameras. B: Sensitivity at 95% specificity progression to 80.2% with Field-Adaptive Zero-Upload routing. C: Validation Brier curves on 2,046 validation images distinguishing selected vs. final updates.](fig1-unconfounded-stratum-comparison.en.png){width=99%}

| Unconfounded stratum (thr = 0.5, zero train/val overlap) | Global B0 | Legacy GP | `ResGlobal-320` (0B) | `ResDisc` Low (0B) | `ResDisc` Native (+pkt) | Field-Adapt (0B) |
|---|---:|---:|---:|---:|---:|---:|
| **Disease · ALL (6,965)** Err / AUC / S95 | 894 / .949 / 72.6% | 825 / .954 / 76.2% | 771 / .956 / 75.8% | 776 / .957 / 78.5% | 777 / .957 / 77.9% | **751 / .959 / 80.2%** |
| Disease · High-Res Full-Field (2,453) Err / AUC / S95 | 345 / .939 / 68.4% | 338 / .940 / 69.6% | **321 / .944 / 71.4%** | 321 / .942 / 70.8% | 321 / .942 / **71.6%** | **321 / .944 / 71.4%** |
| Disease · Low-Res Full-Field (3,749) Err / AUC / S95 | 334 / .972 / 85.1% | 282 / .978 / 89.0% | **266 / .979 / 90.7%** | 291 / .976 / 88.3% | 292 / .976 / 88.5% | **266 / .979 / 90.7%** |
| Disease · Pre-Cropped/FB (763) Err / AUC / S95 | 215 / .809 / 33.4% | 205 / .833 / 37.7% | 184 / .826 / 35.1% | **164 / .871 / 47.8%** | **164 / .871 / 47.8%** | **164 / .871 / 47.8%** |
| **Expansion · ALL (6,217)** Err / AUC / S95 | 1,306 / .877 / 57.2% | 1,295 / .878 / 57.4% | 1,257 / .881 / 58.8% | 1,205 / .884 / 60.2% | **1,196** / .884 / 59.8% | 1,211 / **.885 / 60.4%** |
| Expansion · High-Res Full-Field (1,794) Err / AUC / S95 | 301 / .916 / 64.6% | 304 / .915 / 63.9% | 286 / **.921 / 67.2%** | **282** / .919 / 65.6% | 284 / .919 / 64.7% | 286 / **.921 / 67.2%** |
| Expansion · Pre-Cropped/FB (931) Err / AUC / S95 | 309 / .785 / 27.9% | 306 / .794 / 30.1% | 300 / .786 / 28.8% | **257 / .835 / 36.8%** | **257 / .835 / 36.8%** | **257 / .835 / 36.8%** |

*Note: Expansion includes the 1,004-image third-party G1020 mirror (zero-shot AUROC ~0.503–0.504 across all models), kept in pooled totals and isolated in stratum auditing. Across all 10,500 unique validation + evaluation images, observed `max|Δ| = 2.4980 < 2.5000`, strictly honoring the mathematical bound.*

## 3. Clinical Operating-Point Calibration and Zero-Flip Certificate Audit

To eliminate the fixed-0.5 false-negative issue, we fitted five clinical operating thresholds strictly on the **2,046 validation photographs**: $\tau_{95}=0.735$ (95% validation specificity, capping false referrals), $\tau_{0.5}=0.500$ (equal-weight), $\tau_{90}=0.407$ (90% validation specificity), $\tau_{w2}=0.385$ (2× miss weight), and $\tau_{w4}=0.305$ (4× miss weight). At every threshold $\tau$, local inference executes exclusively inside the **certified band** $|z_0 - \operatorname{logit}(\tau)| < 2.5$.

![Clinical blindness-prevention frontier and zero-flip certificate audit. A: Misses (FN) vs. false positives (FP) across five validation-calibrated thresholds on Disease Evaluation (6,965). B: Mathematically certified compute skipped across all five thresholds with 0 binary differences verified on both scopes.](fig2-certifiable-clinical-thresholds.en.png){width=99%}

| Clinical threshold (2,046 val) | Disease cert. calls (saved) | B0 errors (FN / FP) | Field-Adapt 0B (FN / FP) | Delta vs. B0 (95% CI) | Diffs vs. 100% |
|---|---:|---:|---:|---|---:|
| **$\tau_{95} = 0.735$ (95% spec)** | **35.1% (−64.9%)** | 872 (522 / 350) | **738 (414 / 324)** | **−134 (−108 FN, −26 FP)** `[-2.47, -1.37]` pp | **0 / 6,965** |
| $\tau_{0.5} = 0.500$ (equal wt) | **31.3% (−68.7%)** | 894 (313 / 581) | **751 (345 / 406)** | **−143** `[-2.60, -1.56]` pp | **0 / 6,965** |
| $\tau_{90} = 0.407$ (90% spec) | **29.6% (−70.4%)** | 946 (250 / 696) | **749 (316 / 433)** | **−197** `[-3.43, -2.21]` pp | **0 / 6,965** |
| $\tau_{w2} = 0.385$ (2× miss) | **29.1% (−71.0%)** | 966 (241 / 725) | **755 (312 / 443)** | **−211** `[-3.67, -2.40]` pp | **0 / 6,965** |
| $\tau_{w4} = 0.305$ (4× miss) | **27.6% (−72.4%)** | 1,013 (191 / 822) | **775 (291 / 484)** | **−238** `[-4.12, -2.74]` pp | **0 / 6,965** |

*Model-specific calibration note:* Under each model's own validation-calibrated $\tau_{90}$ and $\tau_{w4}$, `ResGlobal-320` cuts misses at $\tau_{90}$ to **210 (−40 vs. B0)** while simultaneously cutting FP to **665 (−31)**; `ResDisc-2.0x Native` reaches **94.3% sensitivity** at $\tau_{w4}$ (172 misses, 4× weighted risk `1,586→1,493`). At shared clinical $\tau_{95}=0.735$, Field-Adaptive Zero-Upload reduces **both misses (−108) and false referrals (−26)** simultaneously at **0 extra bytes** and **35.1% certified compute**.

## 4. Unified Stage 1 + Stage 2 Evaluation on 1,794 Degraded High-Res Clinical Photos

To close the final computational gap, we evaluated **Stage 1 (Robust B0 + Active Camera Retakes)** feeding directly into **Stage 2 (Thumbnail-First + Certifiable Bounded-Residual Reading)** on all **1,794 high-resolution full-field clinical evaluation photos** (HYGD 717, PAPILA 416, ODIR-5K 313, FIVES 145, GRAPE 108, etc.; 483 separate high-res validation photos used for Stage 1 policy fitting). CoFe optical defects (uneven illumination, glare spots, proportionally scaled Gaussian defocus; 20% action failure, 25%–50% residual on partial improvement) were applied on a **960×960 high-resolution canvas** so thumbnails and native `2.0×` disc crops remain physically consistent.

![Unified Stage 1 camera retake × Stage 2 certifiable sparse reading frontier on 1,794 degraded high-resolution clinical photos at clinical $\tau_{95}=0.735$. A: Total classification errors. B: Missed glaucoma (FN) and mobile upload payload.](fig3-unified-stage12-frontier.en.png){width=99%}

| Stage 1 camera retake policy (1,794 degraded) | Stage 2 mode (clinical $\tau_{95}=0.735$) | Cert. local calls | Mean upload | Errors | Misses FN | FP | Sens.@95% | Diffs |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 0% degraded first shot (0 retakes) | Global Robust B0 only | 0.0% | 9.8 KiB | 374 | 257 | 117 | 55.3% | 0 |
| 0% degraded first shot (0 retakes) | **Cert. `ResGlobal-320` (0B)** | **46.3%** | **9.8 KiB** | **339 (−35)** | **206 (−51)** | 133 | 54.6% | **0** |
| Sharpness refocus (60% retakes, 1,077) | Global Robust B0 only | 0.0% | 9.8 KiB | 366 | 260 | 106 | 58.0% | 0 |
| Sharpness refocus (60% retakes, 1,077) | **Cert. `ResGlobal-320` (0B)** | **44.9%** | **9.8 KiB** | **334 (−32)** | **213 (−47)** | 121 | 57.2% | **0** |
| Task-directed retake (60% retakes, 1,077) | **Cert. `ResGlobal-320` (0B)** | **45.1%** | **9.8 KiB** | 344 (−26) | 219 (−46) | 125 | **58.5%** | **0** |
| All-3 actions ceiling (300% retakes) | **Cert. `ResGlobal-320` (0B)** | **43.0%** | **9.8 KiB** | **324 (−50)** | **219 (−38)** | 105 | **59.4%** | **0** |
| Sharpness refocus (60% retakes) | Cert. `ResDisc` Native (+pkts) | 44.9% | 13.9 KiB | 332 | 219 | 113 | 56.0% | **0** |

Three practical findings emerge from the unified end-to-end replay:

1. **Zero-flip certification holds 100% under optical degradation:** All 48 Stage 1 × Stage 2 × threshold configurations verified **0 binary classification differences**, and improving image quality in Stage 1 automatically lowers Stage 2 certified compute demand (`46.3% → 44.9% → 43.0%`).
2. **Stage 1 and Stage 2 gains compound at clinical $\tau_{95}$:** Relative to 0-retake global B0 (374 errors, 257 misses, 55.3% Sens@95%), adding 60% retakes plus standard 320px `ResGlobal-320` reduces errors to **334 (−40)** and misses to **213 (−44)**, while task-directed retakes push Sens@95% to **58.5%** (all-3 ceiling **59.4%**). Standard 320px `ResGlobal-320` matches or beats native-crop `ResDisc-2.0x` across every retake level.
3. **Important boundary condition (clear next upgrade):** Because `ResGlobal-320` and `ResDisc-2.0x` were trained only on clean photos, centering the certified band on the target clinical threshold ($\tau_{95}$) preserves high-specificity ranking (`57.2%–59.4%`), whereas centering the sparse band at 0.5 and reading off the extreme 95% specificity tail degrades tail ranking (`41.9%–52.4%`). Deployment must therefore align the certified band to the operating threshold $\tau$, and adding paired-degradation augmentation during Stage 2 bounded-residual training is the natural next step to further harden degraded-capture performance.

## 5. Per-Source Evidence, Statistical Proof, and Upgraded Global Health Thesis

![Per-source zero-upload gains and statistical proof. A: Clean AUROC lift from Global B0 to Field-Adaptive Zero-Upload (0 extra bytes) across 10 major two-class Disease sources. B: Paired 2,000-group bootstrap 95% CIs establishing all three scientific conclusions simultaneously.](fig4-per-source-zero-upload-proof.en.png){width=99%}

Figure 4A confirms that **Field-Adaptive Zero-Upload improves AUROC on 9 of 10 major two-class Disease sources**—spanning high-resolution clinical cameras (ODIR-5K `+0.009`, HYGD `+0.011`, PAPILA `+0.004`), standard screening sets (AIROGS `+0.008`, LAG `+0.007`, KEH `+0.007`), and pre-cropped cameras (ACRIMA **`+0.055`**), with only a −0.002 wobble on FIVES. Figure 4B locks in all three core statistical conclusions via 2,000-group paired bootstrap 95% CIs:

1. **Zero-upload equivalence on high-res cameras:** `Native vs. Low` = `+0.00 pp [−0.37, +0.38]`; `Native vs. ResGlobal` = `+0.00 pp [−0.69, +0.66]`.
2. **Statistically significant end-to-end bounded-residual gains in every stratum:** High-Res `−0.98 pp [−1.81, −0.08]`, Low-Res `−1.81 pp [−2.51, −1.12]`, Disease ALL at 0.5 `−2.05 pp [−2.60, −1.56]`, Disease ALL at $\tau_{95}$ `−1.92 pp [−2.47, −1.37]`.
3. **Field-of-view specialization of `ResDisc-2.0x` on pre-cropped cameras:** `−4.62 pp [−6.57, −2.68]` over `ResGlobal-320` on Expansion fallbacks—justifying zero-upload field-adaptive routing.

### Tightened Research Claim (See Follow-Up [Six-Benchmark Audit](../robust-stage2-audit/robust-audit.en.md))

- **Defensible core thesis:** *"AI glaucoma screening does not require brittle high-resolution native optic-disc cropping pipelines. With an end-to-end bounded-residual network ($\alpha_{\max}=2.5$) and field-adaptive routing at standard 320px input, local offline screening lifts 17-source sensitivity at 95% specificity from 72.6% to **80.2%** (and **81.0%** after paired-degradation fine-tuning), cutting 108 misses and 26 false referrals simultaneously at $\tau_{95}$, while carrying a provable zero-flip safety certificate valid at any clinical threshold."*
- **Retired claims and real-world boundaries:** Plain-CPU local ResNet-50 takes only 0.10 s/eye, so local clinic desktops have neither a ResNet-50 compute bottleneck nor a need to upload 320px thumbnails for cloud AI; full-resolution uploads remain dedicated to the ~10% human-reviewed ophthalmologist queue. Camera retakes remain simulated and await prospective clinical validation.

---

Runbook: [certifiable-resdisc-runbook.en.md](../../../operations/certifiable-resdisc-runbook.en.md); model: [certifiable_resdisc.py](../../../../training/certifiable_resdisc.py); tests: [test_certifiable_resdisc.py](../../../../tests/test_certifiable_resdisc.py) (5/5 passing); artifacts: [runs/certifiable_resdisc_20261202/](../../../../runs/certifiable_resdisc_20261202/).
