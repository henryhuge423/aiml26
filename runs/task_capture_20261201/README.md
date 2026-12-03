# 任务收益与连续采集 · 2026 年 12 月 1 日

[English](README.en.md) · [中文报告](../../docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.zh.md) · [PDF](../../docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.zh.pdf)

使用 767 张 AIROGS 原验证分区图训练采集策略，773 张开发图评价。六种输入与目标组合各有三个种子、三种动作，共 54 个回归头，每个完成固定 150 次迭代。疾病网络沿用第 2,400 次更新。

| 文件 | 内容 |
|---|---|
| [训练摘要](training-summary.json) | 内部关联组选择、六组合、三个种子和模型哈希。 |
| [评价汇总](evaluation-summary.json) | 一次与连续采集、等量预算、停止、种子和配对区间。 |
| [等量预算](equal-budget.csv) | 各策略逐预算的分类错误、漏判、误报与细节指数。 |
| [逐图决策](selected-decisions.csv) | 选定策略在 464 次单动作与 928 次连续动作下的状态和预测。 |
| [输入摘要](protocol-binding.json) | 协议、数据清单、疾病模型和源码指纹。 |
| [数值核验](verification.json) | 54 个训练头、数据角色、拍摄次数与结果复算。 |
| [相关研究背景](literature-context.json) | Europe PMC 返回的三项质量评价与采集指导研究。 |

模型、逐图特征与模拟缓存保留本地。运行入口见[专用说明](../../docs/operations/task-capture-runbook.md)。
