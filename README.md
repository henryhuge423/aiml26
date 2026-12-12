# Eye Sentinel

[GlauCoDoc final report and submission checklist](docs/final-report/README.md)

English | [中文](README_ZH.md)

**Group 11:** Xinhao Jin · Zihan Fan · Jax Jian · Barzin Badiee

Eye Sentinel is a research prototype for glaucoma screening in resource-limited clinics and outreach programs. WHO estimates that glaucoma accounts for distance vision impairment or blindness in 7.7 million people. A study of the 2023 eye-care workforce estimated 34 ophthalmologists per million people worldwide. The project studies how to use limited retakes after blur, underexposure, or obstruction in the first retinal photograph. [WHO fact sheet](https://www.who.int/news-room/fact-sheets/detail/blindness-and-visual-impairment) · [2023 workforce estimates](https://doi.org/10.1016/j.ajoint.2026.100260)

The workflow addresses three decisions.

1. **At the camera** · Choose whether to stop or retake after adjusting focus, exposure, or framing. The research policy predicts screening benefit in replay. The workbench recommends actions based on expected image-detail gain.
2. **On the clinic computer** · Run the screening model offline at 320 px. Training with paired clean and degraded images improves robustness, and the second-stage model is selected according to the camera field of view. Full inference averaged about 0.10 s per image on the benchmark CPU.
3. **For specialist review** · Prioritize borderline results and route persistently ungradable images for further assessment. The study simulated a 10% review budget. The workbench exports a review packet locally, and remote image transfer is planned.

## System Workflow

![Eye Sentinel finalized three-stage workflow](docs/progress/2026-12-03/system-workflow-final.en.svg)

*Chinese vector figure: [system-workflow-final.zh.svg](docs/progress/2026-12-03/system-workflow-final.zh.svg) · High-resolution PNGs are archived in [2026-12-03](docs/progress/2026-12-03/README.en.md).*

**Architecture choices settled by experiments:**
- **Fixed three-stage sequence:** 16- and 35-state joint capture/readout planners did not consistently beat finishing capture first and then running full local inference.
- **Keep the best single photo:** Multi-view history fusion gave no stable gain over keeping the best same-eye photograph (real-pair ranking calibration achieved 60/60 on Real Fundus and 17/18 on HRF).
- **Local 320 px inference** · On 2,453 high-resolution full-field Disease Evaluation images, the matched 320 px full-image model and native optic-disc model each made 321 errors at threshold 0.5. The bounded-residual method also certifies when a second-stage update cannot change the model's binary decision.
- **Targeted specialist review** · A fixed quality cutoff calibrated on Real Fundus rejected all 18 reference-quality HRF photos. In the simulated review, prioritizing borderline negatives reduced missed cases and prioritizing uncertain scores balanced sensitivity and specificity.

## Key Experimental Evidence

| Component | Evaluation cohort & protocol | Main verified result | Report |
|---|---|---|---|
| **Task-directed active capture** | 770 held-out AIROGS test images, 462 matched simulated retakes per policy | Sequential task-value policy cuts total errors from **144 → 108** vs. detail-first policy (glaucoma misses **127 → 83**; single-action **152 → 136**). | [Task acquisition (EN)](docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.en.md) |
| **Cross-source partial retake** | 6,217 images across 18 sources, 3,735 matched simulated retakes per condition | Under CoFe optical degradation, two-step task value makes **51 fewer errors** than local detail (cost-weighted replay supports 1×–4× miss weights). With persistent ArcNet cataract haze added, the difference narrows to **1 error**. | [Partial acquisition (EN)](docs/progress/2026-12-02/partial-acquisition.en.md) |
| **Offline robust local screening** | 15,480 training images; 6,965 clean 17-source evaluation images; 6,217 CoFe & ArcNet degraded images | Clean 17-source: **AUROC 0.9614**, **81.0%** sensitivity at swept 95% specificity, **Brier 0.0786** (at frozen threshold $\tau_{95}=0.735$: observed **84.8%** sens / **93.3%** spec). Relative to the frozen B0 baseline at $\tau_{95}$, reduces errors by **152 / 214** and misses by **161 / 276** on the full 6,217-image CoFe / ArcNet cohorts (mirror-excluded 5,213: CoFe AUROC **0.9098**, ArcNet **0.8572**). | [Six-benchmark audit (EN)](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.en.md) |
| **10% specialist triage** | 6,965 clean (697 reviewed) & 5,213 mirror-excluded CoFe / ArcNet (522 reviewed), simulated realistic reader (85% sens / 95% spec) | **Borderline-negative priority** halves clean misses (combined sensitivity **84.8% → 92.5%**, spec 92.8%) and lifts CoFe / ArcNet sensitivity to **83.0% / 68.7%**. **Gray-zone uncertainty** reaches **88.0% sens / 95.8% spec** on clean images. | [Human-review triage (EN)](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.en.md) |

**Scope and boundaries:**
- The local workbench (`app/`) and packaged offline CPU demo integrate active capture guidance, the December 2 paired-degradation Robust Field-Adaptive Stage-2 classifier (`Robust-B0` + `Robust-ResGlobal-320` / `Robust-ResDisc-2.0x`, frozen $\tau_{95}=0.735$), 10% specialist triage (`borderline_negative` or `gray_zone_uncertainty`), and local JSON review-packet export. The separate 54-head screening-value action models were evaluated in standalone replay benchmarks; the live workbench uses the regional detail-gain heads for real-time capture guidance.
- Retake transitions were evaluated with controlled and optical-degradation replay. On real same-eye pairs at $\tau_{95}$, 18 HRF pairs had 6 classification flips before and after robust training (at threshold 0.5, flips dropped from 22.2% to 11.1%), while on 120 Real Fundus pairs the robust model had 6 flips versus 2 for B0.
- The remote specialist grading portal (network upload/return layer) and prospective multi-site clinical trial with consecutive enrollment are the next implementation and validation phases (see [December 3 review](docs/progress/2026-12-03/project-review.en.md) and [Next steps](docs/operations/next-steps.en.md)).

## Try the Prototype (Official Release)

Download the portable offline demo from the [**GitHub Release**](https://github.com/henryhuge423/aiml26/releases/tag/demo-2026-12-06). The launcher opens the four-step workbench, which fits common desktop browser windows. Choose one of ten real retinal cases, or open the full-size sample browser. Four cases include a second photo of the same eye for the retake comparison. The interface opens in English and can switch to Chinese. The release also includes the original-style presentation and the latest animation with a smooth cursor.

| Package | Size | How to start | Verification status |
|---|---:|---|---|
| `eye-sentinel-demo-windows-x64.zip` | ≈316 MB | Extract and double-click `Start Demo.cmd` | Ran on Windows x64 with local Stage-2 scoring and review-packet export |
| `eye-sentinel-demo-linux-x64.tar.gz` | ≈363 MB | Extract and run `./start-demo.sh` | Built from verified Linux x64 wheel cache & CPython runtime |
| `eye-sentinel-demo-macos-arm64.tar.gz` | ≈357 MB | Extract on Apple Silicon (macOS 14+) and open `Start Demo.command` | Architecture & packaging verified; native Mac run pending |
| `eye-sentinel-demo.zip` | ≈231 MB | Extract (Python 3.11 / 3.12); run `Start Demo.cmd` or `start_demo.py` | Standalone Python bundle with ONNX weights |

Verify downloads with `SHA256SUMS.txt` attached to the release.

- **No-install browser replay:** Open [site/index.html](site/index.html) from a local copy of the repository to replay three same-eye retinal photo pairs. The page opens in English and can switch to Chinese.
- **Run locally from source:** Execute `./tools/serve_capture_app.ps1` (homepage at `http://127.0.0.1:8000`, workbench at `http://127.0.0.1:8000/capture`), or see [tools/demo_bundle/README.md](tools/demo_bundle/README.md) and [tools/demo_bundle/PORTABLE.md](tools/demo_bundle/PORTABLE.md) to rebuild bundles.
- **Research weights & reproducibility:** See [models/README.en.md](models/README.en.md).

## Reports & Documentation

All main reports are provided in English and Chinese as Markdown, LaTeX source, and compiled PDF.

| Date | Milestone | Reports & Entry Points |
|---|---|---|
| **2026-12-03** | **Readiness review, final workflow & portable demo** | [Day index](docs/progress/2026-12-03/README.en.md) · [Review (EN)](docs/progress/2026-12-03/project-review.en.md) · [English PDF](docs/progress/2026-12-03/project-review.en.pdf) · [中文 PDF](docs/progress/2026-12-03/project-review.zh.pdf) |
| **2026-12-02** | **Paired-degradation robust Stage-2, 6-benchmark audit & 10% triage** | [Day index](docs/progress/2026-12-02/README.en.md) · [Audit report (EN)](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.en.md) · [English PDF](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.en.pdf) · [中文 PDF](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.zh.pdf) |
| **2026-12-02** | **Certifiable bounded residual & 320 px equivalence** | [Report (EN)](docs/progress/2026-12-02/certifiable-zero-upload/certifiable-zero-upload.en.md) · [English PDF](docs/progress/2026-12-02/certifiable-zero-upload/certifiable-zero-upload.en.pdf) · [Progress overview](docs/progress/2026-12-02/progress-overview/progress-overview.en.md) |
| **2026-12-01** | **Task-directed active capture & local workbench** | [Task acquisition (EN)](docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.en.md) · [Active capture (EN)](docs/progress/2026-12-01/active-capture.en.md) · [Day index](docs/progress/2026-12-01/README.en.md) |
| **2026-11-11 – 11-30** | **Earlier experiments (data expansion, 3-seed controls, disc-quality negative results)** | [Complete progress index by date](docs/progress/README.en.md) |

**Navigation:**
- [AI agent & reviewer handoff](HANDOFF.md) · [Python dependencies](requirements.txt) · [Robust Stage-2 runbook](docs/operations/robust-stage2-runbook.en.md)
- [Documentation hub](docs/README.en.md) · [Complete progress report index](docs/progress/README.en.md) · [Next steps & prospective validation](docs/operations/next-steps.en.md)
- [Directory guide](docs/DIRECTORY.en.md) · [Tool entry points](tools/README.en.md) · [Shared modules](training/README.en.md) · [Configurations](configs/README.en.md) · [Run records](runs/README.en.md)
- Group 11 final presentation: [PowerPoint with the latest animated demo](docs/presentation/Group11_eye_finalpresentation.pptx) · [PDF](docs/presentation/Group11_eye_finalpresentation.pdf) · [final submission and version guide](docs/presentation/README.en.md)
- Code submission: [Group11_eye_code.zip](Group11_eye_code.zip) · [SHA-256 checksum](Group11_eye_code.zip.sha256). Optional shell helpers are included as text sources; see `START_HERE.txt` inside the archive.
- [Original project proposal (Nov 6)](docs/historical/2026-11-06/proposal-1106.pdf)

## Data and Repository Scope

The Stage-2 protocol uses 15,480 training images and 2,046 validation images. Audit groups based on file and pixel matching are disjoint across training, validation, and evaluation. The 17-source Disease set (6,965 images) and 18-source Extended set (6,217 images) overlap and contain 8,454 unique originals together. The Extended set includes 1,004 images from a third-party G1020 mirror, which are also analyzed separately. See the [data preparation protocol](data/prepared/expanded_20261113/README.en.md) and [Stage-2 audit](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.en.md).

`app/` and `site/` contain the local capture workbench and browser replay; `configs/`, `training/`, `tools/`, and `tests/` contain reproducible protocols, implementations, packaging scripts, and automated tests; `docs/` holds bilingual reports, PDFs, LaTeX sources, and figures. Raw datasets, model weights, and full logs stay local; git tracks code, documentation, figures, and verified result summaries.

[Data workspace](data/README.en.md) · [Joint data release](data/prepared/expanded_20261113/README.en.md) · [Additive pool](data/prepared/expansion_20261113/README.en.md)
