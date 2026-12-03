# 文档导航

[English](README.en.md) | 中文

最新结果见[学习下一次拍摄的筛查价值](progress/2026-12-01/task-directed-acquisition/task-acquisition.zh.md)：54 个动作回归头完成训练；770 张留出测试、相同 462 次拍摄下，连续任务策略错误从细节策略的 144 降到 108。见[任务收益运行说明](operations/task-capture-runbook.md)。[首轮动作收益与网页](progress/2026-12-01/active-capture.zh.md)及[流程与定位报告](progress/2026-12-01/capture-workflow.zh.md)保留。

此前[11 月 30 日视盘动作分析](progress/2026-11-30/disc-actions.zh.md)比较局部传输、计算分配与实拍；[11 月 29 日可行性评估](progress/2026-11-29/capture-feasibility.zh.md)讨论选图、重拍与采集停止，固定 q 门槛跨来源失效。

此前实验见[11 月 22 日完整视盘质量与 JustRAIGS 结果](progress/2026-11-22/disc-experiment-results.zh.md)：五阶段已完成，定位和捕获收益未达预设门槛，本轮不进入疾病重训。首轮训练快照保持原有内容。

前一轮的复核名额分配、三种子架构对照与理论推导见[11 月 21 日实验与研究分析](progress/2026-11-21/README.md)。

更早的 18 组训练、质量复核及十组图表见[三种子训练完成分析](progress/2026-11-15/completed-experiments/README.md)，数据审查见[11 月 13 日目录](progress/2026-11-13/README.md)。操作文档描述当前入口，历史记录保留各阶段的版本与实验背景。

| 分类 | 入口 | 内容 |
|---|---|---|
| 进度报告 | [按日期索引](progress/README.md) | 中英文 Markdown、PDF、LaTeX、图表和汇总数据。 |
| 当前操作 | [运行手册](operations/training-runbook.md) | 本轮数据版本、配置、状态核查及报告生成。 |
| 视盘实验复核 | [运行与只读复算](operations/disc-experiment-runbook.md) | 已同步的派生数据、执行顺序及历史报告保护。 |
| 实验计划 | [计划索引](superpowers/README.md) | 实施计划与最终执行结果。 |
| 代码与配置 | [工具入口](../tools/README.md) · [公共模块](../training/README.md) · [配置索引](../configs/README.md) | 实验步骤和复用实现。 |
| 运行结果 | [运行目录](../runs/README.md) | Git 中的数值记录与本地数据、模型的范围。 |
| 后续工作 | [下一步](operations/next-steps.md) | 采样与退化对照、模型选择、复核规则和最终评价。 |
| 准备核验 | [训练准备](operations/training-readiness.md) | 当前实验输入及完成状态的检查依据。 |
| 方法协议 | [研究训练与评价协议](operations/training-protocol-2026-11-09.md) | 分数定义、数据用途、人工复核比较及评价指标。 |
| 数据研究 | [扩展数据研究](research/data-expansion-2026-11-11.md) | 11 月 11 日的来源研究，及 [outline](research/data-expansion/outline.yaml)、[字段定义](research/data-expansion/fields.yaml)。 |
| 历史记录 | [历史索引](historical/README.md) | 早期提案、审计、训练快照及原操作文档。 |
| 全仓库目录 | [目录说明](DIRECTORY.md) | 代码、数据、运行结果和项目背景材料的位置。 |

`progress/` 下的目录统一使用 `YYYY-MM-DD`。同一天的相关工作放在同一目录，按主题使用小写英文和连字符命名；主报告以 `.zh`／`.en` 区分语言，并保留同名 `.md`、`.pdf`、`.tex`。11 月 13 日目录内的 `data-review/`、`training-results/`、`experimental-analysis/` 对应数据与方法、实验执行和结果解释。

历史材料保留原有事实和表达，仅调整位置及引用。`notes/` 保存课程评审和前期研究笔记，`archive/` 保存早期提案。数据、训练配置和运行目录保持原路径。
