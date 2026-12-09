---
title: "GlauCoDoc: integrating the v2 pitch and Q&A appendix"
date: "December 8, 2026"
---

The integrated presentation combines the detailed v2 pitch with the latest four-slide Q&A appendix: 13 slides in total. The formal pitch remains nine slides and ends with the research question, innovation and key results. The slide-show range is set to slides 1–9; slides 10–13 are available by manual navigation during questions. A separate nine-page pitch PDF supports rehearsal. The supplied v2, previous 13-slide version and earlier full appendix are preserved.

## Main-slide changes

Slide 3 retains the three-stage input–model–output diagram and enlarges key text. It introduces local optic-disc features, gradient-boosted trees, EfficientNet-B0 plus ResNet-50, and borderline-negative review priority. Training scale is visible in the pitch: 767 action-policy images and 24,544 simulated capture states; 15,480 disease-training images from 14 datasets. Known patients and confirmed image families are grouped within splits; patient independence cannot be established for every source.

Slide 5 retains v2's matched-budget retake curves and missed-case panel, emphasizing the 25% error reduction at 462 simulated retakes. Its headline now states this specific result, rather than implying consistent superiority when the policies are nearly tied at 1.8 retakes per image. Slide 6 retains offline speed, model comparisons, simulated degradation and four review-selection rules, with clearer chart labels, larger text, evaluation cohorts and reader assumptions.

Slide 7 labels clinical partnerships as proposed and makes validation precede wider rollout. Slide 8 aligns engineers' costs with the script's USD 150,000 and adds USD 140,000 for study operations and specialist readers plus a USD 50,000 reserve. Cameras receive USD 48,000; regulatory advice and submissions 40,000; travel 30,000; registration and compliance 22,000; training 20,000. The two-year total is USD 500,000. These are planning allowances, not verified regulatory fees.

## Numerical review

| Result | Evaluation cohort and verified values |
|:--|:--|
| Matched retakes | 770 reserved AIROGS images: 385 referable and 385 nonreferable. At 462 sequential simulated retakes, errors 144→108, misses 127→83 and false positives 17→25. The paired 95% interval is 20–53 fewer errors. Threshold: 0.599103. |
| Offline screening | 6,965 clean images from 17 sources, pooling rule-development and test roles. AUROC 0.9490→0.9614. AUROC measures positive-versus-negative ranking; higher is better. Measured four-thread CPU inference is about 0.10 seconds per image. |
| Degraded screening | CoFe optical degradation and ArcNet additional persistent haze each use 6,217 images. At the fixed 0.735071 threshold, misses decrease by 161 and 276 versus B0. These are simulated-condition results, rather than additional diagnoses in real cataract patients. |
| Simulated review | 697 of 6,965 clean images are reviewed, assuming reader sensitivity of 85% and specificity of 95%. Borderline-negative priority changes sensitivity 84.8%→92.5%, specificity 93.3%→92.8% and expected misses 463→227.6. The budget counts images. |

Retake, screening and review results come from separate experiments; their improvements cannot be added together. The demonstrated workbench predicts image-detail gain, while the research retake policy predicts screening benefit. The method slide and appendix retain this distinction. The second same-eye demonstration photo already existed and does not establish that the recommended action caused the improvement.

## Appendix, script and delivery

The four appendix slides cover data and evaluation sets, model architecture and training choices, matched-workload results, and validation with next steps. The architecture slide adds action-head counts, feature dimensions, the bounded-residual equation and selected checkpoints. Robust B0 uses the selected additional update 600 rather than final update 1,200; residual branches use selected and final update 1,000. The original v2 technical backup and earlier detailed appendix notes are retained in corresponding speaker notes.

The script's main wording, speaker allocation and demonstration sequence remain. Necessary edits concern images versus eyes, simulated haze, budget wording and appendix references. Slide 9 adds an optional ten-second closing. The additional detail supports visual inspection and Q&A and does not need to be read aloud. The spoken English is approximately 780 words. Rehearse toward 4 minutes 50 seconds and measure compliance with the five-minute hard limit; the 35-second demonstration is part of that time.

Delivery checks cover all 13 PPT/PDF pages, text overflow, every retake-curve point against source records, four review rules, media hashes, animation targets and font parts. Slides 3, 4, 5 and 6 retain v2's timing XML; all input media content is preserved. The PDF is exported from the final PPT and shows static animation frames. Four Arial faces are included through the Windows font-embedding API.

Numerical sources are the frozen `expanded_20261113` release, reserved `task_capture_test_20261201` records, and `robust_certifiable_20261202` screening and review records.

Build source: `tools/integrate_presentation_v2_20261208.py`.

This directory includes English/Chinese Markdown, PDF and LaTeX, complete slide previews, a verification record and speaker-note differences.
