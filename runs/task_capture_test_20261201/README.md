# 任务收益采集：770 张留出测试

[English](README.en.md) · [报告](../../docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.zh.md)

770 张此前留出的 AIROGS 测试图，385 张阳性、385 张阴性，770 个已知关联组。选定模型、阈值和预算在推理前记录；测试不参与拟合。

相同 462 次拍摄，单动作任务策略的错误为 136，细节策略为 152；连续任务策略为 108，连续细节策略为 144。配对关联组 95% 错误差区间分别为 −29 至 −2、−53 至 −20。

[汇总](evaluation-summary.json) · [等量预算](equal-budget.csv) · [逐图决策](selected-decisions.csv) · [固定输入](protocol-binding.json) · [复算核验](verification.json)。完整测试清单、逐图特征与缓存保留本地。入口为 `tools/evaluate_task_capture_test_20261201.py` 与 `tools/verify_task_capture_test_20261201.py`。
