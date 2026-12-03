# 部分重拍改善的跨来源评价

[English](README.en.md) · [研究报告](../../docs/progress/2026-12-02/partial-acquisition.zh.md)

策略拟合用七个来源的 1,882 张图，评价用 18 个来源的 6,217 张图。CoFe 条件与带 ArcNet 白内障样退化的条件各运行一次。主比较在每个来源约每张图 0.6 次加拍，比较两步任务价值和局部细节价值。原参考图用于确定视盘裁剪和眼底视野。

从项目根目录复现，使用本轮已生成的缓存。

```powershell
tools/training_python.cmd tools/train_publication_value_20261201.py
tools/training_python.cmd tools/evaluate_publication_acquisition_20261202.py
tools/training_python.cmd tools/verify_publication_acquisition_20261202.py
python tools/plot_publication_acquisition_20261202.py
```

训练使用 CUDA，绘图使用装有 Matplotlib 和 pandas 的报告环境。需要重建缓存时，先运行 `tools/prepare_publication_cohort_20261201.py`，再运行 `tools/cache_publication_acquisition_20261201.py`。按本仓库惯例，图像、完整缓存、权重与逐图决策保存在本地。

[队列汇总](cohort-summary.json) · [完整训练](training-summary.json) · [检查点选择](selection-summary.json) · [预算与分来源结果](source-budget.csv) · [配对评价](evaluation-summary.json) · [输入绑定](evaluation-binding.json) · [逐图复算记录](verification.json)
