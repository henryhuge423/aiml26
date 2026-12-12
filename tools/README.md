# 工具入口

[English](README.en.md) | 中文 · [项目目录](../docs/DIRECTORY.md) · [交接指南](../HANDOFF.md)

脚本按实验日期命名并保持原路径，以维护训练指纹与历史引用。公共计算实现位于 [training/](../training/README.md)；本目录提供数据准备、训练、评测、核验、绘图报告及演示打包的命令行入口。命令均从仓库根目录执行。

## 推送论文到 Overleaf

在 `docs/final-report/overleaf` 中提交 LaTeX 和图表改动，再从 `team_project` 运行以下命令。脚本读取本地 `.secrets/overleaf.token`，通过 Git 将 `main` 推送到 [GlauCoDoc – Group 11 Final Report](https://www.overleaf.com/project/6b1ba6d693403a8d083172d1)。远端有并行改动时，先拉取并核对，再重新推送。

```powershell
.\tools\push_overleaf.ps1 -DryRun  # 检查认证和可推送状态
.\tools\push_overleaf.ps1          # 推送已提交的改动
```

## 最终三阶段方案（2026 年 12 月 1–6 日）

| 模块 | 主要脚本入口 | 运行手册 |
|---|---|---|
| **阶段二：成对退化稳健模型、六项审计与 10% 人工分流** | `train_robust_backbone_20261202.py`、`train_robust_certifiable_20261202.py`、`evaluate_robust_certifiable_20261202.py`、`evaluate_human_review_triage_20261202.py`、`build_robust_audit_report_20261202.py` | [稳健阶段二手册](../docs/operations/robust-stage2-runbook.md) |
| **阶段二：干净有界残差与 320px 等价性** | `train_certifiable_resdisc_20261202.py`、`evaluate_certifiable_resdisc_20261202.py`、`evaluate_unified_pipeline_20261202.py`、`build_certifiable_report_20261202.py` | [有界残差手册](../docs/operations/certifiable-resdisc-runbook.md) |
| **阶段一：任务驱动主动重拍（54 动作头、770 张 AIROGS 测试）** | `run_task_capture_20261201.py`、`evaluate_task_capture_test_20261201.py`、`verify_task_capture_20261201.py`、`verify_task_capture_test_20261201.py`、`report_task_capture_20261201.py` | [任务采集手册](../docs/operations/task-capture-runbook.md) |
| **阶段一：跨来源部分重拍（18 来源 6,217 张）与多视图融合** | `prepare_publication_cohort_20261201.py`、`cache_publication_acquisition_20261201.py`、`train_publication_value_20261201.py`、`evaluate_publication_acquisition_20261202.py`、`verify_publication_acquisition_20261202.py`、`run_multiview_research_20261202.py`、`train_cost_sensitive_acquisition_20261202.py` | [多视图采集手册](../docs/operations/multiview-acquisition-runbook.md) |
| **原生视盘裁剪与双预算消融** | `prepare_native_roi_20261202.py`、`train_native_roi_20261202.py`、`run_canonical_roi_20261202.py`、`run_sparse_native_inference_20261202.py`、`verify_native_roi_20261202.py`、`run_joint_evidence_20261202.py` | [原生视盘手册](../docs/operations/native-roi-runbook.md) |
| **本地工作台、静态回放与便携 ONNX 打包** | `serve_capture_app.ps1`、`train_capture_models_20261201.py`、`train_active_capture_20261201.py`、`train_capture_ranker_20261201.py`、`build_active_website_20261201.py`、`export_demo_inference.py`、`package_demo.py`、`package_portable_demo.py`、`package_model_release.py`、`verify_workbench_redesign.py`、`verify_workbench_viewport.py` | [主动采集手册](../docs/operations/active-capture-runbook.md) · [便携演示说明](demo_bundle/PORTABLE.md) |
| **代码提交 ZIP 打包** | `package_code_submission.py` | [交接指南](../HANDOFF.md) |

## 前期实验（2026 年 11 月 11–30 日）

| 实验 | 主要脚本入口 | 报告与手册 |
|---|---|---|
| **11 月 22–30 日视盘质量与 JustRAIGS** | `probe_disc_sources_20261122.py`、`audit_justraigs_disc_20261122.py`、`prepare_disc_locator_20261122.py`、`train_disc_locator_20261122.py`、`measure_disc_quality_20261122.py`、`stress_disc_20261122.py`、`analyze_disc_quality_20261122.py`、`verify_disc_completion_20261122.py`、`analyze_disc_actions_20261130.py` | [视盘实验手册](../docs/operations/disc-experiment-runbook.md) |
| **11 月 21 日三种子架构与复核** | `run_research_followup_20261121.py`、`analyze_research_followup_20261121.py`、`prepare_disc_review_20261121.py`、`verify_research_delivery_20261121.py` | [11 月 21 日报告](../docs/progress/2026-11-21/README.md) |
| **11 月 18 日同眼标定与架构对照** | `run_calibrated_defocus_20261118.py`、`evaluate_calibrated_defocus_20261118.py`、`analyze_matched_backbones_20261118.py`、`audit_gray_zone_20261118.py` | [进度索引](../docs/progress/README.md) |
| **11 月 15 日六方案三种子** | `start_followup_experiments_20261115.ps1`、`run_followup_experiments_20261115.py`、`evaluate_followup_20261115.py`、`analyze_completed_followup_20261115.py`、`verify_completed_followup_20261115.py` | [训练手册](../docs/operations/training-runbook.md) |
| **11 月 13 日数据扩展与重叠审计** | `audit_*_overlap_20261113.py`、`freeze_expansion_training_20261113.py`、`start_expansion_experiments_20261113.ps1`、`evaluate_expansion_20261113.py`、`verify_expansion_delivery_20261113.py` | [11 月 13 日报告](../docs/progress/2026-11-13/README.md) |

只读核验脚本（`verify_*.py`）基于已保存的派生记录复算主要指标，不会覆盖历史报告。`training_python.cmd` 仅在 Windows 本地存在 `.envs/training` 环境时使用；其他环境可直接安装 `requirements.txt` 后用 `python` 运行。
