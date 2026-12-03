# Certifiable Bounded-Residual Screening and Zero-Upload Routing Runbook

December 2, 2026 · [中文](certifiable-resdisc-runbook.md)

This runbook reproduces the follow-up research round (`runs/certifiable_resdisc_20261202/`) designed to close the three computational gaps identified in the mechanistic audit:

1. **Certifiable bounded-residual network (`training/certifiable_resdisc.py`):** Starting from the frozen paired-degradation robust EfficientNet-B0 (`runs/robust_backbone_20261202/best.pt`) global logit $z_0$ and 1,280-dim embedding, an end-to-end trainable ResNet-50 encoder and full-representation gated residual head (removing the 32-dim PCA bottleneck) produce a strictly bounded update $z_v = z_0 + a_v\,\alpha_{\max}\tanh(\Delta_\theta / \alpha_{\max})$ with $\alpha_{\max}=2.5$. For any clinical threshold $\tau$, every case with $|z_0 - \operatorname{logit}(\tau)| \ge \alpha_{\max}$ is mathematically guaranteed to retain its initial classification.
2. **Matched zero-upload control:** Using identical frozen $z_0$, fusion architecture, 15,480 training images, effective batch size 32, optimizer, and 2,046-image validation selection, we train both `ResDisc-2.0x` (2.0× optic-disc crop, 50% native / 50% thumbnail shared weights, full-field fallback reuse) and `ResGlobal-320` (zero-upload full 320px thumbnail ResNet-50 control).
3. **Unified Stage 1 + Stage 2 benchmark:** Under physically matched 960×960 CoFe optical degradation, Stage 1 robust B0 active retakes feed directly into Stage 2 certifiable sparse reading on the high-resolution full-field clinical cohort (1,794 eval / 483 policy-validation images).

## Commands (from repository root)

```powershell
# 1. Unit tests (zero-init, strict bound, availability mask, zero-flip certificate theorem)
.\.envs\training\python.exe -m pytest tests/test_certifiable_resdisc.py -v

# 2. End-to-end training of ResDisc-2.0x and matched ResGlobal-320 control (--workers 0 for low RAM)
.\.envs\training\python.exe tools/train_certifiable_resdisc_20261202.py --mode resdisc --updates 1500 --eval-every 300 --workers 0
.\.envs\training\python.exe tools/train_certifiable_resdisc_20261202.py --mode resglobal --updates 1200 --eval-every 300 --workers 0

# 3. Four-stratum evaluation, 5 clinical operating thresholds, and certificate audit across 8,454 images
.\.envs\training\python.exe tools/evaluate_certifiable_resdisc_20261202.py --workers 0

# 4. End-to-end Stage 1 (camera retake) + Stage 2 (certifiable sparse read) unified frontier
.\.envs\training\python.exe tools/evaluate_unified_pipeline_20261202.py

# 5. Build bilingual figures, LaTeX, and PDFs
C:\ProgramData\anaconda3\python.exe tools/build_certifiable_report_20261202.py
```

## Outputs

- Training summaries: `runs/certifiable_resdisc_20261202/resdisc/training-summary.json`, `runs/certifiable_resdisc_20261202/resglobal/training-summary.json`
- Multi-stratum & clinical evaluations: `runs/certifiable_resdisc_20261202/evaluation-summary.json`, `source-breakdown.csv`, `budget-curves.csv`, `field-adaptive-zero-upload-summary.json`
- Unified Stage 1 + Stage 2 frontier: `runs/certifiable_resdisc_20261202/unified_stage12/unified-summary.json`, `unified-frontier.csv`
- Bilingual report: `docs/progress/2026-12-02/certifiable-zero-upload/`
