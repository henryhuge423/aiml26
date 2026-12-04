# Eye Sentinel

English | [中文](README_ZH.md)

Eye Sentinel is a community glaucoma screening workflow built for low-resource clinics and outreach sites. Globally, an estimated 7.7 million people have distance vision impairment or blindness linked to glaucoma, while the global eye-care workforce averages about 34 ophthalmologists per million people. In primary-care outreach with portable cameras, the first retinal photograph is often blurred, underexposed, or obstructed, yet the operator only has time for one or two retakes before the next participant arrives.

Eye Sentinel focuses on three practical decisions in that setting:
1. **At the camera (offline):** Predict which retake action (*refocus*, *adjust exposure*, or *adjust framing*) will best improve screening accuracy under a fixed retake budget (0–3 retakes), and know when to stop.
2. **On the local clinic PC (100% offline):** Run a paired-degradation robust, field-adaptive classifier on standard 320 px input (0.10 s/eye on a standard CPU, with no cloud AI dependency and no brittle high-resolution optic-disc cropping pipeline).
3. **For scarce specialist capacity:** Reserve roughly 10% human ophthalmologist review—and full-resolution image sync—for the highest-risk borderline cases and persistently ungradable eyes, cutting raw-image uploads and specialist grading volume by 90% relative to reviewing every eye.

## System Workflow

![Eye Sentinel finalized three-stage workflow](docs/progress/2026-12-03/system-workflow-final.en.png)

*Vector source: [system-workflow-final.en.svg](docs/progress/2026-12-03/system-workflow-final.en.svg) · Chinese figure: [system-workflow-final.zh.png](docs/progress/2026-12-03/system-workflow-final.zh.png).*

**Architecture choices settled by experiments:**
- **Fixed three-stage sequence:** 16- and 35-state joint capture/readout planners did not consistently beat finishing capture first and then running full local inference.
- **Keep the best single photo:** Multi-view history fusion gave no stable gain over keeping the best same-eye photograph (real-pair ranking calibration achieved 60/60 on Real Fundus and 17/18 on HRF).
- **Full local 320 px inference:** Controlled comparisons showed standard 320 px input matches native high-resolution optic-disc crops for AI screening, while full `EfficientNet-B0 + ResNet-50` inference runs in 0.10 s/eye on CPU. The bounded-residual 0-flip certificate ($\alpha_{\max}=2.5$) is retained for future heavier second-stage models and safety audits.
- **Targeted 10% specialist review:** Fixed whole-image quality cutoffs failed across cameras (rejecting 18/18 clear HRF reference photos), and random 10% review gave minimal gain. Ranking by calibrated risk score—either *borderline-negative priority* (to cut misses) or *gray-zone uncertainty* (to balance referrals)—drove the improvement; persistently ungradable eyes are never cleared as negative.

## Key Experimental Evidence

| Component | Evaluation cohort & protocol | Main verified result | Report |
|---|---|---|---|
| **Task-directed active capture** | 770 held-out AIROGS test images, 462 matched simulated retakes per policy | Sequential task-value policy cuts total errors from **144 → 108** vs. detail-first policy (glaucoma misses **127 → 83**; single-action **152 → 136**). | [Task acquisition (EN)](docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.en.md) |
| **Cross-source partial retake** | 6,217 images across 18 sources, 3,735 matched simulated retakes per condition | Under CoFe optical degradation, two-step task value makes **51 fewer errors** than local detail (cost-weighted replay supports 1×–4× miss weights). With persistent ArcNet cataract haze added, the difference narrows to **1 error**. | [Partial acquisition (EN)](docs/progress/2026-12-02/partial-acquisition.en.md) |
| **Offline robust local screening** | 15,480 training images; 6,965 clean 17-source evaluation images; 6,217 CoFe & ArcNet degraded images | Clean 17-source: **AUROC 0.9614**, **81.0%** sensitivity at swept 95% specificity, **Brier 0.0786** (at frozen threshold $\tau_{95}=0.735$: observed **84.8%** sens / **93.3%** spec). At $\tau_{95}$, cuts **152 / 214 errors** (**161 / 276 misses**) on full 6,217 CoFe / ArcNet (mirror-excluded 5,213: CoFe AUROC **0.9098**, ArcNet **0.8572**). | [Six-benchmark audit (EN)](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.en.md) |
| **10% specialist triage** | 6,965 clean (697 reviewed) & 5,213 mirror-excluded CoFe / ArcNet (522 reviewed), simulated realistic reader (85% sens / 95% spec) | **Borderline-negative priority** halves clean misses (combined sensitivity **84.8% → 92.5%**, spec 92.8%) and lifts CoFe / ArcNet sensitivity to **83.0% / 68.7%**. **Gray-zone uncertainty** reaches **88.0% sens / 95.8% spec** on clean eyes. Syncs full-res originals for only 10% of eyes (**−90%** upload volume vs. syncing all originals). | [Human-review triage (EN)](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.en.md) |

**Scope and boundaries:**
- The local workbench (`app/`) and packaged offline CPU demo integrate active capture guidance, the December 2 paired-degradation Robust Field-Adaptive Stage-2 classifier (`Robust-B0` + `Robust-ResGlobal-320` / `Robust-ResDisc-2.0x`, frozen $\tau_{95}=0.735$), 10% specialist triage (`borderline_negative` or `gray_zone_uncertainty`), and local JSON review-packet export. The separate 54-head screening-value action models were evaluated in standalone replay benchmarks; the live workbench uses the regional detail-gain heads for real-time capture guidance.
- Retake transitions were evaluated with controlled and optical-degradation replay. On real same-eye pairs at $\tau_{95}$, 18 HRF pairs had 6 classification flips before and after robust training (at threshold 0.5, flips dropped from 22.2% to 11.1%), while on 120 Real Fundus pairs the robust model had 6 flips versus 2 for B0.
- The remote specialist grading portal (network upload/return layer) and prospective multi-site clinical trial with consecutive enrollment are the next implementation and validation phases (see [December 3 review](docs/progress/2026-12-03/project-review.en.md) and [Next steps](docs/operations/next-steps.en.md)).

## Try the Prototype (Official Release)

Download the portable offline demo from the [**`demo-2026-12-03` GitHub Release**](https://github.com/henryhuge423/aiml26/releases/tag/demo-2026-12-03). The interface opens in English, switches to Chinese with one click, runs the integrated active-capture + Robust Stage-2 + 10% specialist triage workflow locally on CPU with no internet required after extraction, and includes four synthetic same-eye cases (blur, low exposure, obstruction, and persistent blur).

| Package | Size | How to start | Verification status |
|---|---:|---|---|
| `eye-sentinel-demo-windows-x64.zip` | 299.5 MB | Extract and double-click `Start Demo.cmd` | Verified on Windows x64 (all 4 cases + Stage-2 triage + UI audit) |
| `eye-sentinel-demo-linux-x64.tar.gz` | 344.5 MB | Extract and run `./start-demo.sh` | Built from verified Linux x64 wheel cache & CPython runtime |
| `eye-sentinel-demo-macos-arm64.tar.gz` | 338.5 MB | Extract on Apple Silicon (macOS 14+) and open `Start Demo.command` | Architecture & packaging verified; native Mac run pending |
| `eye-sentinel-demo.zip` | 218.1 MB | Extract (Python 3.11 / 3.12); run `Start Demo.cmd` or `start_demo.py` | Standalone Python bundle with ONNX weights |

Verify downloads with `SHA256SUMS.txt` attached to the release.

- **No-install browser replay:** Open [site/index.html](site/index.html) directly to inspect real same-eye retinal photo pairs (English default, Chinese toggle).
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
- [Documentation hub](docs/README.en.md) · [Complete progress report index](docs/progress/README.en.md) · [Next steps & prospective validation](docs/operations/next-steps.en.md)
- [Directory guide](docs/DIRECTORY.en.md) · [Tool entry points](tools/README.en.md) · [Shared modules](training/README.en.md) · [Configurations](configs/README.en.md) · [Run records](runs/README.en.md)
- [Original project proposal (Nov 6)](proposal-1106.pdf)

## Data and Repository Scope

Training and evaluation span 18 public retinal sources with strict identity-group deduplication between training (15,480 images), validation (2,046 images), and held-out/external evaluation cohorts (8,454 unique originals across the 6,965-image 17-source Disease set and 6,217-image 18-source Extended set). Core sources include AIROGS-Light, ODIR-5K, Kaggle Eye Diseases, LAG, GRAPE, KEH, BEH, PAPILA, FIVES, MSHF, Fundus-AVSeg, LES-AV, HRF, CRFO, Chákṣu, ACRIMA, HYGD, RIM-ONE DL, and G1020 (tracked separately as an out-of-domain mirror sensitivity test), with FIQS, EyeQ, and FunPiQ supporting quality supervision and Real Fundus / HRF providing real same-eye pairs.

`app/` and `site/` contain the local capture workbench and browser replay; `configs/`, `training/`, `tools/`, and `tests/` contain reproducible protocols, implementations, packaging scripts, and automated tests; `docs/` holds bilingual reports, PDFs, LaTeX sources, and figures. Raw datasets, model weights, and full logs stay local; git tracks code, documentation, figures, and verified result summaries.

[Data workspace](data/README.en.md) · [Joint data release](data/prepared/expanded_20261113/README.en.md) · [Additive pool](data/prepared/expansion_20261113/README.en.md)
