# 工具入口

[English](README.en.md) | 中文 · [项目目录](../docs/DIRECTORY.md)

脚本按实验日期命名，位于原路径，以保持训练指纹与历史引用。公共计算实现放在 [training/](../training/README.md)；本目录负责获取、执行、分析和交付。命令均从项目根目录执行。

## 当前视盘质量实验

完整命令和数据要求见[运行与只读复核手册](../docs/operations/disc-experiment-runbook.md)。

| 用途 | 入口 |
|---|---|
| 来源元数据及按需 ZIP 读取 | `probe_disc_sources_20261122.py`、`disc_source_io_20261122.py` |
| 冻结与标签审计 | `audit_justraigs_disc_20261122.py`、`join_justraigs_verified_20261122.py` |
| 定位器训练 | `prepare_disc_locator_20261122.py`、`train_disc_locator_20261122.py` |
| 独立几何数据与局部测量 | `prepare_disc_geometry_20261122.py`、`measure_disc_quality_20261122.py` |
| 失焦推理与最终分析 | `stress_disc_20261122.py`、`analyze_disc_quality_20261122.py` |
| 训练与完整数值复核 | `verify_disc_training_20261122.py`、`verify_disc_completion_20261122.py` |
| 报告生成 | `report_disc_startup_20261122.py`、`report_disc_results_20261122.py` |

完整数值复核默认只读。训练复核需要本地权重与图片，完整数值复核只需要已同步的派生记录。报告生成与数值复核分开，历史主报告不在例行复核中重建。

## 其他实验

任务收益与连续采集入口：`run_task_capture_20261201.py` 完成状态生成、候选和三种子训练、等量预算与连续评价；`verify_task_capture_20261201.py` 复算主要结果；`report_task_capture_20261201.py` 构建双语报告及逐页预览。见[运行说明](../docs/operations/task-capture-runbook.md)。

| 实验 | 主要入口与报告 |
|---|---|
| 2026-11-21 三种子架构与复核 | `run_research_followup_20261121.py`、`analyze_research_followup_20261121.py`、`prepare_disc_review_20261121.py` · [报告目录](../docs/progress/2026-11-21/README.md) |
| 2026-11-18 同眼标定与架构对照 | `run_calibrated_defocus_20261118.py`、`evaluate_calibrated_defocus_20261118.py`、`analyze_matched_backbones_20261118.py` · [进度索引](../docs/progress/README.md) |
| 2026-11-15 六方案三种子 | `start_followup_experiments_20261115.ps1`、`run_followup_experiments_20261115.py`、`evaluate_followup_20261115.py` · [完整分析](../docs/progress/2026-11-15/completed-experiments/README.md) |
| 2026-11-13 数据扩展 | `freeze_expansion_training_20261113.py`、`start_expansion_experiments_20261113.ps1`、`evaluate_expansion_20261113.py` · [报告目录](../docs/progress/2026-11-13/README.md) |

`training_python.cmd` 使用本地 `.envs/training` 环境。`push_github.ps1` 用本地凭据向项目仓库推送；`-Direct` 临时绕过 Git 代理，不修改全局配置。
