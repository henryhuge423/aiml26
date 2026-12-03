# 多来源诊断与连续证据融合

[English](README.en.md) · [双语研究报告](../../docs/progress/2026-12-02/README.md)

全部 15,480 张疾病训练图训练新的证据模型；1,882 张原验证图的两个退化条件训练动作价值。每个情景保留 16 种观察历史，动作回归目标来自三折关联组交叉拟合。三个证据种子共享内部选择的第 400 次更新，评价使用原有 6,217 张图、18 个来源。

[运行手册](../../docs/operations/multiview-acquisition-runbook.md)说明启动、复算和恢复；[训练结果](training-summary.json)、[等量拍摄结果](evaluation-summary.json)、[分来源预算](source-budget.csv)、[数据角色](dataset-roles.csv)与[逐图复算](verification.json)保存证据。

特征、原图和模型权重留在本地，历史输出路径保留。成对退化主干在 `../robust_backbone_20261202/` 另行训练。
