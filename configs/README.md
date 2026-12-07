# 实验配置目录

[English](README.en.md) | 中文 · [交接指南](../HANDOFF.md)

配置按实验版本和日期分目录，路径与冻结内容参与复现校验并保持不变。报告区分固定预算结束权重与验证集选中权重。

| 目录 | 用途 |
|---|---|
| `robust_workbench_20261203/` | 当前本地工作台 8 文件冻结配置（`app-models.json`）：主动重拍＋`Robust-B0`＋`Robust-ResGlobal-320` / `Robust-ResDisc-2.0×`（$\tau_{95}=0.7351$，$\alpha_{\max}=2.5$）＋10% 专科复核阈值。 |
| `native_roi_20261202/` | 像素一致的原生视盘裁剪协议（`final-protocol.json`）及早期双预算原生请求协议（`protocol.json`）。 |
| `multiview_acquisition_20261202/` | 多来源观测历史证据融合与成对退化主干微调协议。 |
| `joint_evidence_20261202/` | 物理重拍与二次判读联合双预算规划协议。 |
| `publication_acquisition_20261201/` | 18 来源跨来源部分重拍回放协议（`protocol.json`）与配对自助法评估配置（`evaluation-20261202.json`）。 |
| `task_capture_20261201/` | 筛查任务收益训练（54 个动作头）、内部选择、三种子与连续采集预算。 |
| `active_capture_20261201/` | 局部细节动作增益协议（`protocol.json`）与早期 6 文件工作台绑定（`app-models.json`，阈值 0.5991）。 |
| `capture_20261201/` | 首轮视盘分割、缺陷分类器与 4 文件采集应用绑定。 |
| `disc_quality_20261122/` | [视盘质量冻结协议](disc_quality_20261122/protocol.json)，包括数据角色、定位训练、几何、失焦、排序与停止门槛。 |
| `research_followup_20261121/` | 补齐 ResNet-50 两个种子的固定预算训练配置。 |
| `calibrated_defocus_20261118/`、`backbone_20261118/` | 同眼标定退化与架构对照。 |
| `followup_20261115/` | 六方案、三个匹配种子的 18 组训练队列。 |
| `expanded_20261113/` | 原数据与扩展数据、30% / 50% 混合退化对照。 |
| `formal_v3/` 与目录根的 JSON | 早期正式训练及 EyeQ 质量模型配置。 |

[文档总览](../docs/README.md) · [脚本总览](../tools/README.md) · [运行记录](../runs/README.md)。
