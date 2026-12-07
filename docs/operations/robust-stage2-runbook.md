# 阶段二成对退化稳健训练、六项审计与 10% 人工复核分流运行手册

2026 年 12 月 2 日 · [English](robust-stage2-runbook.en.md)

本手册复现最终阶段二成对退化稳健筛查模型、五项对抗基准审计与 10% 专科人工复核分流评估（产物位于 `runs/robust_backbone_20261202/` 与 `runs/robust_certifiable_20261202/`）。完整分析见[双语审计报告](../progress/2026-12-02/robust-stage2-audit/robust-audit.zh.md)。

## 方法概要

1. **稳健全局主干（`Robust-B0`）**：从第 2,400 次更新的 EfficientNet-B0 权重出发，在 15,480 张多来源训练图上采用干净/退化成对视图与概率一致性微调 1,200 次额外更新；在 2,046 张干净验证图上按来源宏平均 Brier 选优，最终**验证选中第 +600 次额外更新**（`runs/robust_backbone_20261202/best.pt`，预算结束为 +1,200 次更新）。
2. **成对退化有界残差更新器（`Robust-ResGlobal-320` 与 `Robust-ResDisc-2.0×`）**：从 `runs/certifiable_resdisc_20261202/` 中的干净阶段二权重初始化，在实时冻结 `Robust-B0` 的对数几率与 1,280 维表征上，加入解析光学退化（离焦模糊、非均匀光照、眩光斑、类白内障混浊）、干净-退化一致性（`--consistency-weight 0.25`）和残差 L2 正则（`--delta-l2 0.015`），微调有界残差网络（$\alpha_{\max}=2.5$）。两个模型各训练 1,000 次更新，均在**第 1,000 次更新**获验证选优（`selected_update = 1000`，`final_update = 1000`）。
3. **五项对抗基准审计**：在以下五个基准上对比 `Robust-B0`、干净阶段二对照、`Robust-ResGlobal-320`、`Robust-ResDisc-2.0×` 与视野自适应路由：
   - 干净多层次评价集（8,454 张唯一原图；6,965 张 17 来源疾病评价集）
   - CoFe 光学退化（18 来源 6,217 张；剔除镜像 5,213 张）
   - ArcNet 持续白内障混浊（18 来源 6,217 张；剔除镜像 5,213 张）
   - 真实临床同眼高低质量配对（120 对 Real Fundus + 18 对 HRF = 138 对）
   - CPU/GPU 延迟实测与零翻转数学证书核验
4. **10% 专科人工复核分流（`training/triage.py`）**：在冻结阈值 $\tau_{95}=0.735071$（2,046 张验证集 95% 特异度标定）下，对比理想与现实（灵敏度 85% / 特异度 95%）模拟阅片者在 5% / 10% / 15% 复核名额下的 `borderline_negative`（判阴边界优先）与 `gray_zone_uncertainty`（灰区不确定度）策略。

## 复现命令（在仓库根目录执行）

需要本地数据清单（`data/prepared/native_roi_20261202/manifest.csv` 与原图）、回放缓存及干净阶段二初始权重。Windows 下若使用项目本地环境，可将 `python` 替换为 `tools/training_python.cmd`（或 `.envs/training/python.exe`）。

```bash
# 1. 运行有界残差、分流策略与工作台集成单元测试
python -m pytest tests/test_certifiable_resdisc.py tests/test_robust_workbench.py -v

# 2. 训练成对退化 Robust-B0 主干（1,200 次额外更新；验证选中 +600）
python tools/train_robust_backbone_20261202.py --updates 1200 --seed 20261202

# 3. 训练 Robust-ResGlobal-320 与 Robust-ResDisc-2.0×（各 1,000 次更新；验证选中 1,000）
python tools/train_robust_certifiable_20261202.py --mode resglobal --updates 1000 --eval-every 250 --workers 0
python tools/train_robust_certifiable_20261202.py --mode resdisc --updates 1000 --eval-every 250 --workers 0

# 4. 运行五项对抗基准审计（干净、CoFe、ArcNet、真实配对、延迟与证书）
python tools/evaluate_robust_certifiable_20261202.py

# 5. 运行 5% / 10% / 15% 人工专科复核分流与配对自助法 95% 置信区间评估
python tools/evaluate_human_review_triage_20261202.py

# 6. 生成双语图表、LaTeX 与 PDF 审计报告
python tools/build_robust_audit_report_20261202.py
```

## 主要产物

- 主干训练与验证摘要：`runs/robust_backbone_20261202/training-summary.json`、`validation-summary.json`
- 阶段二训练摘要与曲线：`runs/robust_certifiable_20261202/resglobal/training-summary.json`、`runs/robust_certifiable_20261202/resdisc/training-summary.json` 及对应 `validation-curve.json`
- 五项对抗审计汇总：`runs/robust_certifiable_20261202/five-benchmark-audit.json`
- 人工复核分流汇总：`runs/robust_certifiable_20261202/human-review-triage-summary.json`
- 工作台冻结配置：`configs/robust_workbench_20261203/app-models.json`
- 双语报告目录：`docs/progress/2026-12-02/robust-stage2-audit/`
