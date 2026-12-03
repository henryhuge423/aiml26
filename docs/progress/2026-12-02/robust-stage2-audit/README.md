# 2026 年 12 月 2 日：阶段二成对退化稳健训练、六项严格对抗审计与人工复核分流

[English](README.en.md)

- [中文 Markdown](robust-audit.zh.md) · [中文 PDF（4 页）](robust-audit.zh.pdf) · [中文 LaTeX](robust-audit.zh.tex)
- [English Markdown](robust-audit.en.md) · [English PDF（6 页）](robust-audit.en.pdf) · [English LaTeX](robust-audit.en.tex)

本报告记录对 `Robust-ResGlobal-320` 与 `Robust-ResDisc-2.0×`（各 1,000 步成对解析光学退化微调＋实时冻结 $z_0$＋残差校准正则）的 **6 项严格对抗审计**，并明确去掉站不住脚的“台式机省 ResNet-50 算力”和“云端传 9.8 KB 跑 AI”申明：
1. 8,454 张干净图刷新全库新高（疾病集 AUROC **0.9614**、Sens@95% **81.0%**、Brier **0.0786**）；
2. 6,217 张 CoFe 光学退化首拍（$\tau_{95}$ 少 **152** 错、少 **161** 漏判）；
3. 6,217 张未见 ArcNet 混浊（$\tau_{95}$ 少 **214** 错、少 **276** 漏判、Brier 降 **0.0418**）；
4. 138 对真实临床同眼照（HRF 18 眼翻转率 38.9%→11.1%，Real Fundus 120 眼未超越 B0）；
5. 无 GPU 普通电脑 CPU 延迟（102.6 ms/眼，证实本地可 100% 离线运行 AI）；
6. **10% 人工眼科复核分流**（现实 85%/95% 医生下，判阴边界优先将干净集漏判砍半、检出率由 84.8% 升至 **92.5%**，CoFe/ArcNet 分别升至 **83.0% / 68.7%**，且远程仅需同步这 10% 复核原图、省 90% 流量）。

完整数据：[five-benchmark-audit.json](../../../../runs/robust_certifiable_20261202/five-benchmark-audit.json) · [human-review-triage-summary.json](../../../../runs/robust_certifiable_20261202/human-review-triage-summary.json)。
