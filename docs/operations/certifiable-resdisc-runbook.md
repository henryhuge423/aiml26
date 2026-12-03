# 可认证有界残差判读与零补传分流运行手册

2026 年 12 月 2 日 · [English](certifiable-resdisc-runbook.en.md)

本手册对应围绕核心科学缺口开展的新一轮研究（`runs/certifiable_resdisc_20261202/`）：

1. **有界残差模型（`training/certifiable_resdisc.py`）**：以冻结的成对退化稳健 EfficientNet-B0（`runs/robust_backbone_20261202/best.pt`）全图对数几率 $z_0$ 与 1,280 维表征为起点，端到端微调 ResNet-50 编码器与全维度门控残差头（无 32 维 PCA 瓶颈），输出严格有界更新 $z_v = z_0 + a_v\,\alpha_{\max}\tanh(\Delta_\theta / \alpha_{\max})$（$\alpha_{\max}=2.5$）。对任意临床阈值 $\tau$，满足 $|z_0 - \operatorname{logit}(\tau)| \ge \alpha_{\max}$ 的病例在数学上严格保证不翻转分类。
2. **公平单变量对照**：以完全相同的冻结 $z_0$、网络头、15,480 张训练图、有效批大小 32、优化器与 2,046 张验证集选择，分别训练 `ResDisc-2.0×`（2.0 倍视盘裁剪，50% 原生 / 50% 低分共享权重，定位回退复用全幅缩略图）与 `ResGlobal-320`（零补传全幅 320px 缩略图强对照）。
3. **阶段一＋阶段二联合回放**：在 960×960 高分辨率光学退化模拟下，将稳健 B0 任务驱动重拍接入可认证阶段二判读，评价高分全幅临床队列（1,794 张评价 / 483 张策略验证）。

## 复现命令（仓库根目录执行）

```powershell
# 1. 单元测试（零初始化、严格有界、可用性掩码、跨临床阈值 0 翻转定理）
.\.envs\training\python.exe -m pytest tests/test_certifiable_resdisc.py -v

# 2. 端到端训练主模型与同架构零补传对照（--workers 0 保持低内存占用）
.\.envs\training\python.exe tools/train_certifiable_resdisc_20261202.py --mode resdisc --updates 1500 --eval-every 300 --workers 0
.\.envs\training\python.exe tools/train_certifiable_resdisc_20261202.py --mode resglobal --updates 1200 --eval-every 300 --workers 0

# 3. 8,454 张唯一评价图四层拆解、5 档临床阈值标定与零差异数学证书验证
.\.envs\training\python.exe tools/evaluate_certifiable_resdisc_20261202.py --workers 0

# 4. 阶段一（相机重拍）+ 阶段二（可认证稀疏判读）端到端联合评估
.\.envs\training\python.exe tools/evaluate_unified_pipeline_20261202.py

# 5. 生成双语图表与中英文 Markdown/LaTeX/PDF 报告
C:\ProgramData\anaconda3\python.exe tools/build_certifiable_report_20261202.py
```

## 产物位置

- 训练与验证摘要：`runs/certifiable_resdisc_20261202/resdisc/training-summary.json`、`runs/certifiable_resdisc_20261202/resglobal/training-summary.json`
- 全量分层评价与配对区间：`runs/certifiable_resdisc_20261202/evaluation-summary.json`、`source-breakdown.csv`、`budget-curves.csv`、`field-adaptive-zero-upload-summary.json`
- 阶段一＋二联合前沿：`runs/certifiable_resdisc_20261202/unified_stage12/unified-summary.json`、`unified-frontier.csv`
- 双语研究报告：`docs/progress/2026-12-02/certifiable-zero-upload/`
