# 视盘局部质量与 JustRAIGS 运行记录

[English](README.en.md) | 中文 · [运行目录总览](../README.md)

本轮全部阶段已完成。独立几何验收、排序收益和机制门槛未通过，当前冻结方案不进入疾病重训或独立疾病测试。

| 位置 | 内容 |
|---|---|
| `protocol-binding.json` | [冻结协议](../../configs/disc_quality_20261122/protocol.json)的 SHA-256 与冻结时间。 |
| `baseline_<seed>_val.csv`、`baseline_<seed>_boundary.csv` | 三种子、两架构第 2,400 次更新的验证与开发分数，以及 q_eyeq 与参考元数据。 |
| `locator/run_summary.json` | 517 张定位训练图、20 轮、340 次更新及固定第 20 轮权重的完成记录。 |
| `justraigs_audit.json`、`locator-data-audit.json`、`training-verification.json` | 首轮训练快照对应的标签、训练数据与坐标复核。 |
| `completion/summary.json`、`completion/pipeline_status.json` | 后续完整分析和最终判定，无等待任务。 |
| `completion/disc_features.csv` | 全部 1,540 张区域测量，保留失败行。 |
| `completion/stress_predictions.csv`、`completion/stress_region_metrics.csv` | 729 张合格图的六权重失焦分数与实际锐度剂量。 |
| `completion/ranking_scores.csv`、`completion/ranking_by_seed.csv` | 773 张开发图、六个排序方案的逐图风险及固定名额统计。 |
| `completion/paired_bootstrap_weights.npz` | 所有排序方案共享的 2,000 次关联组重抽样权重。 |
| `completion/matched_cases.json`、`completion/feature_strata.csv` | 26 对实拍估计与 JustRAIGS 征象描述。 |
| `completion/numerical-verification.json` | 分母、名额和主要区间的复算结果。 |

根目录的初始 JustRAIGS 审计只有文件名连接，匹配数为 0；`completion/justraigs_audit.json` 利用既有确认同图证据得到 8 张匹配。两份记录对应不同阶段，保留各自原始事实。

[完整双语报告](../../docs/progress/2026-11-22/README.md) · [只读复算命令](../../docs/operations/disc-experiment-runbook.md)。原始图片、官方标签表、定位掩膜、权重和下载字节块保留在本地，未纳入 Git。
