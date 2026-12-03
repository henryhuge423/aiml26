# 2026 年 12 月 2 日：阶段二成对退化稳健训练与五项严格对抗审计

[English](README.en.md)

- [中文 Markdown](robust-audit.zh.md) · [中文 PDF（4 页）](robust-audit.zh.pdf) · [中文 LaTeX](robust-audit.zh.tex)
- [English Markdown](robust-audit.en.md) · [English PDF（4 页）](robust-audit.en.pdf) · [English LaTeX](robust-audit.en.tex)

本报告记录对阶段二有界残差网络（`ResGlobal-320` 与 `ResDisc-2.0×`，$\alpha_{\max}=2.5$）完成 1,000 步成对解析光学退化训练＋实时冻结 $z_0$＋残差校准正则后的 **5 项严格对抗审计**：① 8,454 张干净图零回归并创新高（疾病集 AUROC **0.9614**、Sens@95% **81.0%**、Brier **0.0786**）；② 6,217 张 CoFe 退化首拍（$\tau_{95}$ 少 152 错、少 161 漏判）；③ 6,217 张未见 ArcNet 混浊（$\tau_{95}$ 少 214 错、少 276 漏判、Brier 降 0.0418）；④ 138 对真实临床同眼高低质量照（HRF 18 眼翻转率 38.9%→11.1%，Real Fundus 120 眼未胜过 B0）；⑤ 无 GPU 普通电脑 CPU 延迟（102.6 ms/眼）与 500 人乡村移动义诊带宽现实评估。

完整审计 JSON：[runs/robust_certifiable_20261202/five-benchmark-audit.json](../../../../runs/robust_certifiable_20261202/five-benchmark-audit.json) · 训练脚本：[train_robust_certifiable_20261202.py](../../../../tools/train_robust_certifiable_20261202.py) · 审计脚本：[evaluate_robust_certifiable_20261202.py](../../../../tools/evaluate_robust_certifiable_20261202.py)。
