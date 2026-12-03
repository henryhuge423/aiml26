# December 2, 2026: Certifiable Bounded-Residual Screening and Zero-Upload Equivalence

[中文](README.md)

- [English Markdown](certifiable-zero-upload.en.md) · [English PDF (6 pages)](certifiable-zero-upload.en.pdf) · [English LaTeX](certifiable-zero-upload.en.tex)
- [中文 Markdown](certifiable-zero-upload.zh.md) · [中文 PDF (5 pages)](certifiable-zero-upload.zh.pdf) · [中文 LaTeX](certifiable-zero-upload.zh.tex)

This report documents the follow-up experimental round resolving the three computational gaps from the mechanistic audit: end-to-end training of `ResDisc-2.0x` and its matched zero-upload full-field control `ResGlobal-320` ($\alpha_{\max}=2.5$), verification of the mathematical zero-flip certificate across all 8,454 unique evaluation images and five clinical thresholds (64.9%–72.4% compute saved, 0 binary diffs everywhere), proof of zero-upload equivalence on high-resolution full-field clinical cameras (9.8 KiB thumbnail, −98.8% upload), field-adaptive zero-upload routing (Disease AUROC **0.9585**, Sensitivity@95%Spec **80.2%**, simultaneously −108 misses and −26 FP at clinical $\tau_{95}$), and unified Stage 1 + Stage 2 degraded high-resolution evaluation (1,794 photos).

Runbook: [certifiable-resdisc-runbook.en.md](../../../operations/certifiable-resdisc-runbook.en.md) · Report script: [build_certifiable_report_20261202.py](../../../../tools/build_certifiable_report_20261202.py) · Artifacts: [runs/certifiable_resdisc_20261202/](../../../../runs/certifiable_resdisc_20261202/).
