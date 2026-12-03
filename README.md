# Eye Sentinel

[English](README.en.md) | 中文

Eye Sentinel 研究如何结合视盘局部质量、拍摄动作的预计收益和青光眼分类模型，完成主动采集与筛查。系统从当前图像预测下一次拍摄应调整什么，比较重拍前后的信息变化，并在相同采集或复核资源下评价质量改善、分类错误与漏判。

## 体验与复现

- [下载精简演示包](https://github.com/henryhuge423/aiml26/releases/tag/demo-2026-12-03)，提供 Windows、Apple Silicon macOS 和 Linux 的免安装包，以及更小的 Python 版 ZIP。
- [同眼照片交互回放](site/index.html)，默认英文，可切换中文。
- [独立演示包](tools/demo_bundle/README.md)，在装有 ONNX 的训练环境中运行 `python tools/package_demo.py`，把网页、CPU 推理后端、导出的模型和四组合成案例打成一个 ZIP。
- [免安装演示包](tools/demo_bundle/PORTABLE.md)包含 Python 和 CPU 依赖，按 Windows x64、macOS Apple Silicon 或 Linux x64 选择对应版本。
- [独立研究权重与复现说明](models/README.md)。
- [12 月 3 日研究进度与应用审查](docs/progress/2026-12-03/project-review.zh.md)，包含公共卫生背景、已有证据及下一步验证。

## 当前进度 · 2026 年 12 月 2 日

**最新进展（阶段二成对退化稳健训练、六项对抗审计与 10% 人工眼科复核分流）**：在 15,480 张训练图上完成 `Robust-ResGlobal-320` 与 `Robust-ResDisc-2.0×`（各 1,000 步成对解析光学退化＋实时冻结 $z_0$＋残差校准正则，仅需 320px 标准输入、无需高分视盘精裁剪）。干净 17 来源疾病评价（6,965 张）刷新全库新高——AUROC **0.9614**、95% 特异度灵敏度 **81.0%**、Brier **0.0786**、0.5 错误 **716**（−178 错）；6,217 张 CoFe 光学退化与未见 ArcNet 混浊首拍在临床 $\tau_{95}$ 分别少 **152 / 214 错**、少 **161 / 276 漏判**。同时明确去掉站不住脚的“台式机省 ResNet-50 算力”与“云端传缩略图跑 AI”申明：实测无 GPU 普通 CPU 全量推理仅 **0.10 秒/眼**，诊所应 100% 本地离线运行 AI，再把稀缺的 **10% 人工眼科医生复核名额** 集中到边界病例（现实 85%/95% 医生下，判阴边界优先将干净集漏诊砍半、最终检出率推至 **92.5%**，CoFe/ArcNet 分别升至 **83.0% / 68.7%**，远程仅需同步这 10% 复核病例的高清原图、省 90% 同步量）。见[六项对抗审计与人工复核双语报告](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.zh.md)（[中文 PDF](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.zh.pdf) · [English PDF](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.en.pdf)）、[320px 等价性与有界证书专题](docs/progress/2026-12-02/certifiable-zero-upload/certifiable-zero-upload.zh.md)与[综合进展总览](docs/progress/2026-12-02/progress-overview/progress-overview.zh.md)。

## 当前进度 · 2026 年 12 月 1 日

已完成面向筛查任务的动作收益训练：六组合、三个种子，共 54 个回归头。773 张 AIROGS 开发图、相同 464 次追加拍摄下，总错误由局部细节策略的 164 降到 127。770 张此前留出的 AIROGS 测试图、相同 462 次拍摄下，单动作任务策略错误 136（细节策略 152）；连续任务策略错误 108（细节策略 144）。研究主线是学习下一次拍摄怎样改善判断，并用有限拍摄资源主动获取信息。见[新双语报告](docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.zh.md)（[中文 PDF](docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.zh.pdf) · [English PDF](docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.en.pdf)）与[运行说明](docs/operations/task-capture-runbook.md)。

已训练局部细节与三种拍摄动作的收益模型，并完成独立网页与自动采集工作台。1,236 个留出合成情景、相同 742 次调整下，收益策略比按缺陷类型选动作多恢复 5.82 分细节；773 张 AIROGS 局部退化回放、相同 464 次调整下，总错误由 222 降至 164。真实配对校准选图为 Real Fundus 60/60、HRF 17/18。35 项相关测试与网页流程通过。见[主动采集报告](docs/progress/2026-12-01/active-capture.zh.md)（[中文 PDF](docs/progress/2026-12-01/active-capture.zh.pdf) · [English PDF](docs/progress/2026-12-01/active-capture.en.pdf)）与[运行说明](docs/operations/active-capture-runbook.md)。[首轮流程与定位报告](docs/progress/2026-12-01/capture-workflow.zh.md)保留。

直接打开 [site/index.html](site/index.html) 可体验完整交互演示。项目根目录执行 `./tools/serve_capture_app.ps1` 后，主页为 <http://127.0.0.1:8000>，上传入口为 <http://127.0.0.1:8000/capture>。流程自动运行，图像观察可选，追加拍摄预算可选择 0–3 次。

## 当前进度 · 2026 年 11 月 22 日

视盘局部质量与 JustRAIGS 本轮实验已全部完成：517 张训练图完成定位器训练，229 张独立几何验收未通过；1,540 张测量、17,496 次失焦变体推理、26 对真实照片及 78 名额排序已分析。视盘指标平均少捕获 1 张历史漏判，95% 区间 −3 至 +1.67；JustRAIGS 可靠匹配 8 张，主要征象缺少明确缺如对照。本轮不进入疾病重训或独立疾病测试，25 项测试与数值复核通过。[完整实验结果](docs/progress/2026-11-22/disc-experiment-results.zh.md) · [中文 PDF](docs/progress/2026-11-22/disc-experiment-results.zh.pdf) · [English PDF](docs/progress/2026-11-22/disc-experiment-results.en.pdf) · [首轮训练记录](docs/progress/2026-11-22/disc-experiment-startup.zh.md)。

## 当前进度 · 2026 年 11 月 21 日

已补齐两个 ResNet-50 种子，两架构各完成三个同协议种子。在 773 张 AIROGS 开发图、每组 78 张复核下，E 不确定性、E 判阴优先、双模型判阴优先的平均剩余漏诊为 27.3、12.7、7.3 张。报告区分名额分配与第二模型增量，并呈现误报和阅片替换后的结果。[研究分析](docs/progress/2026-11-21/research-synthesis.zh.md) · [中文 PDF](docs/progress/2026-11-21/research-synthesis.zh.pdf) · [English PDF](docs/progress/2026-11-21/research-synthesis.en.pdf)。已准备 78 张盲法视盘检查图；预留测试尚未推理。

联合分类加不确定性使平均漏诊从 27.3 降至 15.7，误报从 12.3 降至 7.7，为下一轮独立评价的优先候选。

## 当前进度 · 2026 年 11 月 18 日

同协议 ResNet-50 已完成 2,400 次更新。两套架构在相同开发照片、同来源验证校准和等量复核下的漏诊、误报及配对区间见[同协议模型对照](docs/progress/2026-11-18/backbone-comparison.zh.md)（[中文 PDF](docs/progress/2026-11-18/backbone-comparison.zh.pdf) · [English PDF](docs/progress/2026-11-18/backbone-comparison.en.pdf)）。

在约 10% 的等量复核下，加入全图质量分数后，同一个疾病模型在合并开发集少漏诊 3 张，在单独校准的 AIROGS 开发集多漏诊 3 张。已完成灰区可视化、工作量比较和测试清单审计。两个候选阈值已拟合，独立测试等待确定主要评价队列。见[灰区评估与提案核对](docs/progress/2026-11-18/gray-zone.zh.md)（[中文 PDF](docs/progress/2026-11-18/gray-zone.zh.pdf) · [English PDF](docs/progress/2026-11-18/gray-zone.en.pdf)）。

## 三种子训练 · 2026 年 11 月 15 日

六方案、三个共同随机种子的 18 组训练及开发评价已完成，每组训练 2,400 次参数更新。扩展数据在三个种子中均改善 LAG 和 KEH；恢复原来源采样比例小幅改善 AIROGS，ODIR 的变化与训练阶段有关。退化增强的主要收益出现在合成失焦。18 个选中模型上，加入质量分数在复核相同 411 张图时增减 −4 至 +4 个错误；真实低质量训练图有 72 张阳性、3 张阴性。

训练结果见[三种子训练完成分析](docs/progress/2026-11-15/completed-experiments/README.md)（[中文 PDF](docs/progress/2026-11-15/completed-experiments/completed-results.zh.pdf) · [English PDF](docs/progress/2026-11-15/completed-experiments/completed-results.en.pdf)），包含十组双语图表、选中权重与第 2,400 次更新的比较。完成状态见 [pipeline/status.json](runs/followup_20261115/pipeline/status.json)，当天材料见[进度目录](docs/progress/2026-11-15/README.md)。

## 前一轮实验：2026 年 11 月 13 日

本轮完成公开数据审查、关联分组、训练划分及四组 EfficientNet-B0 实验。新增池含 9,070 张图像；联合清单含 15,480 张训练图像、2,046 张模型验证图像和 2,053 张规则开发图像。四组均完成 1,200 次优化更新，比较原数据、扩展数据及 30%／50% 混合退化。

在同一规则开发集、第 1,200 次更新权重下，扩展数据使 KEH 的 [AUROC](docs/progress/2026-11-13/progress-overview.zh.md#已观察到的结果) 从 0.6627 提高到 0.9333，LAG 从 0.9465 提高到 0.9890；AIROGS 和 ODIR 的表现下降。50% 退化改善合成失焦的排序并减少误报，同时增加阈值 0.5 下的漏诊。12 张真实低质量开发正例的检出由 7/12 提高到 12/12，三个扩展组的检出数一致。

下一轮重点为原来源采样量、模型选择规则和真实低质量阴性病例；分类阈值、人工复核规则与最终测试尚待完成。此前两套疾病模型、原质量模型及 EyeQ 质量模型均完成 20 轮，见 11 月 12 日历史报告。

完整结果、样本背景和下一步安排见[中英文进度总览](docs/progress/2026-11-13/README.md)（[中文 PDF](docs/progress/2026-11-13/progress-overview.zh.pdf) · [English PDF](docs/progress/2026-11-13/progress-overview.en.pdf)）。当天的数据审查、训练报告与统计分析已集中在同一日期目录。

## 文档与运行入口

- [文档导航](docs/README.md)：当前操作文档、研究材料和历史记录。
- [进度报告索引](docs/progress/README.md)：按日期阅读中英文报告、PDF 和图表。
- [当前运行手册](docs/operations/training-runbook.md)与[下一步清单](docs/operations/next-steps.md)。
- [工具入口](tools/README.md)、[公共模块](training/README.md)与[配置目录](configs/README.md)。
- [运行结果目录](runs/README.md)与[视盘实验只读复算](docs/operations/disc-experiment-runbook.md)。
- [项目提案](proposal-1106.pdf)与[完整目录说明](docs/DIRECTORY.md)。

## 数据与代码

原疾病数据来自 AIROGS-Light、ODIR-5K 和 Kaggle Eye Diseases。新增池保留 LAG、GRAPE、KEH、BEH、PAPILA、FIVES、MSHF、Fundus-AVSeg、LES-AV、HRF、CRFO、Chákṣu 和 3 张 AIROGS 原始转诊阳性图的标签及分组。质量模型使用 FIQS 和 EyeQ。来源标签定义、视野类型和确认的图像关联在数据清单中分别记录。

`configs/` 和 `training/` 存放配置与训练实现，`tools/` 和 `tests/` 存放处理工具及自动化检查。`data/` 保存数据清单与审计，`models/` 和 `runs/` 保存本地权重与运行结果。仓库同步代码、文档、图表及选定的结果汇总；原始数据、权重和完整日志保留在本地。

[数据工作区说明](data/README.md) · [联合数据版本](data/prepared/expanded_20261113/README.md) · [新增数据池](data/prepared/expansion_20261113/README.md)
