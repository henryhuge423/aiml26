# 进度报告

[English](README.en.md) | 中文

| 日期 | 内容与阅读入口 |
|---|---|
| 2026-12-03 | **[研究进度与应用审查、最终流程图与便携演示包](2026-12-03/README.md)** · [中文报告](2026-12-03/project-review.zh.md) · [中文 PDF](2026-12-03/project-review.zh.pdf) · [English PDF](2026-12-03/project-review.en.pdf) · [流程图 PNG](2026-12-03/system-workflow-final.zh.png) / [SVG](2026-12-03/system-workflow-final.zh.svg)。公共卫生背景、证据边界、最终三阶段方案流程图与下一步前瞻验证设计。 |
| 2026-12-02 | **[阶段二成对退化稳健训练、六项对抗审计与人工复核分流](2026-12-02/robust-stage2-audit/robust-audit.zh.md)** · [中文 PDF](2026-12-02/robust-stage2-audit/robust-audit.zh.pdf) · [English PDF](2026-12-02/robust-stage2-audit/robust-audit.en.pdf)。干净 17 来源刷新 **AUROC 0.9614 / Sens@95% 81.0% / Brier 0.0786**，6,217 张 CoFe/ArcNet 在 $\tau_{95}$ 少 152/214 错（少 161/276 漏判）；实测 CPU 全量仅 0.10 秒/眼可本地离线运行；**10% 图像的模拟复核**（假设灵敏度 85%、特异度 95%）将干净集漏诊约减半（最终检出率 **92.5%**），并去掉站不住脚的省算力/缩略图云端 AI 申明。[当天目录](2026-12-02/README.md)。 |
| 2026-12-02 | [可认证有界残差判读与 320px 输入等价性](2026-12-02/certifiable-zero-upload/certifiable-zero-upload.zh.md) · [中文 PDF](2026-12-02/certifiable-zero-upload/certifiable-zero-upload.zh.pdf) · [English PDF](2026-12-02/certifiable-zero-upload/certifiable-zero-upload.en.pdf)。端到端有界残差 `ResDisc-2.0×` 与 `ResGlobal-320`（$\alpha_{\max}=2.5$）；在评价队列中比较 320px 标准输入与原生视盘裁剪；有界残差证书保证满足间隔条件的图像判定不变，五档阈值下实测均无翻转，视野自适应路由将疾病集 95% 特异度灵敏度升至 **80.2%**。[当天目录](2026-12-02/README.md)。 |
| 2026-12-02 | [综合研究进展、机制审计与全球健康叙事评估](2026-12-02/progress-overview/progress-overview.zh.md) · [中文 PDF](2026-12-02/progress-overview/progress-overview.zh.pdf) · [English PDF](2026-12-02/progress-overview/progress-overview.en.pdf)。六组双语图表整合相机端稳健初读/主动重拍与通信/计算端三成稀疏读取，含术语速查、分层机制归因（全幅回退集成 vs 高分原生像素 vs `global_pair` 与 G1020 镜像异常）及创新性与 Global Health 叙事评估。[当天目录](2026-12-02/README.md)。 |
| 2026-12-02 | [三成局部读取复现全量原生判读](2026-12-02/native-resolution-request/native-resolution.zh.md) · [PDF](2026-12-02/native-resolution-request/native-resolution.zh.pdf)。15,480 张训练图；实际 1,866 / 2,090 次局部调用，1,396 / 1,707 个原生包，在 6,217 / 6,965 张图上逐图复现全量分类；追加计算和数据获取分别配置。[当天目录](2026-12-02/README.md)。 |
| 2026-12-02 | [多来源诊断与连续证据融合](2026-12-02/multiview-acquisition/multiview-acquisition.zh.md) · [PDF](2026-12-02/multiview-acquisition/multiview-acquisition.zh.pdf)。15,480 张疾病训练图、三个新证据模型、16 种观察历史、18 个来源的等量拍摄评价与成对退化主干训练。[当天目录](2026-12-02/README.md)。 |
| 2026-12-02 | [部分重拍改善下的跨来源评价](2026-12-02/partial-acquisition.zh.md) · [PDF](2026-12-02/partial-acquisition.zh.pdf)。6,217 张评价图、18 个来源、每种条件 3,735 次等量加拍。两步策略相对局部细节少 51 个及 1 个错误，与即时收益策略表现接近。 |
| 2026-12-01 | [学习下一次拍摄的筛查价值](2026-12-01/task-directed-acquisition/task-acquisition.zh.md) · [PDF](2026-12-01/task-directed-acquisition/task-acquisition.zh.pdf)。54 个动作回归头；773 张开发图、464 次拍摄少 37 个错误；770 张留出测试、462 次拍摄，单动作少 16 个、连续策略少 36 个错误。 |
| 2026-12-01 | [主动采集：从局部质量到动作收益](2026-12-01/active-capture.zh.md) · [PDF](2026-12-01/active-capture.zh.pdf)。六个收益回归目标、真实配对校准、等量拍摄增量 5.82 分、AIROGS 局部退化回放与独立交互网页；自动流程无需专家确认。 |
| 2026-12-01 | [一次重拍、视盘局部质量与完整采集流程](2026-12-01/capture-workflow.zh.md) · [PDF](2026-12-01/capture-workflow.zh.pdf)。两项训练、221/229 合格裁剪、773 张错误排序、78 对实拍及前端/API；局部质量仍无疾病增量，32 项测试和浏览器流程通过。 |
| 2026-11-30 | [视盘细节值得补拍或补传吗？](2026-11-30/disc-actions.zh.md) · [PDF](2026-11-30/disc-actions.zh.pdf)。229 张专家轮廓、773 张疾病开发图和 78 对实拍；等带宽下局部像素保真度提高，整图传输的分类错误更少。 |
| 2026-11-29 | [老师建议的可行性评估：重拍决策与轻量实验](2026-11-29/capture-feasibility.zh.md) · [PDF](2026-11-29/capture-feasibility.zh.pdf)。138 对选图与重拍回放、12 对配准、45 个成本情景及标注可用性核查；建议优先研究重拍价值与停止规则，绝对 q 门槛跨来源失效，简单锐度仍是强基线。 |
| 2026-11-22 | [视盘局部质量与 JustRAIGS：完整实验结果](2026-11-22/disc-experiment-results.zh.md) · [PDF](2026-11-22/disc-experiment-results.zh.pdf)。独立几何验收、1,540 张测量、17,496 次失焦推理、26 对实拍和 78 名额排序全部完成；定位与收益门槛未通过，本轮不进入疾病重训。[首轮训练记录](2026-11-22/disc-experiment-startup.zh.md)。 |
| 2026-11-21 | [实验进度与研究推导](2026-11-21/research-synthesis.zh.md) · [PDF](2026-11-21/research-synthesis.zh.pdf)。补齐两架构三种子，拆分复核名额、模型互补、质量信息及实际阅片；包含下一轮协议和盲法视盘检查材料。 |
| 2026-11-18 | [同眼标定退化训练与复核评估](2026-11-18/calibrated-defocus.zh.md) · [PDF](2026-11-18/calibrated-defocus.zh.pdf)。三个种子、实拍对照及 10% 复核。[漏诊复核与同眼照片分析](2026-11-18/review-failures.zh.md) · [PDF](2026-11-18/review-failures.zh.pdf)。判阴重排、模拟失焦及真实同眼照片。[同协议模型对照](2026-11-18/backbone-comparison.zh.md) · [PDF](2026-11-18/backbone-comparison.zh.pdf)。2,400 次更新、AIROGS 漏诊与等量复核对照。[灰区评估与提案核对](2026-11-18/gray-zone.zh.md) · [PDF](2026-11-18/gray-zone.zh.pdf)。 |
| 2026-11-16 | [提案进度审查与固定灰区演练](2026-11-16/proposal-review.zh.md) · [PDF](2026-11-16/proposal-review.zh.pdf)。约 10% 复核量、同模型对照、ResNet-50 基线及 AIROGS 单来源复算。[质量评分与失焦增强结果](2026-11-16/quality-alignment.zh.md) · [PDF](2026-11-16/quality-alignment.zh.pdf)。 |
| 2026-11-15 | [三种子训练完成分析](2026-11-15/completed-experiments/README.md) · [中文 Markdown](2026-11-15/completed-experiments/completed-results.zh.md) · [PDF](2026-11-15/completed-experiments/completed-results.zh.pdf)。18 组训练与评价、十组双语图表、来源采样与退化次数、漏诊误报及质量复核；[当天完整目录](2026-11-15/README.md)。 |
| 2026-11-13 | [新数据集与退化实验：统一入口](2026-11-13/README.md) · [总览 Markdown](2026-11-13/progress-overview.zh.md) · [PDF](2026-11-13/progress-overview.zh.pdf)。数据审查、训练结果和统计分析作为一个整体归档。 |
| 2026-11-12 | [模型训练进展](2026-11-12/训练进展报告.md) · [中文 PDF](2026-11-12/training-progress.zh.pdf) · [English](2026-11-12/training-progress.en.md) · [English PDF](2026-11-12/training-progress.en.pdf)。两套疾病模型、两套质量模型及七张训练图表。 |
| 2026-11-11 | [项目完整进展：中文 PDF](2026-11-11/eye_sentinel_full_progress_20261111.pdf) · [English PDF](2026-11-11/eye_sentinel_full_progress_20261111_en.pdf) · [早期中文简报](2026-11-11/eye_sentinel_progress_20261111.pdf)。 |

新报告按日期集中存放，中英文 Markdown、PDF、LaTeX 和图表同主题归档。11 月 11 日与 12 日报告保留原有内容；11 月 12 日目录名统一为日期格式。
