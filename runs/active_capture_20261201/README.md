# 主动图像采集 · 2026 年 12 月 1 日

[English](README.en.md) · [研究报告](../../docs/progress/2026-12-01/active-capture.zh.md) · [PDF](../../docs/progress/2026-12-01/active-capture.zh.pdf) · [交互网页](../../site/index.html)

训练六个区域细节与动作增益回归器；414 张训练图构造 4,968 个情景，103 张留出图构造 1,236 个情景。相同 742 次调整时，收益策略比按缺陷类型选动作多恢复 5.82 分细节。AIROGS 的 773 张局部退化回放中，相同 464 次调整将首拍总错误 222 降至 164。

| 文件 | 内容 |
|---|---|
| [training-summary.json](training-summary.json) | 六个目标、固定 150 次迭代、情景数与预测误差。 |
| [protocol-binding.json](protocol-binding.json) | 输入和训练源码哈希；原训练源码快照保存在本地 training-sources。 |
| [equal-budget-summary.json](equal-budget-summary.json) · [CSV](equal-budget.csv) | 371、742、1,113 次调整的等量对照与配对区间。 |
| [disease-summary.json](disease-summary.json) | 773 张 AIROGS 开发图、固定疾病权重和 464 次调整。 |
| [ranker-summary.json](ranker-summary.json) | 60 对校准、60 对 Real Fundus 回放和 18 对 HRF 回放。 |
| [real-pair-summary.json](real-pair-summary.json) | 单独使用合成细节回归时的实拍探索记录；网页选优使用真实配对校准。 |
| [browser-verification.json](browser-verification.json) | 独立网页、服务网页、三次上传、自动筛查与导出。 |

本地 `action-gain.joblib`、`capture-ranker.joblib`、训练情景缓存与逐图预测不提交 Git。演示网页的 JPEG 预览和冻结模型数据在 `site/`。应用使用前轮定位、全图质量与疾病模型以及本轮新权重；观察记录可选。

训练与复算命令见[运行手册](../../docs/operations/active-capture-runbook.md)。下一轮可以扩展局部缺陷图、连续动作策略和局部疾病分支训练。
