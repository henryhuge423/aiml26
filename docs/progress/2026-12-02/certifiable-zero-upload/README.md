# 2026 年 12 月 2 日：可认证有界残差判读与 320px 标准输入等价性研究

[English](README.en.md)

- [中文 Markdown](certifiable-zero-upload.zh.md) · [中文 PDF（5 页）](certifiable-zero-upload.zh.pdf) · [中文 LaTeX](certifiable-zero-upload.zh.tex)
- [English Markdown](certifiable-zero-upload.en.md) · [English PDF（6 页）](certifiable-zero-upload.en.pdf) · [English LaTeX](certifiable-zero-upload.en.tex)

本报告记录针对机制审计缺口开展的端到端有界残差对照研究（`ResDisc-2.0×` vs `ResGlobal-320`，$\alpha_{\max}=2.5$）：在 8,454 张唯一评价图上证明 **320px 标准全图输入已追平高分原生视盘裁剪**（消除脆弱的原生裁剪依赖），视野自适应路由将疾病评价 AUROC 推至 **0.9585**、Sens@95% 升至 **80.2%**，并给出跨五档临床阈值的数学零翻转安全证书。关于本地 CPU 实测（0.10 秒/眼）、成对退化微调与 10% 人工眼科复核分流的最新审定见 [六项对抗审计](../robust-stage2-audit/robust-audit.zh.md)。

复现手册：[certifiable-resdisc-runbook.md](../../../operations/certifiable-resdisc-runbook.md) · 数据：[runs/certifiable_resdisc_20261202/](../../../../runs/certifiable_resdisc_20261202/)。
