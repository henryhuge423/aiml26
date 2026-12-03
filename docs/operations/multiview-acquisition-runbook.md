# 多来源诊断与连续证据融合

[English](multiview-acquisition-runbook.en.md)

本轮在 `runs/multiview_acquisition_20261202/` 保存新的实验，不改写先前训练。全部 15,480 张疾病训练图像用于新的证据模型；1,882 张原验证照片的两个退化条件用于学习动作价值。当前动作允许失败或只部分改善照片。

从项目根目录运行：

```powershell
tools/training_python.cmd tools/cache_multiview_training_20261202.py
tools/training_python.cmd tools/run_multiview_research_20261202.py
```

第二条命令在 GPU 上启动成对退化训练，同时在 CPU 上训练三个证据融合模型和动作回归头，随后运行原有 6,217 张图、18 个来源的跨来源评价。诊断主干固定为此前第 2,400 次更新；本轮重新训练的是证据模型与动作模型。另行训练的鲁棒主干尚不用于这套动作评价。

漏判代价实验保持证据模型和概率阈值不变，分别以 1、2、4 倍漏判权重学习动作。主干完成后再评价其在相同退化首拍上的表现：

```powershell
tools/training_python.cmd tools/train_cost_sensitive_acquisition_20261202.py
tools/training_python.cmd tools/evaluate_robust_backbone_20261202.py
```

动作代价结果在 `cost_sensitive/summary.json` 与 `cost_sensitive/source-budget.csv`。主干首拍结果在 `runs/robust_backbone_20261202/evaluation-summary.json`，包含统一 0.5 阈值及各模型以原 AIROGS 验证阴性 95% 分位数校准的对照。

单独复算已生成特征：

```powershell
tools/training_python.cmd tools/train_multiview_acquisition_20261202.py
tools/training_python.cmd tools/evaluate_multiview_acquisition_20261202.py
tools/training_python.cmd -m pytest tests/test_multiview_acquisition.py -q
python tools/report_multiview_acquisition_20261202.py
```

证据模型从已观察照片的疾病特征、疾病分数、像素质量和已尝试动作预测标签。训练时以 30% 概率去掉过去照片，使同一个模型支持“只用最新照片”的对照。动作回归的监督是按关联组三折交叉拟合的 Brier 损失下降。评价把每种模拟条件和来源分别分配同等拍摄次数，先比较相同序列下的证据融合，再比较动作选择。

`dataset-roles.csv` 列出每个疾病来源的训练、验证、开发与评价角色；`supplementary-data-roles.json` 列出质量、轮廓、真实配对与结构标注的用途。`selection-summary.json` 记录内部选择，`training-summary.json` 记录新训练，`source-budget.csv` 与 `primary-decisions.csv` 保存完整评价。当前评价复用先前已评价队列，属于探索性跟进。

成对退化主干在 `runs/robust_backbone_20261202/` 单独保存。它从旧疾病权重初始化，用干净与退化两幅观察的标签损失及概率一致性微调 1,200 次；`best.pt` 由 2,046 张原验证图上的分来源 Brier 平均值选择，`last.pt` 是最后一次验证后的权重。训练中查看 `status.json`、`validation-summary.json` 和 `stdout.log`。需要恢复时运行：

```powershell
tools/training_python.cmd tools/train_robust_backbone_20261202.py --resume
```

报告入口：[2026-12-02 进度目录](../progress/2026-12-02/README.md)。
