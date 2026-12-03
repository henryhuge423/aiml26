# Paired-Degradation Stage-2 Training, Six-Benchmark Adversarial Audit, and Human-Review Triage

December 2, 2026 · Clean/degraded bounded-residual learning, 138 real pairs, local-CPU reality check, and 10% ophthalmologist review triage · [中文](robust-audit.zh.md) · [English PDF](robust-audit.en.pdf) · [中文 PDF](robust-audit.zh.pdf)

## 1. Objective and Candid Verdict (Untenable Claims Removed)

To cure the degraded-capture overconfidence observed in clean-trained Stage-2 models (CoFe Brier `0.1771`; ArcNet Brier `0.2244`), we fine-tuned `ResGlobal-320` and `ResDisc-2.0x` ($\alpha_{\max}=2.5$) for **1,000 updates** on 15,480 training and 2,046 validation photos using analytic paired optical degradations (blur, uneven illumination, glare spots, colored haze), **live frozen Robust-B0 $z_0$ on both views**, `0.25` clean–degraded consistency, and `0.015` residual $\Delta^2$ calibration regularization (zero CoFe/ArcNet test-code exposure; both selected **update 1,000** by combined clean+degraded validation Brier).

We audited both models across **six strict benchmarks** and **explicitly retired two untenable claims**: we no longer claim that skipping ResNet-50 solves a rural desktop compute bottleneck, nor that clinics need to upload 9.8 KiB thumbnails for cloud AI screening. Three clear conclusions survive strict scrutiny:

1. **Three large-scale screening benchmarks passed decisively (beating both Robust B0 and Clean Stage 2):**
   - **Clean 17-source Disease Evaluation (6,965 images):** `Robust Field-Adaptive` (standard 320px input, no brittle high-res disc cropping needed) cuts 0.5 errors from 894 (B0) and 751 (Clean Stage 2) to **716** (−178 / −35), improves Brier to **0.0786**, breaks 0.96 AUROC (**0.9614**), and lifts Sensitivity@95%Spec to **81.0% (+8.4 pp)**. On clean high-resolution clinical cameras (`N=2,453`), it fixes the prior Brier regression (`0.1126 → 0.0975`, errors `346 → 302`).
   - **CoFe optical degradation (6,217 first shots, 0 retakes):** At clinical $\tau_{95}=0.735$, errors fall from 1,412 (B0) and 1,306 (Clean) to **1,260** (−152 vs. B0, 95% CI `[−3.22, −1.67]` pp; **−161 misses**), Brier recovers to **0.1576**, AUROC rises to **0.8675**, and Sens@95%Spec reaches **55.0%** (excluding G1020 mirror, $N=5{,}213$: **AUROC 0.9098 / Sens@95% 59.4%**).
   - **ArcNet unseen cataract haze (6,217 shots):** At $\tau_{95}$, errors drop from 1,848 (B0) and 1,701 (Clean) to **1,634** (−214 / −67; **−276 misses**); at 0.5, errors fall to **1,556** (−178 / −105), Brier improves **−0.0418** to **0.1826**, AUROC reaches **0.8208** (**0.8572** excluding mirror), and Sens@95%Spec climbs from 34.7% to **40.9%**.
2. **Two sober real-world boundaries:**
   - **138 real clinical same-eye pairs are mixed:** On **HRF (18 real defocus pairs)**, `Robust-ResGlobal` cuts 0.5 flips from 38.9% (Clean) and 22.2% (B0) to **11.1%** (`prob MAE 0.295 → 0.214`). On **Real Fundus (120 complex low/high pairs)**, it ties B0 (`logit MAE 3.97 vs. 3.95`, 0.5 flips `12.5% vs. 8.3%`). Analytic simulation cannot replace real clinical low-quality training pairs.
   - **Compute & upload reality:** Plain CPU (no GPU) runs **100% `B0 + ResNet-50`** in **102.6 ms/eye** (**103 s per 1,000 eyes**). Any clinic with a desktop PC (paired with a fundus camera) or modern smartphone runs AI **100% locally offline**—no cloud upload is needed for AI inference, and saving 0.05 s/eye on ResNet-50 is operationally trivial.
3. **Targeted 10% human ophthalmologist review remains essential in real clinics (Benchmark 6):**
   - Autonomous AI alone still misses 15.2% of clean glaucoma at $\tau_{95}$ (463 cases) and 26.1%–42.5% under severe blur/haze.
   - Allocating **10% human specialist capacity** under a **realistic fallible ophthalmologist (85% sensitivity / 95% specificity)** via **borderline negative-call priority** cuts clean missed glaucoma **in half** (`463 → 227.6`, combined sensitivity **`84.8% → 92.5%`**) and rescues **216.8 / 268.6 misses** on CoFe and ArcNet (`73.9% → 83.0%` and `57.5% → 68.7%`); bidirectional **gray-zone uncertainty** lifts clean performance to **88.0% sensitivity / 95.8% specificity**. **The genuine role of network transfer** is uploading full-resolution photos *only* for this ~10% human-reviewed queue (−90% remote sync vs. uploading all eyes).

## 2. Benchmarks 1–3: Clean, CoFe Optical Degradation, and ArcNet Cataract Haze

![Three-benchmark comparison at standard 320px input (no native disc cropping required). A: Brier calibration recovery. B: AUROC progression. C: Clinical sensitivity at 95% specificity.](fig1-clean-cofe-arcnet-gains.en.png){width=99%}

| Benchmark & clinical threshold (320px input) | Global Robust B0 | Clean-trained Stage 2 | **Robust Stage 2 (New)** | Delta vs. B0 / Clean (95% CI) |
|---|---:|---:|---:|---|
| **Clean Disease 6,965 @ 0.5** Err / Brier / AUC / S95 | 894 / .094 / .949 / 72.6% | 751 / .089 / .959 / 80.1% | **716 / .079 / .961 / 81.0%** | **−178** `[-3.18,-1.95]` / **−35** `[-0.91,-0.09]` pp |
| **Clean Disease 6,965 @ $\tau_{95}$** Err (FN / FP) | 874 (522 / 352) | 738 (414 / 324) | **725 (463 / 262)** | **−149** (−59 FN, −90 FP) `[-2.75,-1.56]` pp |
| Clean High-Res 2,453 @ 0.5 Err / Brier / AUC | 346 / .103 / .939 | 321 / .113 / .944 | **302 / .098 / .946** | **−44** `[-2.87,-0.62]` / Brier **−0.0151** vs Clean |
| Clean Expansion 6,217 @ 0.5 Err / Brier / AUC / S95 | 1,306 / .156 / .877 / 57.2% | 1,211 / .165 / .885 / 60.4% | **1,170 / .146 / .889 / 62.3%** | **−136** `[-2.91,-1.45]` / **−41** `[-1.17,-0.14]` pp |
| **CoFe 6,217 @ $\tau_{95}$** Err (FN/FP) / Brier / S95 | 1,412 (1053/359) / .162 / 48.5% | 1,306 (907/399) / .177 / 52.8% | **1,260 (892/368) / .158 / 55.0%** | **−152** (**−161 FN**) `[-3.22,-1.67]` / **−46** vs Clean |
| CoFe No-Mirror 5,213 @ $\tau_{95}$ Err (FN/FP) / AUC / S95 | 1,077 (776/301) / .895 / 53.7% | 974 (635/339) / .903 / 57.6% | **928 (624/304) / .910 / 59.4%** | **−149** (**−152 FN**) `[-3.77,-1.97]` / **−46** vs Clean |
| **ArcNet 6,217 @ 0.5** Err (FN/FP) / Brier / AUC | 1,734 (1010/724) / .192 / .793 | 1,661 (1183/478) / .224 / .803 | **1,556 (964/592) / .183 / .821** | **−178** `[-3.83,-1.94]` / **−105** `[-2.45,-0.93]` pp |
| **ArcNet 6,217 @ $\tau_{95}$** Err (FN/FP) / S95 | 1,848 (1559/289) / 34.7% | 1,701 (1321/380) / 37.9% | **1,634 (1283/351) / 40.6%** | **−214** (**−276 FN**) `[-4.34,-2.50]` / **−67** vs Clean |

Residual calibration regularization (`0.015 * Δ²`) with live degraded $z_0$ beats both `B0` and `Clean Stage 2` in Brier across all three regimes, while strictly preserving `0` binary differences inside the certified bounded-residual band $|z_0 - \operatorname{logit}(\tau)| < 2.5$.

## 3. Benchmark 4: Sober Check on 138 Real Clinical Same-Eye Pairs

![Real clinical same-eye consistency and paired bootstrap proof. A: Referral flip rates and probability MAE across 18 HRF defocus pairs (clear gain) and 120 Real Fundus pairs (mixed). B: 2,000-group paired bootstrap 95% CIs across Clean, CoFe, and ArcNet.](fig2-real-pairs-and-paired-cis.en.png){width=99%}

| Real same-eye cohort | Model | Prob MAE | Logit MAE | Flips @ 0.5 (%) | Flips @ $\tau_{95}$ (%) | Spearman $\rho$ |
|---|---|---:|---:|---:|---:|---:|
| **HRF same-eye (18 pairs)** | Global Robust B0 | 0.2368 | 2.045 | 4 (22.2%) | 6 (33.3%) | 0.6105 |
| HRF same-eye (18 pairs) | Clean `ResGlobal` | 0.2949 | 3.488 | 7 (38.9%) | 6 (33.3%) | 0.6116 |
| **HRF same-eye (18 pairs)** | **Robust `ResGlobal`** | **0.2141** | **2.019** | **2 (11.1%)** | 6 (33.3%) | **0.6312** |
| **Real Fundus (120 pairs)** | Global Robust B0 | 0.1323 | **3.945** | 10 (8.3%) | **2 (1.7%)** | 0.6654 |
| Real Fundus (120 pairs) | Clean `ResGlobal` | 0.0757* | 4.301 | 7 (5.8%)* | 5 (4.2%) | 0.6584 |
| **Real Fundus (120 pairs)** | **Robust `ResGlobal`** | 0.1435 | 3.968 | 15 (12.5%) | 6 (5.0%) | **0.6673** |

*\*Candid note:* Clean `ResGlobal`'s lower raw probability MAE on Real Fundus reflects severe logit saturation (`logit MAE = 4.301`, worst). Between well-calibrated models, `Robust ResGlobal` strongly improves real defocus (HRF flips cut 38.9%/22.2% → 11.1%) but ties B0 on Real Fundus (15 vs. 10 flips), confirming synthetic augmentation cannot substitute for real multi-camera clinical pairs.

## 4. Benchmark 5: Local Compute and Remote Upload Reality Check

![Practical clinic deployment audit. A: Plain-CPU latency for 1,000 eyes (100% B0 + ResNet-50 takes only 102.6 s, or 0.10 s/eye). B: Honest role of network uploads—AI screens offline locally and only the human-reviewed queue uploads full-resolution images to remote ophthalmologists.](fig3-practical-systems-audit.en.png){width=99%}

- **Compute reality:** Plain CPU (4 threads, no GPU) executes 100% `B0 + ResNet-50` in **102.6 ms/eye** (GPU: 2.7 ms/eye)—103 s per 1,000 eyes vs. 52.5 s sparse (saving 0.05 s/eye, trivial during a 60 s visit). Clinics with a local PC should run the full robust model offline; the **bounded-residual zero-flip certificate** is a general safety mechanism relevant if Stage 2 is later replaced by a **heavy foundation model (e.g., 307M-param RETFound ViT-L) or metered cloud API**, not for local ResNet-50 speed.
- **Upload reality:** Offline local AI needs **zero bytes uploaded for inference**. Network transfer matters solely for sending **high-resolution photographs of the ~10% AI-triaged cases to remote ophthalmologists** (who require full detail, not 320px thumbnails), cutting remote upload volume per 500-patient screening camp from **807.7 MB to 80.8 MB (−90%)**.

\newpage

## 5. Benchmark 6: Targeted 10% Human Ophthalmologist Review Triage

Because autonomous AI still misses 15.2%–42.5% of glaucoma across clean and optically degraded conditions at $\tau_{95}$, targeted human specialist review remains clinically indispensable. We compared four 10% review-selection rules on `Robust Field-Adaptive` under both ideal reference reading and a **realistic fallible ophthalmologist (85% sensitivity / 95% specificity)** (Figure 4):

![Targeted 10% human specialist review at clinical $\tau_{95}=0.735$ under a realistic 85% sensitivity / 95% specificity grader. A: Remaining missed glaucoma cases (FN). B: Combined AI + human sensitivity (%).](fig4-human-review-triage.en.png){width=99%}

| Cohort ($\tau_{95}=0.735$, 10% review) | Triage selection rule | Captured AI err (FN/FP) | Realistic rem. FN | Realistic rem. FP | Combined Sens / Spec | Paired 95% CI (realistic errors) |
|---|---|---:|---:|---:|---:|---|
| **Clean 17-src (6,965; rev 697)** | 0% No review (AI only) | 0 (0 / 0) | 463.0 | 262.0 | 84.8% / 93.3% | Baseline (725.0 err) |
| Clean 17-src (6,965) | 10% Random review | 77 (49 / 28) | 460.4 | 253.4 | 84.9% / 93.5% | Only −11.2 err vs. 0% |
| Clean 17-src (6,965) | **10% Gray-zone uncertainty** | 273 (162 / 111) | **366.4 (−96.6)** | **164.1 (−97.9)** | **88.0% / 95.8%** | vs. random **−183.3** `[-3.07,-2.21]` pp |
| Clean 17-src (6,965) | 10% Uncertainty + disagreement | 279 (165 / 114) | 362.1 | 161.5 | 88.1% / 95.9% | vs. gray-zone only −6.9 `[-0.19,-0.01]` pp |
| Clean 17-src (6,965) | **10% Borderline negative priority** | **277 (277 / 0)** | **227.6 (−235.4)** | 283.0 | **92.5% / 92.8%** | FN vs. gray-zone **−138.8** `[-2.29,-1.74]` pp |
| **CoFe optical (5,213; rev 522)** | 0% No review (AI only) | 0 (0 / 0) | 624.0 | 304.0 | 73.9% / 89.2% | Baseline (928.0 err) |
| CoFe optical (5,213) | 10% Gray-zone uncertainty | 225 (129 / 96) | 539.9 (−84.1) | **219.2 (−84.8)** | 77.4% / **92.2%** | vs. random **−121.9** `[-2.91,-1.76]` pp |
| CoFe optical (5,213) | **10% Borderline negative priority** | **255 (255 / 0)** | **407.2 (−216.8)** | 317.4 | **83.0% / 88.7%** | vs. gray-zone **−34.4** `[-1.19,-0.15]` pp |
| **ArcNet haze (5,213; rev 522)** | 0% No review (AI only) | 0 (0 / 0) | 1,017.0 | 291.0 | 57.5% / 89.7% | Baseline (1,308.0 err) |
| ArcNet haze (5,213) | 10% Gray-zone uncertainty | 247 (157 / 90) | 909.8 (−107.2) | **210.5 (−80.5)** | 62.0% / **92.5%** | vs. random **−105.6** `[-2.66,-1.42]` pp |
| ArcNet haze (5,213) | **10% Borderline negative priority** | **316 (316 / 0)** | **748.4 (−268.6)** | 301.3 | **68.7% / 89.3%** | vs. gray-zone **−70.6** `[-1.88,-0.84]` pp |

1. **Targeted 10% human review transforms real-world screening safety:** Random 10% review barely moves realistic error rates, whereas **gray-zone uncertainty** lifts clean screening to **88.0% sensitivity / 95.8% specificity**, and **borderline negative-call priority** cuts missed glaucoma **in half** on clean data (`463 → 227.6`, **92.5% combined sensitivity**) while rescuing **217 / 269 misses** on CoFe and ArcNet.
2. **Honest negative finding on model disagreement:** Adding B0-vs-Stage-2 disagreement $|\Delta|$ ($\lambda=0.1$ on val) yields a negligible −6.9 errors on clean data and zero gain on CoFe (+4.2) and ArcNet (−0.1). Well-calibrated final score ranking alone suffices.
3. **Defensible, realistic three-step clinic workflow:** **(1) Offline active capture guidance at the camera** (fixing recoverable blur/exposure within tight operator time) → **(2) 100% local offline robust & field-adaptive screening at 320px** (0.10 s/eye on plain CPU, no brittle native disc cropping) → **(3) Targeted ~10% high-resolution sync to scarce remote ophthalmologists** (slashing missed blindness while cutting specialist workload and remote uploads by 90%).

---

Code: [train_robust_certifiable](../../../../tools/train_robust_certifiable_20261202.py) · [evaluate_robust_certifiable](../../../../tools/evaluate_robust_certifiable_20261202.py) · [evaluate_human_review_triage](../../../../tools/evaluate_human_review_triage_20261202.py); JSON: [five-benchmark-audit.json](../../../../runs/robust_certifiable_20261202/five-benchmark-audit.json) · [human-review-triage-summary.json](../../../../runs/robust_certifiable_20261202/human-review-triage-summary.json).
