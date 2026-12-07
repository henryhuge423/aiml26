# Paired-Degradation Robust Stage-2 Training, Six-Benchmark Audit, and 10% Triage Runbook

December 2, 2026 · [中文](robust-stage2-runbook.md)

This runbook reproduces the final Stage-2 paired-degradation robust screening models, the five-benchmark adversarial audit, and the 10% specialist review triage evaluation (`runs/robust_backbone_20261202/` and `runs/robust_certifiable_20261202/`). See the [bilingual audit report](../progress/2026-12-02/robust-stage2-audit/robust-audit.en.md).

## Method Summary

1. **Robust global backbone (`Robust-B0`):** Fine-tunes the update-2,400 EfficientNet-B0 checkpoint on 15,480 multi-source training images with paired clean/degraded views and probability consistency (1,200 additional updates; validation-selected on 2,046 clean validation images by mean source-specific Brier at **+600 additional updates**, `runs/robust_backbone_20261202/best.pt`).
2. **Paired-degradation bounded-residual updaters (`Robust-ResGlobal-320` & `Robust-ResDisc-2.0x`):** Starting from the clean-trained Stage-2 checkpoints under `runs/certifiable_resdisc_20261202/`, fine-tunes each `BoundedResidualDiscNet` ($\alpha_{\max}=2.5$) with analytic optical degradations (defocus blur, non-uniform illumination, glare spots, cataract-like haze), clean-degraded consistency (`--consistency-weight 0.25`), and residual L2 regularization (`--delta-l2 0.015`) against live frozen `Robust-B0` logits and embeddings. Each model trains for 1,000 updates and is validation-selected at **update 1,000** (`final_update = 1000`).
3. **Adversarial five-benchmark audit:** Evaluates `Robust-B0`, clean Stage-2 controls, `Robust-ResGlobal-320`, `Robust-ResDisc-2.0x`, and the field-adaptive routing rule across:
   - Clean multi-stratum evaluation (8,454 unique images; 6,965 clean 17-source Disease set)
   - CoFe optical degradation (6,217 images across 18 sources; 5,213 mirror-excluded)
   - ArcNet persistent cataract haze (6,217 images across 18 sources; 5,213 mirror-excluded)
   - Real clinical same-eye low/high-quality pairs (120 Real Fundus + 18 HRF = 138 pairs)
   - CPU/GPU latency and zero-flip mathematical certificate audit
4. **10% specialist triage (`training/triage.py`):** Evaluates 5%, 10%, and 15% specialist review budgets under ideal and realistic (85% sensitivity / 95% specificity) simulated graders, comparing `borderline_negative` and `gray_zone_uncertainty` policies calibrated on the 2,046-image validation set at frozen $\tau_{95}=0.735071$.

## Commands (from repository root)

Requires local prepared datasets (`data/prepared/native_roi_20261202/manifest.csv` and source photographs), replay caches, and clean Stage-2 initialization weights. On Windows with the project environment, replace `python` with `tools/training_python.cmd` (or `.envs/training/python.exe`).

```bash
# 1. Unit tests for bounded residual, triage policies, and workbench integration
python -m pytest tests/test_certifiable_resdisc.py tests/test_robust_workbench.py -v

# 2. Train paired-degradation Robust-B0 backbone (1,200 additional updates; selected at +600)
python tools/train_robust_backbone_20261202.py --updates 1200 --seed 20261202

# 3. Train Robust-ResGlobal-320 and Robust-ResDisc-2.0x (1,000 updates each; selected at 1,000)
python tools/train_robust_certifiable_20261202.py --mode resglobal --updates 1000 --eval-every 250 --workers 0
python tools/train_robust_certifiable_20261202.py --mode resdisc --updates 1000 --eval-every 250 --workers 0

# 4. Run the five-benchmark adversarial audit (clean, CoFe, ArcNet, real pairs, latency & certificates)
python tools/evaluate_robust_certifiable_20261202.py

# 5. Evaluate 5% / 10% / 15% specialist review triage with paired bootstrap 95% CIs
python tools/evaluate_human_review_triage_20261202.py

# 6. Build bilingual figures, LaTeX, and PDF audit reports
python tools/build_robust_audit_report_20261202.py
```

## Outputs

- Backbone training summary: `runs/robust_backbone_20261202/training-summary.json`, `validation-summary.json`
- Stage-2 training summaries & curves: `runs/robust_certifiable_20261202/resglobal/training-summary.json`, `runs/robust_certifiable_20261202/resdisc/training-summary.json`, and matching `validation-curve.json`
- Five-benchmark audit: `runs/robust_certifiable_20261202/five-benchmark-audit.json`
- Human-review triage audit: `runs/robust_certifiable_20261202/human-review-triage-summary.json`
- Frozen workbench binding: `configs/robust_workbench_20261203/app-models.json`
- Bilingual report: `docs/progress/2026-12-02/robust-stage2-audit/`
