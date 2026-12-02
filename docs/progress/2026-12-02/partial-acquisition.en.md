# Active acquisition for glaucoma screening when retakes only partly improve image quality

December 2, 2026 · [中文](partial-acquisition.zh.md) · [English PDF](partial-acquisition.en.pdf)

**At equal capture counts on 6,217 evaluation images, the benefit depended on the simulator condition.** In CoFe replay, two-step task value made 51 fewer errors than local detail. With a persistent ArcNet cataract-like component, the difference shrank to one error. The same network's immediate and two-step policies performed similarly in both conditions.

## Study design

The December 1 replay allowed each adjustment to remove one local defect entirely. On 770 AIROGS test images, with 462 additional captures each, the sequential task-value and local-detail policies made 108 and 144 errors, respectively. This study asks how task-directed allocation performs when adjustments can fail or recover only part of the lost image quality. [Previous report](../2026-12-01/task-directed-acquisition/task-acquisition.en.md)

- **Cohort.** We fit the acquisition policies on 1,882 images from seven sources in the original disease-model validation partition. Evaluation uses 6,217 images from 18 sources, including 485 RIM-ONE DL images and 1,004 images from a third-party glaucoma mirror. Known association groups do not overlap between policy fitting and evaluation. The 768 AIROGS images come from the 770 test images evaluated on December 1.
- **Retake replay.** CoFe-Net author code simulates blur, uneven illumination, and bright spots across the retinal field. For each image and active defect, the simulation draws one outcome per action. The assigned failure probability is 20%. A successful adjustment keeps 25% to 50% of the original degradation blend weight. The second condition adds an ArcNet cataract-like component that persists through all three adjustments. Both conditions use the same source images. [CoFe-Net](https://arxiv.org/abs/2005.05594) · [ArcNet](https://github.com/liamheng/Annotation-free-Fundus-Image-Enhancement) · [RIM-ONE DL](https://github.com/miag-ull/rim-one-dl)
- **Action value.** The EfficientNet-B0 checkpoint at update 2,400 and threshold 0.599103 are fixed. The value network uses brightness and sharpness features, summaries of pixel-quality maps, a disease score, compressed disease features, and action history. It predicts the reduction in Brier loss for the next action and the discounted gain with one further action. Brier loss is squared error between a probability and its label. The two-step policy ranks by predicted gain per capture and updates its ranking after each retake. The detail control learns gains in structural similarity near the optic disc.
- **Training.** An association-group split assigned 1,318 images to internal fitting and 564 to selection. All three network variants selected update 200. We refit each variant with three seeds on all 1,882 policy-training images and averaged the predictions. The two partial-improvement conditions yielded 3,764 training episodes and 30,112 states.

\newpage

## Classification errors at equal capture counts

Capture budgets are assigned separately by source. The primary comparison uses approximately 0.6 retakes per image. Policies receive the same number of attempts within each condition. The table shows total classification errors, with misses and false positives in parentheses. Labels retain their source definitions, including referral status in AIROGS and glaucoma diagnosis or optic neuropathy in other sources.

| Policy | CoFe | CoFe + ArcNet |
|-------------------------------------------|------------------:|------------------:|
| First capture (0 retakes) | 1,468 (779 / 689) | 1,960 (1,542 / 418) |
| Local detail (3,735 retakes) | 1,378 (647 / 731) | 1,884 (1,508 / 376) |
| Immediate task value, trees | 1,358 (640 / 718) | 1,882 (1,501 / 381) |
| Same network, immediate value | 1,324 (609 / 715) | 1,884 (1,488 / 396) |
| **Same network, two-step value** | **1,327 (610 / 717)** | **1,883 (1,485 / 398)** |

![Classification errors across matched budgets. Each point summarizes all 6,217 images under one simulator condition.](capture-budget.en.png){width=99%}

Against local detail, the two-step policy changed the error rate by **−0.82 percentage points** in CoFe replay (paired 95% interval **[−1.23, −0.42]**) and by **−0.02 points** with ArcNet added (**[−0.36, +0.34]**). With ArcNet, 23 fewer misses came with 22 more false positives. The two-step and immediate network policies differed by three errors and one error, respectively, with both intervals crossing zero. The results support task-based ranking under CoFe, while the incremental benefit of two-step estimates remains uncertain.

\newpage

## Variation across sources

![Paired error-rate difference between two-step value and local detail at the matched primary budget. Negative values favor two-step value. Lines show 95% intervals from 2,000 association-group bootstrap draws. The plot shows the pooled result and sources with at least 300 images.](source-comparison.en.png){width=95%}

On 485 RIM-ONE DL images with 291 retakes, errors declined from 281 to 271 under CoFe and from 246 to 245 with ArcNet added. Under CoFe, the two-step policy still called 250 of 313 normal images positive, highlighting how results varied by source under a common threshold. The third-party mirror accounted for 18 of the 51 fewer CoFe errors. AIROGS replay yielded three fewer errors and four more errors in the two conditions, respectively, with both intervals crossing zero. Source-level intervals are descriptive.

The intervals treat the original queue allocations as fixed and estimate sampling variability in paired image outcomes. The simulator defines how much each adjustment can improve an image. The replay also fixes the crop location and retinal field using each original reference image. Same-eye retakes with recorded camera adjustments are needed to test whether the gains carry over to physical acquisition.

The next same-eye study can compare immediate task value with local detail, recording the actual adjustment, device, failures and residual defects. That comparison provides the baseline for testing whether planning adds a reproducible gain.

The auxiliary pixel-quality model used 100 FunPiQ annotations on EyeQ photos for fitting and selection. The selected epoch 9 achieved a mean intersection over union of 0.563 across the three foreground classes on the 30-image internal group holdout. [FunPiQ](https://papers.miccai.org/miccai-2026/0410-Paper3819.html)

[Run guide and full results](../../../runs/publication_acquisition_20261201/README.en.md) · [Evaluation protocol](../../../configs/publication_acquisition_20261201/evaluation-20261202.json) · [Verification](../../../runs/publication_acquisition_20261201/verification.json)
