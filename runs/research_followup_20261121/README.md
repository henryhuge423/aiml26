# 三种子架构与复核研究运行记录

[English](README.en.md) | 中文 · [全部运行目录](../README.md)

本轮补齐 ResNet-50 的两个缺失种子，与已有第三种子及 EfficientNet-B0 的三个种子共同分析。训练各为 2,400 次更新；比较固定 78 张名额、判阴优先、双模型分类、质量增量和阅片收益。

[研究报告及机器汇总](../../docs/progress/2026-11-21/README.md) · [完成状态](status.json) · [后续视盘实验](../disc_quality_20261122/README.md)。

`seed<seed>/resnet50/` 的权重、预测及训练日志保存在本地。`disc_visibility_review/` 保存 78 张盲法视盘材料：图片和空白表给阅片者，分析对照表与阅片材料分开。Git 只同步该材料的[说明](disc_visibility_review/README.zh.md)，抽样与状态见报告目录的 `disc-review-inventory.json`。
