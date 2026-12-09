---
title: "GlauCoDoc: presentation layout and information density"
date: "December 8, 2026"
---

Visual review confirmed that slides 3, 6 and 8 of the first integrated version were too dense. The method slide repeated inputs, models, outputs and reasons. The results slide combined speed, two degradation comparisons, four review rules and specificity. The budget slide listed every cost. Some second-line card text had inconsistent alignment. Enlarging text also exposed close spacing between headings and arrows, a chart header extending beyond its panel, and a false-alarm number wrapping onto its own line.

The revised formal presentation remains nine slides and ends on the summary. The appendix now has five slides. The pitch retains architecture, training scale, retake curves, core screening and review results, and the two-year implementation plan. Detailed statistics and costs support questions. Main-slide speaker notes and speaker allocation are unchanged.

| Main slide | Retained and improved | Detail location |
|:--|:--|:--|
| 3: Three-stage method | Three input–model–output columns, without repeated questions and reasons; consistent alignment. Highlights 15,480 training photos, 14 datasets and 767 policy-training images. Visible English words decrease from about 158 to 94. | A02: 28 local features, embedding dimensions, 24,544 simulated states, 54 candidate heads and checkpoint selection. |
| 5: Retake results | Full budget curves, 462 retakes, errors 144→108 and misses 127→83. Larger labels; two secondary annotations removed. | A03: confidence interval, false positives, one-retake-limit results and thresholds. |
| 6: Screening and review | Emphasizes 0.10 seconds, AUROC 0.949→0.961 and sensitivity 84.8%→92.5%. The review chart shows no review, random review and borderline-negative priority. Retains 276 fewer misses under simulated haze. | A03: full review-rule and specificity table. A04: three evaluation conditions and 59, 161 and 276 fewer misses. |
| 7–8: Implementation and budget | Shorter implementation text. Groups USD 290,000 for engineering and study, 68,000 for cameras and training, 62,000 for regulatory planning, and 80,000 for travel and reserve; total USD 500,000 over two years. | New A05: itemized costs, planning assumptions and mapping to the main slide. |
| 9: Summary | Research question and innovation on the left; two key results on the right. Smaller closing text and more spacing. | Brief cohort labels remain in the footer and notes. |

This arrangement serves the course criteria: the pitch briefly introduces architecture and data choices, answers the research question with curves and comparisons, and explains clinical implementation, equipment and funding. The appendix supports five minutes of questions without increasing the formal pitch's slide count. Supplementary chart details do not need to be read aloud.

Evaluation scope is unchanged. Retake curves use 770 reserved AIROGS images, with 385 referable and 385 nonreferable, in simulated replay. Screening and review use 6,965 clean images from 17 sources, pooling development and test roles. The 697 simulated reviews assume reader sensitivity of 85% and specificity of 95%. Degraded-condition results use 6,217 images. These experiments were conducted separately. The demonstrated workbench predicts detail gain; the research policy predicts screening benefit.

All main-slide notes match the first integrated version. Slide 3 still uses two clicks for subsequent stages; slides 5 and 6 retain one result reveal each. Slide 4 preserves its media and animation timing. Delivery checks cover all 14 PPT/PDF pages, main and appendix previews, horizontal and vertical text overflow, retake curves, degraded-condition results and budget totals. The previous deck and historical reports remain. This directory contains English/Chinese Markdown, PDF, LaTeX and verification records.
