# 项目目录说明

[English](DIRECTORY.en.md) | 中文

Eye Sentinel 仓库按应用原型、训练与评价管线、冻结配置、双语文档以及本地数据/权重工作区组织。数据清单与训练脚本依赖的路径保持原位置不变。

| 位置 | 内容与入口 |
|---|---|
| `README.md`、`README_ZH.md` | GitHub 默认英文主页（[README.md](../README.md)）与中文主页（[README_ZH.md](../README_ZH.md)），包含最终方案流程图、核心证据与正式演示包下载。 |
| `HANDOFF.md`、`requirements.txt` | [AI Agent 与评审交接文档](../HANDOFF.md)（架构地图、快速核验命令、冻结权重与规范约束）及完整 Python 依赖清单（[requirements.txt](../requirements.txt)）。 |
| `docs/presentation/` | 第 11 组期末演示：[original-style 原版与版本说明](presentation/README.md)、[含 25 秒流畅动画的 PowerPoint](presentation/Group11_eye_finalpresentation_original_style_animated.pptx)与[PDF](presentation/Group11_eye_finalpresentation_original_style_animated.pdf)。历史版本移至 [archive](../archive/presentation_versions/README.md)。 |
| `docs/course-guidelines/` | 本地课程指南，包括期末演示和报告要求。 |
| `docs/historical/2026-11-06/` | [原始项目提案](historical/2026-11-06/proposal-1106.pdf)。 |
| `app/`、`site/` | 本地主动采集 FastAPI 工作台（`app/`）与独立静态浏览器回放（`site/index.html`，默认英文可切换中文）。 |
| `docs/README.md`、`docs/README.en.md` | [文档总导航](README.md)。 |
| `docs/progress/YYYY-MM-DD/` | 按日期保存的中英文进度报告、PDF、LaTeX、图表与汇总数据（[完整索引](progress/README.md)）。 |
| `docs/progress/2026-12-03/` | [研究进度与应用审查、最终双语方案流程图 PNG/SVG 与便携演示包说明](progress/2026-12-03/README.md)。 |
| `docs/progress/2026-12-02/` | [阶段二成对退化稳健训练、六项对抗审计与 10% 人工复核分流、320px 等价性、综合总览与跨来源部分重拍](progress/2026-12-02/README.md)。 |
| `docs/progress/2026-12-01/` | [任务驱动主动采集、主动采集工作台与首轮流程定位报告](progress/2026-12-01/README.md)。 |
| `docs/progress/2026-11-29/`、`11-30/` | [重拍可行性评估与固定 q 门槛失效](progress/2026-11-29/README.md)及[视盘动作分析](progress/2026-11-30/disc-actions.zh.md)。 |
| `docs/progress/2026-11-22/` | [视盘局部质量与 JustRAIGS 完整实验结果](progress/2026-11-22/README.md)。 |
| `docs/progress/2026-11-21/` | [三种子架构与复核分流研究](progress/2026-11-21/README.md)。 |
| `docs/progress/2026-11-15/` | [18 组三种子训练完成分析](progress/2026-11-15/README.md)。 |
| `docs/progress/2026-11-13/` | [数据扩展审查与首轮退化实验](progress/2026-11-13/README.md)，含 `data-review/`、`training-results/`、`experimental-analysis/`。 |
| `docs/operations/` | 各阶段运行手册、准备核验、方法协议与[下一步计划](operations/next-steps.md)（中英文对照）。 |
| `docs/superpowers/` | [实验计划索引](superpowers/README.md)。 |
| `docs/research/` | 数据扩展调研与结构化提纲。 |
| `docs/historical/` | [按日期归档的早期审计与旧操作记录](historical/README.md)、数据介绍、讲稿及 `planning/`。 |
| `configs/` | [配置索引](../configs/README.md)，按日期保存冻结协议与训练/应用配置。 |
| `training/` | [公共模块索引](../training/README.md)：数据、模型、稳健有界残差、主动采集、质量、复核与视盘定位。 |
| `tools/`、`tests/` | [脚本入口](../tools/README.md)、便携演示包模板（`tools/demo_bundle/`）与自动化测试。 |
| `data/` | [数据工作区说明](../data/README.md)、来源清单与审计记录。 |
| `models/` | [模型资源说明](../models/README.md)，本地初始化、教师与训练权重。 |
| `runs/` | [运行目录索引](../runs/README.md)：已追踪的数值汇总与验证 JSON；图像、权重和缓存保留本地。 |
| `notes/`、`archive/`、`references/` | 前期研究与课程笔记、历史提案与演示版本（`archive/proposal_versions/`、`archive/presentation_versions/`）与本地参考资料。 |
| `.envs/`、`tmp/`、`.cache/`、`.build/`、`.test_tmp/` | 本地运行环境、临时文件、缓存与演示包构建产物（不入库）。 |

主题目录使用小写英文和连字符，进度目录统一使用 `YYYY-MM-DD`。历史正文保持原样；原始数据、模型权重、完整日志与构建缓存留在本地，GitHub 同步代码、配置、文档、PDF、图表和核验后的结果汇总。
