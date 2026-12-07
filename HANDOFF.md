# Eye Sentinel — AI Agent & Reviewer Handoff

**Project:** Eye Sentinel — Resource-Aware Glaucoma Screening Workflow (Active Capture, Offline Robust Screening, and 10% Specialist Triage)  
**Group 11 (JHU 580.449 / 580.649):** Xinhao Jin · Zihan Fan · Jax Jian · Barzin Badiee  
**Repository:** `https://github.com/henryhuge423/aiml26` · **Portable Demo Release:** `demo-2026-12-06`

This handoff gives an AI agent or technical reviewer everything needed to navigate, verify, run, and extend the wrapped-up Eye Sentinel codebase without hunting through historical directories.

---

## 1. System Architecture (Finalized Three-Stage Workflow)

Eye Sentinel separates community glaucoma screening into three sequential decisions settled by retrospective ablation experiments:

1. **Stage 1 — Active Capture at the Camera (`training/active_capture.py`, `training/task_capture.py`, `training/capture_quality.py`, `training/disc_segmenter.py`)**
   - Locates the optic disc, detects visible capture defects, and recommends whether to stop or retake after refocusing, exposure adjustment, or framing/obstruction correction.
   - Multi-view history fusion did not beat keeping the best single same-eye photograph (`training/multiview_acquisition.py`); real-pair selection calibration achieved 60/60 on Real Fundus and 17/18 on HRF (`runs/active_capture_20261201/`).
   - Standalone replay benchmarks evaluate 54 task-directed screening-value action heads (`training/task_capture.py`, `tools/run_task_capture_20261201.py`, 770 held-out AIROGS test images: sequential errors 144 → 108 at 462 matched retakes) and cross-source partial-retake replay (`training/fundus_acquisition.py`, `training/acquisition_value.py`, 6,217 images across 18 sources). The live local workbench uses regional detail-gain heads (`action-gain.joblib`) for real-time retake prompts.

2. **Stage 2 — 100% Offline Robust 320 px Local Screening (`training/certifiable_resdisc.py`, `app/inference.py`, `app/compact_inference.py`)**
   - Uses a paired-degradation robust EfficientNet-B0 backbone (`Robust-B0`, initialized from update 2,400, trained 1,200 additional updates, **validation-selected at +600 updates**) producing initial logit $z_0$ and a 1,280-dim global embedding.
   - Applies a field-adaptive bounded residual updater (`BoundedResidualDiscNet`, $\alpha_{\max}=2.5$, $z_v = z_0 + a_v\,\alpha_{\max}\tanh(\Delta_\theta/\alpha_{\max})$):
     - **`Robust-ResGlobal-320`** (selected at update 1,000 / 1,000) when optic-disc localization succeeds on full-field photographs.
     - **`Robust-ResDisc-2.0x`** (selected at update 1,000 / 1,000) on localization fallbacks.
   - **Zero-flip certificate:** For any decision threshold $\tau$, any case with $|z_0 - \operatorname{logit}(\tau)| \ge \alpha_{\max}$ is mathematically guaranteed to retain its initial binary classification.
   - Runs locally on CPU (~0.10 s/image average on benchmark CPU) with frozen validation-calibrated operating threshold $\tau_{95}=0.735071$ (95% specificity on the 2,046-image multi-source validation set).
   - Clean 17-source evaluation (6,965 images): AUROC 0.9614, swept 81.0% sensitivity at 95% specificity, Brier 0.0786 (observed 84.8% sensitivity / 93.3% specificity at frozen $\tau_{95}$). Mirror-excluded CoFe / ArcNet degraded AUROC (5,213 images): 0.9098 / 0.8572.

3. **Stage 3 — 10% Specialist Review Triage (`training/triage.py`, `tools/evaluate_human_review_triage_20261202.py`)**
   - Routes persistently ungradable images to `further_imaging_or_exam` and allocates a 10% specialist review budget using validation-calibrated logit cutoffs in `configs/robust_workbench_20261203/app-models.json`:
     - **`borderline_negative`** (default): prioritizes near-threshold negatives ($\operatorname{logit} \in [-2.308594, 1.020507]$), lifting clean combined sensitivity from 84.8% → 92.5% (92.8% specificity) under a simulated realistic grader (85% sens / 95% spec).
     - **`gray_zone_uncertainty`**: prioritizes both sides of $\tau_{95}$ ($|z_v - \operatorname{logit}(\tau_{95})| \le 1.600586$), reaching 88.0% sensitivity / 95.8% specificity on clean images.
   - Exports a structured local JSON review packet (`schema: "eye-sentinel-review-packet-v1"`) via `GET /api/sessions/{id}/review-packet`.

---

## 2. Directory Map

| Path | Contents | Role |
|---|---|---|
| `app/` | FastAPI server (`server.py`), PyTorch (`inference.py`) & ONNX (`compact_inference.py`) backends, bilingual 4-step workbench frontend (`static/`), 10 real sample cases (`static/workbench-samples/`) | Live local screening workbench |
| `training/` | 33 shared Python modules (`training/README.en.md`) | Core models, datasets, degradations, capture policies, bounded residual, triage |
| `tools/` | Training, caching, data-audit, evaluation, verification, report plotting, and demo packaging (`tools/demo_bundle/`) scripts (`tools/README.en.md`) | CLI entry points |
| `configs/` | Frozen JSON experiment protocols and SHA-256 model manifests (`configs/README.en.md`) | Reproducible hyperparameter & artifact bindings |
| `tests/` | 43 `pytest` modules covering data guards, bounded-residual theorems, capture policies, triage, and FastAPI endpoints | Automated verification suite |
| `site/` | Standalone static HTML/CSS/JS replay with 3 real same-eye pairs (`site/index.html`) | Zero-install browser demo |
| `docs/operations/` | Bilingual execution & verification runbooks (including `robust-stage2-runbook.en.md` and `next-steps.en.md`) | Reproducibility guides |
| `runs/` | Compact verified JSON/CSV numerical summaries & run READMEs (no weights, images, or logs) | Read-only result verification |
| `models/` & `data/` | Provenance guides, cohort split verification (`release.json`, `cohort_verification.json`), SHA-256 specs | Data & weight governance |

### Intentionally Excluded from Code Archives
- **Raw retinal datasets** (`data/external*`, `data/sources/`, image manifests): multi-GB and governed by third-party dataset agreements (e.g., AIROGS).
- **Trained model weights** (`*.pt`, `*.onnx`, `*.joblib`): ~299 MB for the 8 workbench PyTorch checkpoints alone and subject to training-source redistribution review. Pre-packaged offline CPU demos with ONNX weights are published on the GitHub Release [`demo-2026-12-06`](https://github.com/henryhuge423/aiml26/releases/tag/demo-2026-12-06) with `SHA256SUMS.txt`.
- **Secrets, local environments, and build outputs** (`.secrets/`, `.envs/`, `.build/`, `.cache/`, `.git/`).

---

## 3. Environment Setup & Quick Verification

Use **Python 3.11 or 3.12** from the repository root:

```bash
# Install CPU PyTorch (or install a CUDA wheel matching your GPU for training)
python -m pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cpu

# Install project, workbench, and test dependencies
python -m pip install -r requirements.txt
```

### A. Zero-Install Browser Replay (No Python Required)
Open `site/index.html` directly in any modern desktop browser to inspect three real same-eye retinal photo pairs with frozen model outputs (English default, Chinese toggle in header).

### B. Run Automated Test Suite (Works Without Datasets or Weights)
```bash
pytest tests/ -q
```
- **Expected in a clean code-only checkout (no local datasets, checkpoints, or third-party simulator repos):** 171 passed, 4 skipped (tests that require local `data/prepared/formal_v3/manifest.csv`, frozen PyTorch checkpoints, ONNX export, or third-party CoFe/ArcNet source repos under `models/degradation_sources_20261113/` skip cleanly with explanatory messages).
- **Expected in the full local research workspace:** 175 passed, 1 skipped (or 176 passed when `onnx` and `onnxruntime` are also installed).

### C. Run the Local Workbench Server
1. Place the 8 checkpoints matching the exact paths and SHA-256 hashes in `configs/robust_workbench_20261203/app-models.json` (or use the ONNX demo bundle built via `tools/package_demo.py` / downloaded from Release `demo-2026-12-06`).
2. Start the server:
   ```bash
   python -m uvicorn app.server:app --host 127.0.0.1 --port 8000
   ```
3. Open `http://127.0.0.1:8000/capture` (workbench) or `http://127.0.0.1:8000` (landing page). Sessions and uploaded photos are stored locally under `runs/capture_app_local/`.

### D. Inspect Verified Numerical Results (Read-Only)
Primary evaluation numbers cited in the manuscript and reports can be inspected directly in:
- `runs/robust_certifiable_20261202/five-benchmark-audit.json` — Clean (8,454 unique / 6,965 17-source), CoFe (6,217), ArcNet (6,217), real clinical pairs (138), CPU/GPU latency, and zero-flip certificate checks.
- `runs/robust_certifiable_20261202/human-review-triage-summary.json` — 5% / 10% / 15% specialist triage with paired bootstrap 95% CIs.
- `runs/certifiable_resdisc_20261202/evaluation-summary.json` — Clean-trained `ResDisc-2.0x` vs. `ResGlobal-320` 320 px equivalence and unified Stage 1 + Stage 2 frontier.
- `runs/task_capture_test_20261201/evaluation-summary.json` — Held-out 770-image AIROGS task-directed active capture test.
- `runs/publication_acquisition_20261201/evaluation-summary.json` — Cross-source 18-source (6,217-image) partial-improvement retake replay.

---

## 4. Key Training & Evaluation Entry Points

All commands run from the repository root (require local prepared datasets and/or parent checkpoints; see individual runbooks in `docs/operations/`):

| Pipeline | Primary Scripts | Runbook |
|---|---|---|
| **Robust Stage-2 training, 6-benchmark audit & 10% triage** | `tools/train_robust_backbone_20261202.py`, `tools/train_robust_certifiable_20261202.py`, `tools/evaluate_robust_certifiable_20261202.py`, `tools/evaluate_human_review_triage_20261202.py` | `docs/operations/robust-stage2-runbook.en.md` |
| **Clean certifiable ResDisc & 320 px equivalence** | `tools/train_certifiable_resdisc_20261202.py`, `tools/evaluate_certifiable_resdisc_20261202.py`, `tools/evaluate_unified_pipeline_20261202.py` | `docs/operations/certifiable-resdisc-runbook.en.md` |
| **Task-directed active capture (54 action heads)** | `tools/run_task_capture_20261201.py`, `tools/evaluate_task_capture_test_20261201.py`, `tools/verify_task_capture_test_20261201.py` | `docs/operations/task-capture-runbook.en.md` |
| **Cross-source partial retake & multi-view fusion** | `tools/prepare_publication_cohort_20261201.py`, `tools/train_publication_value_20261201.py`, `tools/evaluate_publication_acquisition_20261202.py`, `tools/run_multiview_research_20261202.py` | `docs/operations/multiview-acquisition-runbook.en.md` |
| **Native ROI & two-budget allocation** | `tools/run_canonical_roi_20261202.py`, `tools/run_sparse_native_inference_20261202.py`, `tools/verify_native_roi_20261202.py` | `docs/operations/native-roi-runbook.en.md` |
| **Active capture workbench & ONNX packaging** | `tools/train_active_capture_20261201.py`, `tools/export_demo_inference.py`, `tools/package_demo.py`, `tools/package_portable_demo.py` | `docs/operations/active-capture-runbook.en.md`, `tools/demo_bundle/PORTABLE.md` |
| **Disc quality & JustRAIGS negative result** | `tools/prepare_disc_locator_20261122.py`, `tools/train_disc_locator_20261122.py`, `tools/analyze_disc_quality_20261122.py`, `tools/verify_disc_completion_20261122.py` | `docs/operations/disc-experiment-runbook.en.md` |
| **Base data expansion & 3-seed controls** | `tools/freeze_expansion_training_20261113.py`, `tools/run_expansion_experiments_20261113.py`, `tools/run_followup_experiments_20261115.py` | `docs/operations/training-runbook.en.md` |

---

## 5. Rules & Invariants for Continuing AI Agents

1. **Preserve frozen paths and fingerprints:** Many training and verification scripts hash module paths inside `training/` and config JSONs inside `configs/`. Do not move, rename, or modify frozen configs or completed `runs/` directories; write new experiments to a new dated directory.
2. **Respect cohort boundaries:** Association groups built from file and RGB-pixel hashes are disjoint across training (15,480), validation (2,046), development, and evaluation sets (`data/prepared/expanded_20261113/cohort_verification.json`). Never fit thresholds, calibrators, or action heads on evaluation partitions.
3. **Distinguish selected vs. final checkpoints:** Always report both validation-selected updates and total training budgets (e.g., `Robust-B0` selected at +600 / 1,200 additional updates; `Robust-ResGlobal-320` and `Robust-ResDisc-2.0x` selected at 1,000 / 1,000 updates).
4. **Keep research vs. clinical scope explicit:** Screening scores are uncalibrated research logits/probabilities relative to $\tau_{95}=0.735$, not population disease probabilities. Retake replay is simulation-based; prospective clinical validation and remote specialist upload are planned next steps (`docs/operations/next-steps.en.md`).
5. **Follow `AGENTS.md` for reporting:** New progress reports belong in `docs/progress/YYYY-MM-DD/` with matched English/Chinese Markdown, LaTeX, and PDF outputs; preserve historical reports untouched.

---

## 6. Recommended Next Engineering Steps

See `docs/operations/next-steps.en.md` for full detail:
1. **Remote specialist grading portal (network layer):** Resumable upload of `eye-sentinel-review-packet-v1` JSON + full-resolution PNGs for the ~10% flagged cases, plus structured specialist disposition return.
2. **Prospective multi-site clinical study:** Consecutive enrollment at primary-care/outreach clinics comparing task-directed retake guidance against routine capture with timed human ophthalmologist grading.
3. **Real-world poor-quality pair expansion:** Collect paired low/high-quality same-eye portable-camera captures with logged operator adjustments to reduce remaining flips on real blur (Real Fundus 120 pairs) and monitor unseen-camera shifts.
