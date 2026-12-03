# 全图退化下的疾病主干微调

[English](README.en.md)

从旧 EfficientNet-B0 第 2,400 次更新初始化，在联合疾病训练集 15,480 张图上，比较干净与全图退化的成对观察。监督为两幅图的疾病标签损失与 0.2 倍概率一致性损失。额外训练 1,200 次更新，每 300 次用原 2,046 张干净验证图评价，按分来源平均 Brier 选择权重。

[协议](protocol-binding.json) · [状态](status.json) · [验证](validation-summary.json) · [完成摘要](training-summary.json) · [运行与恢复](../../docs/operations/multiview-acquisition-runbook.md)

`best.pt` 是验证选中的检查点，`last.pt` 是最后一次验证后的检查点。本轮连续采集评价使用旧主干和新证据模型；这套新主干将用于后续特征更新。
