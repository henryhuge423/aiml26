# 2026 年 12 月 1 日：重拍与视盘采集

[English](README.en.md) · [中文报告](../../docs/progress/2026-12-01/capture-workflow.zh.md) · [PDF](../../docs/progress/2026-12-01/capture-workflow.zh.pdf)

本轮完成 414 张训练、103 张留出图的视盘分割训练，以及 2,070/515 个裁剪的合成退化识别。第 29 轮被选中，30 轮、1,560 次更新全部完成。重复几何评价合格 221/229，局部指标的疾病漏诊捕获增量为 −1.33 张。前端与 API 已接入本地权重。

| 文件 | 内容 |
|---|---|
| [训练摘要](segmentation/run_summary.json) | 30 轮曲线、选中与最终轮、权重哈希。 |
| [冻结输入](protocol-binding.json) | 协议、训练清单、分组划分、训练源码哈希。 |
| [几何汇总](geometry-summary.json)与[逐图结果](geometry-rows.csv) | 229 张历史几何开发图、相机分层。 |
| [退化识别](defect-summary.json) | 合成类别、515 个评价裁剪、混淆矩阵。 |
| [错误风险汇总](risk-summary.json)与[逐种子结果](risk-by-seed.csv) | 767 张拟合、773 张开发、78 张复核。 |
| [实拍配对汇总](pairs-summary.json)与[逐对结果](real-pair-selection.csv) | 78 对同眼选图、整图回退与提示出现数。 |
| [专家评分状态](reader-summary.json) | 两份评分表尚空白，缺失观察保持缺失。 |
| [推理核对](inference-verification.json) | 8 张验证图与 4 张实拍的分数与 CPU 耗时。 |
| [浏览器核对](browser-verification.json) | 首拍、重拍、确认、结束、恢复与导出。 |

本地 `segmentation/best.pt`、`segmentation/last.pt`、`defect_classifier.joblib`、`training-split.csv`、`disc-features.csv` 与 `training-sources/` 不提交 Git。训练源快照按 `protocol-binding.json` 验证。现场应用数据另存于 `runs/capture_app_local/`；浏览器全 Y 是流程测试输入，不属于专家评分。

复算与应用启动见[操作手册](../../docs/operations/capture-runbook.md)。保护的疾病测试推理为 0。
