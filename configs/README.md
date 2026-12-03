# 实验配置目录

[English](README.en.md) | 中文

配置按实验版本和日期分目录，使用路径与冻结内容保持不变。报告区分固定预算结束权重与验证集选中权重。

| 目录 | 用途 |
|---|---|
| `task_capture_20261201/` | 筛查任务收益训练、内部选择、三个种子与连续采集预算。 |
| `disc_quality_20261122/` | [视盘质量冻结协议](disc_quality_20261122/protocol.json)，包括数据角色、定位训练、几何、失焦、排序与停止门槛。 |
| `research_followup_20261121/` | 补齐 ResNet-50 两个种子的固定预算训练配置。 |
| `calibrated_defocus_20261118/`、`backbone_20261118/` | 同眼标定退化与架构对照。 |
| `followup_20261115/` | 六方案、三个匹配种子的训练队列。 |
| `expanded_20261113/` | 原数据与扩展数据、混合退化对照。 |
| `formal_v3/` 与目录根的 JSON | 早期正式训练及质量模型配置。 |

[文档总览](../docs/README.md) · [脚本总览](../tools/README.md) · [运行记录](../runs/README.md)。
