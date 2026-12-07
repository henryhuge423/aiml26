# 文档导航

[English](README.en.md) | 中文 · [项目主页](../README_ZH.md)

Eye Sentinel 研究基层社区青光眼筛查中的主动重拍、320 像素本机离线推理与定向专科复核。12 月 3 日审查说明了三阶段工作流、CPU 实测和模拟的 10% 复核策略。见 [12 月 3 日应用审查与流程图](progress/2026-12-03/README.md)。

## 核心证据报告

- **2026 年 12 月 3 日：** [应用审查、最终方案流程图与便携演示包索引](progress/2026-12-03/README.md)。
- **2026 年 12 月 2 日：** [阶段二成对退化稳健训练、六项对抗审计与 10% 人工复核分流](progress/2026-12-02/robust-stage2-audit/robust-audit.zh.md)、[可认证有界残差与 320px 输入等价性](progress/2026-12-02/certifiable-zero-upload/certifiable-zero-upload.zh.md)、[综合进展总览与机制审计](progress/2026-12-02/progress-overview/progress-overview.zh.md)及[跨来源部分重拍回放](progress/2026-12-02/partial-acquisition.zh.md)（[当天完整索引](progress/2026-12-02/README.md)）。
- **2026 年 12 月 1 日：** [学习下一次拍摄的筛查价值](progress/2026-12-01/task-directed-acquisition/task-acquisition.zh.md)（54 个动作回归头；770 张留出测试连续错误 144 → 108）、[主动采集与交互工作台](progress/2026-12-01/active-capture.zh.md)与[首轮流程与视盘定位](progress/2026-12-01/capture-workflow.zh.md)（[当天索引](progress/2026-12-01/README.md)）。
- **2026 年 11 月 11 日 – 11 月 30 日：** 前期里程碑——[视盘动作分析](progress/2026-11-30/disc-actions.zh.md)、[可行性评估与固定 q 门槛失效](progress/2026-11-29/capture-feasibility.zh.md)、[视盘局部质量与 JustRAIGS](progress/2026-11-22/README.md)、[三种子架构综合分析](progress/2026-11-21/README.md)、[18 组三种子训练完成分析](progress/2026-11-15/completed-experiments/README.md)与[数据扩展审查](progress/2026-11-13/README.md)——均原样保留在[按日期进度索引](progress/README.md)。

| 分类 | 入口 | 内容 |
|---|---|---|
| 进度报告 | [按日期索引](progress/README.md) | 全部中英文 Markdown、PDF、LaTeX、图表与汇总数据（11 月 11 日 – 12 月 3 日）。 |
| 终期审查与流程图 | [12 月 3 日目录](progress/2026-12-03/README.md) | 公共卫生叙事、证据边界、最终方案流程图 PNG/SVG 与正式演示包链接。 |
| 后续工作 | [下一步计划](operations/next-steps.md) | 现场端集成、远端专科复核系统和前瞻性多站点临床验证。 |
| 阶段二与本地判读手册 | [稳健阶段二与分流](operations/robust-stage2-runbook.md) · [有界残差](operations/certifiable-resdisc-runbook.md) · [原生视盘](operations/native-roi-runbook.md) · [多视图](operations/multiview-acquisition-runbook.md) | 复现成对退化稳健阶段二、10% 分流、有界残差训练、320px 等价性验证与跨来源审计。 |
| 主动采集运行手册 | [任务收益采集](operations/task-capture-runbook.md) · [主动采集](operations/active-capture-runbook.md) · [首轮工作台](operations/capture-runbook.md) | 复现动作价值训练、留出测试回放与本地采集工作台。 |
| 演示包打包 | [独立演示包](../tools/demo_bundle/README.md) · [跨平台免安装包](../tools/demo_bundle/PORTABLE.md) | 导出 ONNX/NumPy CPU 推理权重并构建 Win/Mac/Linux 便携压缩包。 |
| 基础训练与核验 | [训练手册](operations/training-runbook.md) · [视盘复算](operations/disc-experiment-runbook.md) · [准备核验](operations/training-readiness.md) · [方法协议](operations/training-protocol-2026-11-09.md) | 数据版本、冻结协议与只读复算脚本。 |
| 代码、配置与运行 | [工具入口](../tools/README.md) · [公共模块](../training/README.md) · [配置索引](../configs/README.md) · [运行目录](../runs/README.md) | 脚本入口、共享模块、冻结配置与已追踪数值汇总。 |
| 实验计划 | [计划索引](superpowers/README.md) | 实施计划与最终执行结果。 |
| 数据研究 | [扩展数据研究](research/data-expansion-2026-11-11.md) | 11 月 11 日来源调研，及 [outline](research/data-expansion/outline.yaml)、[字段定义](research/data-expansion/fields.yaml)。 |
| 历史记录 | [历史索引](historical/README.md) | 早期提案、审计、训练快照及旧版操作文档。 |
| 全仓库目录 | [目录说明](DIRECTORY.md) | 代码、数据、文档、运行结果与交付产物的位置说明。 |

`progress/` 下的目录统一使用 `YYYY-MM-DD`，同一天的主题按小写英文加连字符分组，主报告同时提供 `.zh`/`.en` 版本的 `.md`、`.pdf` 与 `.tex`。历史报告保留原有事实与表述，数据、配置和训练管线路径保持不变。
