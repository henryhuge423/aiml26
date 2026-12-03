# December 2, 2026: Certifiable Bounded-Residual Screening and 320px Resolution Equivalence

[中文](README.md)

- [English Markdown](certifiable-zero-upload.en.md) · [English PDF (6 pages)](certifiable-zero-upload.en.pdf) · [English LaTeX](certifiable-zero-upload.en.tex)
- [中文 Markdown](certifiable-zero-upload.zh.md) · [中文 PDF (5 pages)](certifiable-zero-upload.zh.pdf) · [中文 LaTeX](certifiable-zero-upload.zh.tex)

This report documents the controlled end-to-end bounded-residual study (`ResDisc-2.0x` vs. `ResGlobal-320`, $\alpha_{\max}=2.5$) across 8,454 unique evaluation images, establishing **320px input-resolution equivalence** against native optic-disc crops (removing brittle high-res cropping for AI inference), Field-Adaptive routing reaching Disease AUROC **0.9585** and Sens@95% **80.2%**, and the cross-threshold zero-flip safety certificate. For subsequent paired-degradation fine-tuning, plain-CPU latency (0.10 s/eye), and 10% human ophthalmologist triage, see the [six-benchmark audit](../robust-stage2-audit/robust-audit.en.md).

Runbook: [certifiable-resdisc-runbook.en.md](../../../operations/certifiable-resdisc-runbook.en.md) · Data: [runs/certifiable_resdisc_20261202/](../../../../runs/certifiable_resdisc_20261202/).
