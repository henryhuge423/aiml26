# 任务收益采集实验

2026 年 12 月 1 日 · [English](task-capture-runbook.en.md)

本轮从当前图像学习重新对焦、调整曝光和调整睁眼与取景的筛查收益，比较一次调整、连续调整和按成本停止。报告见[任务价值采集](../progress/2026-12-01/task-directed-acquisition/task-acquisition.zh.md)。

在项目根目录执行：

```powershell
tools/training_python.cmd tools/run_task_capture_20261201.py
tools/training_python.cmd tools/verify_task_capture_20261201.py
python tools/report_task_capture_20261201.py
```

已选策略的原留出测试入口为 `tools/training_python.cmd tools/evaluate_task_capture_test_20261201.py`；复算入口为 `tools/training_python.cmd tools/verify_task_capture_test_20261201.py`。770 张测试图本轮已评价，三种子模型、阈值和预算在该次推理前记录；结果保存在 `runs/task_capture_test_20261201/`。

`--stage prepare` 生成累计动作状态与固定疾病网络预测，按图像保存缓存；`--stage train` 训练候选及三个种子的最终回归器；`--stage evaluate` 重算等量预算、连续策略、停止与配对区间。默认顺序执行三阶段。已有逐图缓存可续用。修改数据、模拟方式或疾病权重时，在新运行目录生成缓存；协议和实现摘要保存在 `protocol-binding.json`。

策略训练使用原 AIROGS 验证分区的 767 张图，按关联组再划分内部选择集。评价使用 773 张开发图，沿用前一轮固定退化。疾病模型保持第 2,400 次更新、阈值 0.599103；本轮拟合的是采集策略。

`runs/task_capture_20261201/` 保存训练摘要、评价摘要、等量预算 CSV、逐图选定决策、验证记录及文献检索背景。`cache/`、`scenario-index.csv` 和六个模型文件保留本地。单次调整最多每张一次，连续调整最多每张三种不同动作。停止成本的单位是预计分类损失减少。

报告生成后，中英文 Markdown、LaTeX、PDF 和图表保存到同一日期下的新主题目录；每页预览保存到 `.build/task_capture_20261201/report/`，交付前逐页查看。历史报告与原有应用权重保持原路径。
