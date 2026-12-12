# Table 2 · Eye Sentinel results across all study components

Acquisition rows report total errors (false negatives / false positives) and Brier score where available. Budgets count retakes unless marked as reviews. Screening comparisons for acquisition use a frozen EfficientNet-B0 at 0.599103. The fusion and miss-cost experiments use a separate reader at 0.50. The robust-reader threshold is 0.735071 unless noted. FN = false negatives. FP = false positives. SSIM = structural similarity on a 0–100 scale. pp = percentage points. Δ = candidate minus comparator.

| Evaluation | Budget | Arm or comparison | Result | Effect or interpretation |
| --- | ---: | --- | --- | --- |
| **A. Main retake results** |  |  |  |  |
| AIROGS test (770) | 0 | Clean resized reference | 72 (53 / 19) · 0.0735 | Controlled local-degradation replay |
| AIROGS test (770) | 0 | Degraded first capture | 216 (199 / 17) · 0.1709 | Controlled local-degradation replay |
| AIROGS test (770) | 462 | Defect matching, single | 170 (144 / 26) · 0.1364 |  |
| AIROGS test (770) | 462 | Uncertainty × defect, single | 170 (144 / 26) · 0.1388 |  |
| AIROGS test (770) | 462 | Detail gain, single | 152 (133 / 19) · 0.1222 |  |
| AIROGS test (770) | 462 | Diagnostic gain, single | 136 (115 / 21) · 0.1159 | −16 errors [−29, −2] vs detail gain |
| AIROGS test (770) | 462 | Defect matching, sequential | 176 (150 / 26) · 0.1415 |  |
| AIROGS test (770) | 462 | Uncertainty × defect, sequential | 165 (139 / 26) · 0.1398 |  |
| AIROGS test (770) | 462 | Detail gain, sequential | 144 (127 / 17) · 0.1205 |  |
| AIROGS test (770) | 462 | Diagnostic gain, sequential | 108 (83 / 25) · 0.1042 | −36 errors [−53, −20] vs detail gain |
| CoFe (6,217) | 0 | First capture | 1,468 (779 / 689) · 0.1821 |  |
| CoFe (6,217) | 3,735 | Detail gain | 1,378 (647 / 731) · 0.1741 |  |
| CoFe (6,217) | 3,735 | Diagnostic gain, immediate trees | 1,358 (640 / 718) · 0.1715 |  |
| CoFe (6,217) | 3,735 | Diagnostic gain, immediate network | 1,324 (609 / 715) · 0.1694 |  |
| CoFe (6,217) | 3,735 | Diagnostic gain, two-step network | 1,327 (610 / 717) · 0.1695 | Δ −0.82 pp [−1.23, −0.42] vs detail |
| CoFe (6,217) | 3,735 | Two-step − immediate network | +3 errors | Δ +0.05 pp [−0.05, +0.14] |
| CoFe + haze (6,217) | 0 | First capture | 1,960 (1,542 / 418) · 0.2203 |  |
| CoFe + haze (6,217) | 3,735 | Detail gain | 1,884 (1,508 / 376) · 0.2122 |  |
| CoFe + haze (6,217) | 3,735 | Diagnostic gain, immediate trees | 1,882 (1,501 / 381) · 0.2116 |  |
| CoFe + haze (6,217) | 3,735 | Diagnostic gain, immediate network | 1,884 (1,488 / 396) · 0.2125 |  |
| CoFe + haze (6,217) | 3,735 | Diagnostic gain, two-step network | 1,883 (1,485 / 398) · 0.2130 | Δ −0.02 pp [−0.36, +0.34] vs detail |
| CoFe + haze (6,217) | 3,735 | Two-step − immediate network | -1 error | Δ −0.02 pp [−0.19, +0.18] |
| CoFe without mirror (5,213) | 0.6/photo | Detail → two-step diagnostic gain | 1,010 → 977 errors | −33 errors |
| **B. Budget, allocation and stopping** |  |  |  |  |
| AIROGS test (770) | 231 | Sequential detail / diagnostic / defect | 173 / 147 / 200 errors | -26 diagnostic vs detail |
| AIROGS test (770) | 462 | Sequential detail / diagnostic / defect | 144 / 108 / 176 errors | -36 diagnostic vs detail |
| AIROGS test (770) | 693 | Sequential detail / diagnostic / defect | 130 / 85 / 158 errors | -45 diagnostic vs detail |
| AIROGS test (770) | 924 | Sequential detail / diagnostic / defect | 107 / 78 / 145 errors | -29 diagnostic vs detail |
| AIROGS test (770) | 1,386 | Sequential detail / diagnostic / defect | 73 / 74 / 122 errors | +1 diagnostic vs detail |
| AIROGS test (770) | 462 | Sequential detail → diagnostic gain | 80.5 → 76.6 SSIM · 404 → 354 eyes retaken | Diagnostic: 416 / 263 / 74 / 17 eyes with 0 / 1 / 2 / 3 retakes |
| AIROGS test (770) | 462 | Diagnostic action allocation | 204 exposure / 168 framing / 90 refocus | 274 / 462 in referable eyes |
| AIROGS test (770) | 462 | Initial distance to decision threshold | 0.304 retaken / 0.473 unretaken | Median absolute score distance |
| AIROGS development (773) | 464 | Single detail → diagnostic gain | 164 → 127 errors | −37 [−51, −23] |
| AIROGS development (773) | 464 | Sequential detail → diagnostic gain | 163 → 107 errors | −56 errors |
| AIROGS development (773) | 1,654 | Stop at predicted gain ≤ 0 | 69 (54 / 15) · 0.0597 |  |
| AIROGS development (773) | 988 | Stop at predicted gain ≤ 0.01 | 72 (55 / 17) · 0.0624 |  |
| AIROGS development (773) | 759 | Stop at predicted gain ≤ 0.025 | 83 (66 / 17) · 0.0695 |  |
| AIROGS development (773) | 517 | Stop at predicted gain ≤ 0.05 | 98 (79 / 19) · 0.0840 |  |
| AIROGS development (773) | 233 | Stop at predicted gain ≤ 0.1 | 144 (128 / 16) · 0.1205 |  |
| **C. Localization, local quality and model selection** |  |  |  |  |
| Chaksu selection (103) | — | Segmented disc locator, epoch 29 | Soft Dice 0.9667 | Selected checkpoint |
| Chaksu geometry (229) | — | Direct regression → segmentation | 169 → 221 valid crops | 73.8% → 96.5% |
| Chaksu validation (515) | — | Five-class degradation classifier | 99.0% balanced accuracy | Simulated defect labels |
| Chaksu (103 photos, 1,236 scenarios) | 742 | Low-quality refocus | 59.90 SSIM from 58.04 |  |
| Chaksu (103 photos, 1,236 scenarios) | 742 | Defect matching | 75.45 SSIM from 58.04 |  |
| Chaksu (103 photos, 1,236 scenarios) | 742 | Predicted detail gain | 81.27 SSIM from 58.04 | +5.82 points [5.02, 6.60] vs defect |
| Chaksu (103 photos, 1,236 scenarios) | 742 | Realized-gain oracle | 81.99 SSIM from 58.04 |  |
| AIROGS internal (231 photos, 924 scenarios) | 555 | Local (28), Brier vs error objective | 165 / 172 errors · 0.1129 / 0.1149 Brier |  |
| AIROGS internal (231 photos, 924 scenarios) | 555 | Local + score (29), Brier vs error objective | 155 / 154 errors · 0.1107 / 0.1124 Brier |  |
| AIROGS internal (231 photos, 924 scenarios) | 555 | Local + score + PCs (61), Brier vs error objective | 150 / 150 errors · 0.1068 / 0.1077 Brier | Brier objective selected on tiebreak |
| **D. Cross-source effects and alternative objectives** |  |  |  |  |
| G1020 third-party mirror (1,004) | ~0.6/photo | Two-step diagnostic − detail | -18 CoFe / +2 haze errors | 95% CI in pp: [−3.09, −0.60] / [−0.50, +0.90] |
| LAG (963) | ~0.6/photo | Two-step diagnostic − detail | -8 CoFe / -10 haze errors | 95% CI in pp: [−1.77, +0.10] / [−1.77, −0.31] |
| AIROGS-Light (768) | ~0.6/photo | Two-step diagnostic − detail | -3 CoFe / +4 haze errors | 95% CI in pp: [−1.69, +0.91] / [−0.39, +1.56] |
| HYGD (737) | ~0.6/photo | Two-step diagnostic − detail | +1 CoFe / +11 haze errors | 95% CI in pp: [−1.09, +1.29] / [−0.28, +3.40] |
| ACRIMA (705) | ~0.6/photo | Two-step diagnostic − detail | -5 CoFe / +1 haze errors | 95% CI in pp: [−1.84, +0.43] / [−0.28, +0.57] |
| RIM-ONE DL (485) | ~0.6/photo | Two-step diagnostic − detail | -10 CoFe / -1 haze errors | 95% CI in pp: [−3.92, −0.41] / [−1.44, +1.03] |
| PAPILA (420) | ~0.6/photo | Two-step diagnostic − detail | -3 CoFe / -3 haze errors | 95% CI in pp: [−2.14, +0.71] / [−1.67, +0.24] |
| ODIR-5K (330) | ~0.6/photo | Two-step diagnostic − detail | -1 CoFe / -1 haze errors | 95% CI in pp: [−0.93, +0.00] / [−0.93, +0.00] |
| KEH (305) | ~0.6/photo | Two-step diagnostic − detail | -1 CoFe / +0 haze errors | 95% CI in pp: [−1.97, +1.31] / [+0.00, +0.00] |
| CoFe (6,217) | 3,735 | Current view / mean probability / fusion | 1,409 / 1,413 / 1,404 errors | Fusion Δ -5 errors [−0.37, +0.21] pp vs current |
| CoFe (6,217) | 3,735 | Fusion, 1× miss weight | 565 FN / 807 FP |  |
| CoFe (6,217) | 3,735 | Fusion, 2× miss weight | 547 FN / 859 FP |  |
| CoFe (6,217) | 3,735 | Fusion, 4× miss weight | 525 FN / 864 FP |  |
| CoFe + haze (6,217) | 3,735 | Current view / mean probability / fusion | 1,705 / 1,734 / 1,721 errors | Fusion Δ +16 errors [−0.16, +0.64] pp vs current |
| CoFe + haze (6,217) | 3,735 | Fusion, 1× miss weight | 937 FN / 790 FP |  |
| CoFe + haze (6,217) | 3,735 | Fusion, 2× miss weight | 912 FN / 837 FP |  |
| CoFe + haze (6,217) | 3,735 | Fusion, 4× miss weight | 884 FN / 867 FP |  |
| **E. Robust reader and real-image tests** |  |  |  |  |
| Clean (6,965) | 0 | Robust-B0 | 874 (522 / 352) · 0.0940 | AUROC 0.9490 |
| Clean (6,965) | 0 | Clean Stage 2 | 738 (414 / 324) · 0.0890 | AUROC 0.9585 |
| Clean (6,965) | 0 | Paired-degradation Stage 2 | 725 (463 / 262) · 0.0786 | AUROC 0.9614 |
| CoFe (6,217) | 0 | Robust-B0 | 1,412 (1,053 / 359) · 0.1623 |  |
| CoFe (6,217) | 0 | Clean Stage 2 | 1,306 (907 / 399) · 0.1771 |  |
| CoFe (6,217) | 0 | Paired-degradation Stage 2 | 1,260 (892 / 368) · 0.1576 |  |
| CoFe + haze (6,217) | 0 | Robust-B0 | 1,848 (1,559 / 289) · 0.1920 |  |
| CoFe + haze (6,217) | 0 | Clean Stage 2 | 1,701 (1,321 / 380) · 0.2244 |  |
| CoFe + haze (6,217) | 0 | Paired-degradation Stage 2 | 1,634 (1,283 / 351) · 0.1826 |  |
| Clean (6,965) | 0 | Paired-degradation Stage 2, operating point | 84.8% sensitivity / 93.3% specificity | Sweep: 81.0% sensitivity at 95% specificity |
| Tested CPU | — | Robust-B0 + ResNet-50 | 102.6 ms per eye | Hardware-specific benchmark |
| HRF same-eye (18 pairs) | — | Sharpness-based image selection | 17 / 18 preferred photos | 0 full-image fallbacks |
| Real Fundus (60 pairs) | — | Sharpness-based image selection | 60 / 60 preferred photos | 3 full-image fallbacks |
| HRF same-eye (18) | — | Robust-B0 / clean / robust Stage 2 | 6 / 6 / 6 flips at 0.735071 | 4 / 7 / 2 flips at 0.50 |
| Real Fundus (120) | — | Robust-B0 / clean / robust Stage 2 | 2 / 5 / 6 flips at 0.735071 | 10 / 7 / 15 flips at 0.50 |
| Real Fundus 00002 | Pair | Lower → higher quality | Both scores <0.001 | Sharpness −8.83 → −6.13 |
| HRF 11 | Pair | Lower → higher quality | Model score 0.753 → 0.016 | Crosses historical reader threshold |
| **F. Simulated specialist review** |  |  |  |  |
| Clean (6,965) | 0 reviews | No review | 84.8% sens. / 93.3% spec. | 463.0 FN / 262.0 FP |
| Clean (6,965) | 697 reviews | Random | 84.9% sens. / 93.5% spec. | 460.4 FN / 253.4 FP |
| Clean (6,965) | 697 reviews | Two-sided gray zone | 88.0% sens. / 95.8% spec. | 366.4 FN / 164.1 FP |
| Clean (6,965) | 697 reviews | Borderline-negative priority | 92.5% sens. / 92.8% spec. | 227.6 FN / 283.0 FP |
| CoFe without mirror (5,213) | 0 reviews | No review | 73.9% sens. / 89.2% spec. | 624.0 FN / 304.0 FP |
| CoFe without mirror (5,213) | 522 reviews | Random | 75.5% sens. / 89.6% spec. | 587.7 FN / 293.2 FP |
| CoFe without mirror (5,213) | 522 reviews | Two-sided gray zone | 77.4% sens. / 92.2% spec. | 539.9 FN / 219.2 FP |
| CoFe without mirror (5,213) | 522 reviews | Borderline-negative priority | 83.0% sens. / 88.7% spec. | 407.2 FN / 317.4 FP |
| Haze without mirror (5,213) | 0 reviews | No review | 57.5% sens. / 89.7% spec. | 1,017.0 FN / 291.0 FP |
| Haze without mirror (5,213) | 522 reviews | Random | 60.5% sens. / 90.0% spec. | 944.7 FN / 281.2 FP |
| Haze without mirror (5,213) | 522 reviews | Two-sided gray zone | 62.0% sens. / 92.5% spec. | 909.8 FN / 210.5 FP |
| Haze without mirror (5,213) | 522 reviews | Borderline-negative priority | 68.7% sens. / 89.3% spec. | 748.4 FN / 301.3 FP |

Intervals are paired 95% intervals. Section D source-level intervals are descriptive. The cross-source haze condition is CoFe + ArcNet. Review outcomes assume a specialist with 85% sensitivity and 95% specificity. Decimal FN and FP in section F are expected counts. The two photographs in each same-eye pair come from archives.

[AIROGS held-out](../../runs/task_capture_test_20261201/evaluation-summary.json) · [AIROGS development](../../runs/task_capture_20261201/evaluation-summary.json) · [Cohort replay](../../runs/publication_acquisition_20261201/evaluation-summary.json) · [Local quality](../../runs/active_capture_20261201/equal-budget-summary.json) · [Fusion](../../runs/multiview_acquisition_20261202/evaluation-summary.json) · [Cost-sensitive replay](../../runs/multiview_acquisition_20261202/cost_sensitive/summary.json) · [Reader audit](../../runs/robust_certifiable_20261202/five-benchmark-audit.json) · [Specialist simulation](../../runs/robust_certifiable_20261202/human-review-triage-summary.json)
