# Eye Sentinel manuscript tables

## Table 1 · Study cohorts and data roles

| Dataset | Partition | n | Role |
| --- | --- | ---: | --- |
| **Disc localization and local image quality** |  |  |  |
| Chákṣu | Fitting | 414 | Expert disc contours, regional SSIM and action gain fitting |
| Chákṣu | Held-out selection | 103 | Segmenter selection and local detail replay |
| Chákṣu | Geometric evaluation | 229 | Disc crop containment and coverage across three camera types |
| **Controlled acquisition** |  |  |  |
| AIROGS-Light | Policy cohort | 767 | 536 for fitting and 231 for model selection |
| AIROGS-Light | Development | 773 | Budget and cost-based stopping analysis |
| AIROGS-Light | Reserved test | 770 | 385 referable and 385 nonreferable |
| **Acquisition with partial optical recovery** |  |  |  |
| Cross-source | Policy cohort | 1882 | Seven sources, with 1318 for fitting and 564 for model selection |
| Cross-source | Evaluation | 6217 | 18 sources, 2689 source-label positives and 5339 association groups |
| **Robust screening reader** |  |  |  |
| Pooled datasets | Fitting | 15480 | Model fitting across 15 sources |
| Pooled datasets | Validation | 2046 | Checkpoint selection |
| Pooled datasets | Clean evaluation | 6965 | Screening evaluation across 17 sources |
| **Archived same-eye pairs** |  |  |  |
| Real Fundus | Quality pairs | 120 | Reader consistency on all pairs. Image selection on a held-out subset of 60 pairs |
| HRF | Quality pairs | 18 | Image selection and reader consistency |

Counts refer to photographs or, in the last section, to same-eye pairs. The cross-source evaluation includes 768 photographs from the 770-photograph AIROGS-Light reserved test. Removing 1004 images from the third-party mirror leaves 5213 photographs. Disease labels follow the definitions of the original datasets. HRF, High-Resolution Fundus Image Database. SSIM, structural similarity index.

[Data roles](../../runs/multiview_acquisition_20261202/dataset-roles.csv) · [Cross-source cohort](../../runs/publication_acquisition_20261201/cohort-summary.json) · [Real-pair selection](../../runs/capture_20261201/pairs-summary.json) · [Robust reader audit](../progress/2026-12-02/robust-stage2-audit/robust-audit.en.md)

[Table 2 · Results across all study components](results-table.en.md)
