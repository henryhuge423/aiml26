# Eye Sentinel

English | [中文](README.md)

Eye Sentinel combines local optic-disc quality, predicted capture-action value and glaucoma classification in an active acquisition and screening workflow. The system recommends adjustments for the next photograph, compares information before and after another capture, and evaluates quality, classification errors and misses at equal acquisition or review capacity.

## Current progress · December 2, 2026

**Latest breakthrough (certifiable bounded-residual screening & zero-upload equivalence):** Addressing the three computational gaps surfaced in the mechanistic audit, end-to-end bounded-residual models `ResDisc-2.0x` (selected update 900) and matched zero-upload full-field control `ResGlobal-320` (selected update 1,200; strict $\alpha_{\max}=2.5$) achieve **0 binary classification differences** across all 8,454 unique evaluation images and five validation-calibrated clinical thresholds while saving **64.9%–72.4%** of second-stage compute. Matched controls establish zero-upload equivalence on high-resolution clinical cameras (a single **9.8 KiB JPEG-85 thumbnail**, −98.8% upload, matches native optic-disc packets at `321 vs. 321` errors, `+0.00 pp`), while Field-Adaptive Zero-Upload routing (0 extra bytes) pushes Disease Evaluation (6,965) AUROC to **0.9585**, Sensitivity@95%Spec from 72.6% to **80.2%** (errors `894 → 751`; simultaneously **−108 misses and −26 FP** at clinical $\tau_{95}$), alongside a unified Stage 1 + Stage 2 degraded high-res benchmark (1,794 photos). See the [certifiable zero-upload report](docs/progress/2026-12-02/certifiable-zero-upload/certifiable-zero-upload.en.md) ([English PDF](docs/progress/2026-12-02/certifiable-zero-upload/certifiable-zero-upload.en.pdf) · [中文 PDF](docs/progress/2026-12-02/certifiable-zero-upload/certifiable-zero-upload.zh.pdf)) and [runbook](docs/operations/certifiable-resdisc-runbook.en.md).

For the broader two-stage synthesis and mechanistic audit, see the [comprehensive progress overview](docs/progress/2026-12-02/progress-overview/progress-overview.en.md) ([English PDF](docs/progress/2026-12-02/progress-overview/progress-overview.en.pdf) · [中文 PDF](docs/progress/2026-12-02/progress-overview/progress-overview.zh.pdf)) and [all December 2 reports](docs/progress/2026-12-02/README.en.md).

## Current progress · December 1, 2026

Screening-value acquisition training is complete: six combinations, three seeds, 54 regression heads. At 464 matched additional captures on 773 AIROGS development images, errors decrease from detail value's 164 to 127. At 462 captures on 770 previously reserved AIROGS test images, single-action task value makes 136 errors (detail value: 152); sequential task value makes 108 (detail value: 144). The research learns how the next capture improves screening and directs limited capture capacity toward useful information. See the [new bilingual report](docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.en.md) ([English PDF](docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.en.pdf) · [中文 PDF](docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.zh.pdf)) and [runbook](docs/operations/task-capture-runbook.en.md).

Local-detail and three-action gain models are trained, with a portable website and automatic capture workbench. At 742 adjustments on 1,236 held-out synthetic scenarios, gain selection recovered 5.82 more detail points than defect-type selection. Local-degradation replay on 773 AIROGS images reduced errors from 222 to 164 using 464 adjustments. Real-pair preference calibration selected the better reference image in 60/60 Real Fundus and 17/18 HRF pairs. Thirty-five relevant tests and web workflows passed. See the [active-acquisition report](docs/progress/2026-12-01/active-capture.en.md) ([English PDF](docs/progress/2026-12-01/active-capture.en.pdf) · [中文 PDF](docs/progress/2026-12-01/active-capture.zh.pdf)) and [runbook](docs/operations/active-capture-runbook.en.md). The [initial workflow and localization report](docs/progress/2026-12-01/capture-workflow.en.md) is retained.

Open [site/index.html](site/index.html) directly for the interactive demonstration. Start `./tools/serve_capture_app.ps1` for the homepage at <http://127.0.0.1:8000> and uploads at <http://127.0.0.1:8000/capture>. The workflow runs automatically; observations are optional and the additional-capture budget is selectable from zero to three.

## Current progress · November 22, 2026

The disc-quality and JustRAIGS experiments are complete: locator training on 517 images, failed independent geometry acceptance on 229 images, 1,540 regional measurements, 17,496 defocus variant inferences, 26 matched pairs, and 78-slot ranking. Disc metrics captured one fewer historical miss on average (95% interval −3 to +1.67). Eight JustRAIGS matches were verified, without an explicitly absent primary-feature control stratum. This approach does not advance to disease retraining or independent disease testing. Twenty-five tests and numerical checks passed. [Completed results](docs/progress/2026-11-22/disc-experiment-results.en.md) · [English PDF](docs/progress/2026-11-22/disc-experiment-results.en.pdf) · [中文 PDF](docs/progress/2026-11-22/disc-experiment-results.zh.pdf) · [Initial training record](docs/progress/2026-11-22/disc-experiment-startup.en.md).

## Current progress · November 21, 2026

The two missing ResNet-50 seeds are complete, giving three matched seeds per architecture. With 78 reviews on 773 AIROGS development photos, mean remaining misses are 27.3 for E uncertainty, 12.7 for E negative-call priority, and 7.3 for two-model negative-call priority. The report separates allocation from model increments and includes false positives and reader replacement. [Research synthesis](docs/progress/2026-11-21/research-synthesis.en.md) · [English PDF](docs/progress/2026-11-21/research-synthesis.en.pdf) · [中文 PDF](docs/progress/2026-11-21/research-synthesis.zh.pdf). A blinded disc packet contains 78 development photos; reserved tests remain unscored.

Stacked classification plus uncertainty reduces mean misses from 27.3 to 15.7 and false positives from 12.3 to 7.7, making it the priority for independent evaluation.

## Current progress · November 18, 2026

The matched ResNet-50 completed 2,400 updates. The [matched backbone comparison](docs/progress/2026-11-18/backbone-comparison.en.md) reports misses, false positives, and paired intervals for the two architectures using the same development photographs, validation calibration cohorts, and review workload. [English PDF](docs/progress/2026-11-18/backbone-comparison.en.pdf) · [中文 PDF](docs/progress/2026-11-18/backbone-comparison.zh.pdf)

At about 10% matched review, adding whole-image quality to the same disease classifier left three fewer misses on pooled development data and three more with AIROGS-only calibration. The gray-zone figures, workload comparison, and reserved-cohort inventory are complete. Two candidate cutoffs are fitted, and independent testing awaits the primary cohort definition. See the [gray-zone evaluation and proposal review](docs/progress/2026-11-18/gray-zone.en.md) ([English PDF](docs/progress/2026-11-18/gray-zone.en.pdf) · [中文 PDF](docs/progress/2026-11-18/gray-zone.zh.pdf)).

## Three-seed training · November 15, 2026

All 18 runs are complete: six conditions with three common seeds, each trained for 2,400 parameter updates, followed by development evaluation. Expansion improves LAG and KEH in all seeds. Restoring original-source sampling provides small AIROGS gains, while ODIR changes with training stage. Degradation mainly improves synthetic defocus. Across the 18 selected models, adding quality scores selects between four fewer and four more errors at the same 411-image review workload. Real poor-quality training photographs comprise 72 positives and three negatives.

See the [completed three-seed analysis](docs/progress/2026-11-15/completed-experiments/README.en.md) ([English PDF](docs/progress/2026-11-15/completed-experiments/completed-results.en.pdf) · [中文 PDF](docs/progress/2026-11-15/completed-experiments/completed-results.zh.pdf)), with ten bilingual figures and separate selected-checkpoint and update-2,400 results. [pipeline/status.json](runs/followup_20261115/pipeline/status.json) records completion; the [dated index](docs/progress/2026-11-15/README.en.md) groups the day's materials.

## Previous experiments: November 13, 2026

This round completed public-data review, identity grouping, dataset allocation, and four EfficientNet-B0 experiments. The additive pool contains 9,070 images. The joint release includes 15,480 training images, 2,046 model-validation images, and 2,053 rule-development images. Each arm completed 1,200 optimizer updates, comparing original data, expanded data, and 30%/50% mixed degradation.

On the same rule-development originals at update 1,200, expansion raises KEH [AUROC](docs/progress/2026-11-13/progress-overview.en.md#observed-results) from 0.6627 to 0.9333 and LAG from 0.9465 to 0.9890, while AIROGS and ODIR decline. Under synthetic defocus, 50% degradation improves ranking and reduces false positives while increasing misses at threshold 0.5. Detection among 12 real poor-quality development positives improves from 7/12 to 12/12, with identical counts across the three expanded arms.

The next round addresses original-source sampling, checkpoint selection, and real poor-quality negatives. Classification thresholds, manual-review rules, and final testing remain to be completed. Both earlier disease models, the original quality model, and the EyeQ quality model completed 20 epochs, documented in the November 12 report.

See the [bilingual progress overview](docs/progress/2026-11-13/README.en.md) ([English PDF](docs/progress/2026-11-13/progress-overview.en.pdf) · [中文 PDF](docs/progress/2026-11-13/progress-overview.zh.pdf)) for results, sample context, and next steps. The day's data review, training report, and statistical analysis are now grouped under one date.

## Documentation and operations

- [Documentation guide](docs/README.en.md): current operations, research materials, and historical records.
- [Progress report index](docs/progress/README.en.md): bilingual reports, PDFs, and figures by date.
- [Current runbook](docs/operations/training-runbook.en.md) and [next steps](docs/operations/next-steps.en.md).
- [Tool entry points](tools/README.en.md), [shared modules](training/README.en.md), and [configuration index](configs/README.en.md).
- [Run records](runs/README.en.md) and [read-only disc experiment verification](docs/operations/disc-experiment-runbook.en.md).
- [Project proposal](proposal-1106.pdf) and [full directory guide](docs/DIRECTORY.en.md).

## Data and implementation

Original disease data come from AIROGS-Light, ODIR-5K, and Kaggle Eye Diseases. The additive pool retains labels and groups from LAG, GRAPE, KEH, BEH, PAPILA, FIVES, MSHF, Fundus-AVSeg, LES-AV, HRF, CRFO, Chákṣu, and three original AIROGS referral-positive images. Quality models use FIQS and EyeQ. Manifests separately record source label definitions, imaging domains, and confirmed image links.

`configs/` and `training/` contain configurations and training code; `tools/` and `tests/` contain processing tools and automated checks. `data/` stores manifests and audits, while `models/` and `runs/` hold local weights and run artifacts. The repository shares code, documents, figures, and selected result summaries; raw datasets, weights, and full logs stay local.

[Data workspace](data/README.md) · [Joint data release](data/prepared/expanded_20261113/README.en.md) · [Additive pool](data/prepared/expansion_20261113/README.en.md)
