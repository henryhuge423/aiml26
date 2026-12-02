# Thirty-percent local reading reproduces all-native glaucoma classifications

December 2, 2026 · Shared conditional updates with separate data and computation resources

This result is verified by actual execution. On **6,217 expansion-evaluation photographs** and **6,965 disease-evaluation photographs**, only **1,866 / 2,090 local-reader calls**, approximately 30% of cases, reproduce every binary classification from all-native local reading. Errors are **1,170 / 802**, respectively **64 / 52 fewer** than the same shared global baseline.

The system starts with a 320-pixel thumbnail and original dimensions, then learns what a local representation adds to the global judgment. Existing thumbnail pixels can be read again locally; original detail is acquired when needed. Both inputs share the local encoder and conditional update, while reader calls and native data have separate costs. This connects data acquisition and interpretation to one diagnostic objective.

The main operating point reads the 30% of cases whose shared global scores are closest to 0.5. Every photograph retains its global judgment.

![Form the shared global judgment, allocate local-read slots, then reuse received pixels or request a native packet before the same conditional update.](workflow.en.png){width=99%}

| Information processing | Expansion errors | Disease errors | Local calls | Native packets (two scopes) |
|---|---:|---:|---:|---:|
| Shared global judgment | 1,234 | 854 | 0 | 0 / 0 |
| Sparse thumbnail reading | 1,179 | 819 | 30% | 0 / 0 |
| Sparse native supplementation | 1,170 | 802 | 30% | 1,396 / 1,707 |
| All-native reading | 1,170 | 802 | 100% | 5,246 / 6,202 |

Packet counts in the final column follow the two evaluation scopes. The same full-field input reuse rule applies to sparse and all-native processing. Additional native packets decrease by **73.39% / 72.48%** and additional local calls by approximately **70%**. These are additional resources; common whole-image processing is counted separately.

\newpage

**Local evidence is learned as an update to an available judgment.** The global model supplies a base score and available descriptors; ResNet-50 supplies the local representation after a paid call. The conditional head learns their relationship. Without a local call, the local term is zero and the same shared global baseline is used.

$$z_0=\operatorname{logit}(p_{B0})+g_\theta(x_0),\qquad z_v=z_0+a_v\Delta_\theta(x_0,e_v).$$

Here $x_0$ contains thumbnail statistics, global features, predicted geometry, original dimensions and distilled quality; $e_v$ is the representation obtained by a local call; $a_v$ marks its availability. Native and low-resolution inputs use the same $\Delta_\theta$, with no separate resolution identity label.

The crop spans 1.25 predicted disc diameters and is displayed at 320×320, with a disc roughly 256 pixels across. The native crop uses original detail and the low-resolution crop uses the received thumbnail; both cover the same physical extent. Localization fallbacks retain the whole field and all sources remain in the workflow.

![A positive PAPILA example: source 2576×1934; predicted disc scales in original and thumbnail approximately 462 / 57 pixels. Low-resolution prediction 0.495, native prediction 0.532; native pixels retain finer vessel and tissue boundaries.](pixel-example.en.png){width=99%}

A full-field request produces exactly the same 320-pixel image as the received thumbnail. Its existing pixels can be read directly, at zero native-packet cost and the same local-call cost. This follows from the known processing operation and retains these cases. Final inputs, caches and actual inference share Pillow 13.0 / JPEG 8.0 decoding and resampling.

\newpage

**Computing existing pixels and acquiring native detail provide two effective operating points.** Thirty-percent thumbnail reading with no native transmission also reproduces every all-thumbnail classification, at **1,179 / 819 errors**. Native detail then reduces errors by a further **9 / 17**.

![Budget curves use uncertainty of the shared global score; dashed lines mark 30% calls. Both input types share the diagnostic update, and each 30% point preserves its corresponding all-read classifications.](pixel-budget.en.png){width=99%}

| Scope / processing | Errors | Misses | False positives |
|---|---:|---:|---:|
| Expansion / Global | 1,234 | 567 | 667 |
| Expansion / Thumbnail | 1,179 | 597 | 582 |
| Expansion / Native | 1,170 | 581 | 589 |
| Disease / Global | 854 | 354 | 500 |
| Disease / Thumbnail | 819 | 384 | 435 |
| Disease / Native | 802 | 358 | 444 |

Positive labels follow each source's published glaucoma or referable-glaucoma labels; negatives use the corresponding controls. A miss is a positive classified negative; a false positive is the reverse. The reported error count weights misses and false positives equally. Relative to thumbnail reading, native detail yields 16 / 26 fewer misses and +7 / +9 false-positive changes.

Each native packet has 320×320×3 eight-bit values, or 307,200 raw RGB bytes. Actual additional native payloads are **409.0 / 500.1 MiB**; common thumbnails are counted separately. Equivalence means per-photo binary classification at the fixed 0.5 threshold. Unread cases retain global probabilities, so probability metrics need not match all-read processing.

\newpage

**Every disease-training source supports the shared update.** The pool contains 15,480 actual source photographs from 15 sources, with 2,046 validation photographs. KEH and its identical GFID/Harvard copy are counted once.

| Training source | Photographs |
|---|---:|
| AIROGS light-v2 | 7,198 |
| LAG | 2,887 |
| ODIR-5K | 2,185 |
| Kaggle Eye Diseases | 955 |
| KEH | 918 |
| CHAKSU | 517 |
| GRAPE | 317 |
| BEH | 200 |
| FIVES | 176 |
| CRFO | 43 |
| MSHF | 30 |
| Fundus-AVSeg | 21 |
| HRF | 16 |
| LES-AV | 14 |
| AIROGS original RG | 3 |

The global EfficientNet-B0 uses the previously selected robust representation. The local ResNet-50 receives 4,000 updates with update 2,500 selected, then 2,000 updates at the finer crop extent with update 2,000 selected. Both encoders are frozen for the canonical conditional-head training. Sampling uses 50% global-only, 25% native-local and 25% thumbnail-local states. The head's final update is **1,600**; mean validation Brier over the three states selects **update 600**.

![Complete conditional-head validation curve; the dashed line marks the selected update and the final update is retained separately. Brier is the mean squared probability error against binary labels; lower is better.](training.en.png){width=99%}

FIQS continuous-quality, EyeQ ordered grades and FunPiQ pixel annotations on 100 EyeQ images provide supervision distilled into available global descriptors and thumbnail statistics. Online selection uses lightweight quality predictions. Chákṣu contours from 414 training and 103 validation photographs support disc localization. The existing 78 Real Fundus and HRF capture pairs provide quality and image-selection context.

\newpage

**Source results show how native information depends on image supply.** The table gives errors when every case receives a local read. Native and thumbnail conditions share the physical extent, local encoder and conditional update.

| Source | Images | Thumbnail errors | Native errors |
|---|---:|---:|---:|
| Third-party mirror | 1,004 | 361 | 361 |
| LAG | 963 | 55 | 54 |
| AIROGS light-v2 | 768 | 68 | 71 |
| HYGD | 737 | 159 | 151 |
| ACRIMA | 705 | 178 | 178 |
| RIM-ONE DL | 485 | 151 | 154 |
| PAPILA | 420 | 62 | 61 |
| ODIR-5K | 330 | 28 | 26 |
| KEH | 305 | 37 | 35 |
| FIVES | 145 | 38 | 38 |
| Kaggle Eye Diseases | 133 | 4 | 5 |
| GRAPE | 108 | 8 | 7 |
| BEH | 67 | 15 | 15 |
| Fundus-AVSeg | 15 | 3 | 3 |
| CRFO | 13 | 9 | 8 |
| MSHF | 9 | 1 | 1 |
| HRF | 6 | 1 | 1 |
| LES-AV | 4 | 1 | 1 |

Expansion evaluation includes RIM-ONE DL and an explicitly identified third-party mirror. Disease evaluation also covers development and original reserved images; the scopes share 4,728 original photographs and describe different coverage. Actual reader-training and validation photos have no overlap with evaluation. These datasets have been explored previously; this is a retrospective multi-source computational experiment.

Actual sparse execution calls R50 only for selected cases and opens original files only for non-equivalent native requests. Per-photo checks confirm zero classification differences from the corresponding all-read modes. Pixel checks cover 1,848 photographs, including all 1,813 source images eligible for full-field reuse. All selection inputs are available from thumbnails and known dimensions.

Foundations for multi-scale fundus interpretation and task-driven zooming include [Fu et al., DE-Net, 2018](https://doi.org/10.1109/TMI.2018.2837012), [Recasens et al., Learning to Zoom, 2018](https://doi.org/10.1007/978-3-030-01240-3_4) and [Wang et al., Glance and Focus, 2020](https://arxiv.org/abs/2010.05300). This contribution prices computation on existing pixels separately from original-detail acquisition, trains their shared global-context update, and demonstrates resource efficiency through actual per-photo execution.

See the [runbook](../../../operations/native-roi-runbook.en.md) and [run records](../../../../runs/native_roi_20261202/canonical_conditioned/) for training, budgets, per-photo decisions and numerical checks.
