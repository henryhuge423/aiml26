# Figure 5. Same-eye replay illustrates why sharpness and the screening decision can diverge

**Caption.** Yellow outlines and leaders link the optic-disc boxes to their image insets. The action strip reports predicted local structural similarity (SSIM) gains from the lower-quality image. Orange marks the highest predicted gain. **A,** Real Fundus 00002. Refocus was the suggested action (+6.28 points), followed by exposure (+6.00) and reframing (+0.03). In the higher-quality view, log-Laplacian local sharpness increased from −8.83 to −6.13 and paired preference from 0.12 to 0.86. Both historical classifier scores remained below 0.001. **B,** HRF quality pair 11. The suggested action was increased exposure (+28.71 points), followed by reframing (+2.29) and refocus (−0.48). Predicted inferior-rim detail rose from 63.3 to 85.4 and aggregate disc detail from 63.9 to 84.2 on a 0–100 scale. The historical EfficientNet-B0 score fell from 0.753 to 0.016 across its cutoff of 0.599. Circles identify lower-quality views and diamonds identify higher-quality views. Open markers indicate scores below cutoff. Both pairs are archival. The action gains are retrospective forecasts. The HRF quality collection provides no linked reference glaucoma diagnosis for this pair.

**Image credit and reuse.** Panel a uses real clinical photographs from Deng et al.'s Real Fundus release v1.0.0. The release provides public access. The repository, release page and image archive do not specify a standalone license for the dataset images. Confirm permission for the specific photographs before external journal distribution. The project copies are the dataset's registered and cropped photographs as released. [Dataset release](https://github.com/dengzhuo-AI/Real-Fundus/releases/tag/v.1.0.0) · [Source article](https://doi.org/10.1109/JBHI.2022.3187103).

Panel b uses photographs by Jan Odstrčilík from the High-Resolution Fundus (HRF) Image Database, Image Quality Assessment Dataset. The provider states that the database is released under CC BY 4.0 and requests citation of Köhler et al. for use of these quality pairs. These reproductions omit black margins at the sides and add disc-region overlays and insets. [HRF provider and attribution terms](https://www5.informatik.uni-erlangen.de/research/data/fundus-images/index.html) · [Köhler et al.](https://doi.org/10.1109/CBMS.2013.6627771) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Reproducibility

The rendered inputs are the same decoded 24-bit RGB frames used by the archived workbench run. The lower- and higher-quality labels come from the dataset references. The recommendation from the lower-quality image, quality estimates, score and threshold are read from the archived frozen output. Insets use the archived per-image predicted box without changing exposure, colour, or spatial aspect ratio.

| Panel | Capture | Source archive or file | Reviewed RGB frame and inset bounds in pixels |
|---|---|---|---|
| A | Lower quality | `data/external/real_fundus/Real_Fundus.zip` → `Real_Fundus/input/00002.PNG` | `F066.png` · `[1611, 771, 2468, 1628]` |
| A | Higher quality | `data/external/real_fundus/Real_Fundus.zip` → `Real_Fundus/gt/00002.PNG` | `F038.png` · `[1638, 796, 2455, 1613]` |
| B | Lower quality | `data/external_quality/hrf_same_eye_quality_pairs/11_bad.JPG` | `F143.png` · `[1068, 834, 1869, 1635]` |
| B | Higher quality | `data/external_quality/hrf_same_eye_quality_pairs/11_good.JPG` | `F051.png` · `[1049, 836, 1858, 1645]` |

Project evidence includes the [coordinator key](../../runs/capture_disc_20261130/coordinator-key.csv), [frozen model outputs](../../runs/active_capture_20261201/website-data.json), [pair selection output](../../runs/capture_20261201/real-pair-selection.csv), [demo data builder](../../tools/build_active_website_20261201.py), and [clinical label scope](../progress/2026-11-29/capture-feasibility.en.md). The reviewed frames are in `data/review/capture-disc-20261130/images/`.
