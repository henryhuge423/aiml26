# 2026 年 12 月 2 日：可认证有界残差判读与零补传等价性研究

[English](README.en.md)

- [中文 Markdown](certifiable-zero-upload.zh.md) · [中文 PDF（5 页）](certifiable-zero-upload.zh.pdf) · [中文 LaTeX](certifiable-zero-upload.zh.tex)
- [English Markdown](certifiable-zero-upload.en.md) · [English PDF（6 页）](certifiable-zero-upload.en.pdf) · [English LaTeX](certifiable-zero-upload.en.tex)

本报告记录针对三大核心缺口开展的新一轮端到端实验：端到端训练有界残差模型 `ResDisc-2.0×` 与完全匹配零补传对照 `ResGlobal-320`（$\alpha_{\max}=2.5$），在 8,454 张唯一评价图上验证了跨五档临床阈值的数学零翻转证书（省算力 64.9%–72.4%，全部严格 0 差异）、高分辨率临床相机上的零补传等价性（单张 9.8 KiB 缩略图省 98.8% 流量），以及视野自适应零补传路由（疾病评价 AUROC **0.9585**、95% 特异度灵敏度 **80.2%**，临床 $\tau_{95}$ 下同步少 108 漏判与 26 误报）；并完成 1,794 张高分退化图的阶段一＋二联合前沿评测。

复现手册：[certifiable-resdisc-runbook.md](../../../operations/certifiable-resdisc-runbook.md) · 绘图与编译脚本：[build_certifiable_report_20261202.py](../../../../tools/build_certifiable_report_20261202.py) · 实验数据：[runs/certifiable_resdisc_20261202/](../../../../runs/certifiable_resdisc_20261202/)。
