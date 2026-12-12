# Eye Sentinel

[GlauCoDoc 正式报告与提交清单](docs/final-report/README.md)

[English](README.md) | 中文

**第 11 组：** Xinhao Jin · Zihan Fan · Jax Jian · Barzin Badiee

Eye Sentinel 是面向资源受限基层诊所和社区外展点的青光眼筛查研究原型。世界卫生组织估计，全球约有 770 万人因青光眼出现远距离视力受损或失明。一项眼科人力研究估算，2023 年全球平均每百万人约有 34 名眼科医生。本项目研究如何在首张眼底照片失焦、曝光不足或受遮挡时利用有限的重拍机会。见 [WHO 事实清单](https://www.who.int/news-room/fact-sheets/detail/blindness-and-visual-impairment)和 [2023 年眼科人力估算](https://doi.org/10.1016/j.ajoint.2026.100260)。

工作流涉及三项决策。

1. **拍摄现场** · 决定停止拍摄，还是调整对焦、曝光或取景后重拍。研究策略在回放中预测筛查收益，工作台按预计图像细节改善推荐动作。
2. **诊所本机** · 用 320 像素输入离线运行筛查模型。模型用成对的清晰图和退化图训练以提高稳健性，并按相机视野选择第二阶段模型。完整推理在测试 CPU 上平均每张图约 0.10 秒。
3. **专科复核** · 优先复核边界结果，持续不可判读的图像进入进一步评估。研究模拟了 10% 的复核名额。工作台可在本机导出复核任务包，远程图像传输仍在规划中。

## 最终方案全流程图

![Eye Sentinel 最终三阶段方案流程图](docs/progress/2026-12-03/system-workflow-final.zh.svg)

*英文矢量流程图：[system-workflow-final.en.svg](docs/progress/2026-12-03/system-workflow-final.en.svg) · 高清 PNG 归档于 [2026-12-03](docs/progress/2026-12-03/README.md)。*

**经多轮实验收口的关键架构决策：**
- **固定三阶段顺序：** 16/35 状态“重拍＋二次判读”联合规划未稳定胜过固定顺序；先完成采集重拍，再由本机运行全量稳健判读。
- **保留同眼最佳单张：** 多视图历史融合未见稳定增益；实拍选图校准在 Real Fundus 达到 60/60、HRF 达到 17/18。
- **本机 320 像素离线推理** · 在疾病评价集的 2,453 张高分辨率全幅图上，320 像素全图与原生视盘裁剪模型在阈值 0.5 下各有 321 个错误。有界残差方法还能判定哪些图像在追加第二阶段推理后会保留原有二元分类。
- **定向专科复核** · 在 Real Fundus 上标定的固定整图质量门槛拒绝了 HRF 的全部 18 张参考好图。在模拟复核中，优先复核接近阈值的阴性结果可减少漏判，优先复核阈值两侧的不确定结果可兼顾灵敏度和特异度。

## 核心实验证据汇总

| 模块 | 评价队列与协议 | 核心实证结果 | 详细报告 |
|---|---|---|---|
| **任务驱动主动重拍** | 770 张留出 AIROGS 测试图，每策略相同 462 次模拟加拍 | 连续任务收益策略相对细节优先策略将总错误从 **144 降至 108**（青光眼漏判 **127 → 83**；单动作 **152 → 136**）。 | [任务驱动主动采集](docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.zh.md) |
| **跨来源部分重拍** | 18 来源 6,217 张图，每条件相同 3,735 次模拟加拍 | CoFe 光学退化下，两步任务收益比局部细节少 **51 个错误**（支持 1×–4× 漏判权重调节）；叠加持续 ArcNet 白内障混浊后差距收窄至 **1 个错误**。 | [跨来源部分改善回放](docs/progress/2026-12-02/partial-acquisition.zh.md) |
| **本机离线稳健判读** | 15,480 张训练图；6,965 张 17 来源干净图；6,217 张 CoFe / ArcNet 退化图 | 干净 17 来源：**AUROC 0.9614**、扫阈值 95% 特异度灵敏度 **81.0%**、**Brier 0.0786**（冻结研究阈值 $\tau_{95}=0.735$ 实测 **84.8%** 灵敏 / **93.3%** 特异）。在 $\tau_{95}$ 下，相比冻结的 B0 基线，在 6,217 张 CoFe / ArcNet 退化图上分别少 **152 / 214 个错误**、少 **161 / 276 个漏判**（剔除镜像 5,213 张 AUROC 达 **0.9098 / 0.8572**）。 | [六项对抗审计报告](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.zh.md) |
| **10% 人工复核分流** | 6,965 张干净图（复核 697 张）与 5,213 张剔除镜像 CoFe / ArcNet（复核 522 张），模拟阅片者（灵敏度 85%，特异度 95%） | **判阴边界优先**将清晰图评价集的漏判约减半（最终检出率 **84.8% → 92.5%**，特异度 92.8%），CoFe / ArcNet 检出率升至 **83.0% / 68.7%**；**灰区不确定度**达 **88.0% 灵敏 / 95.8% 特异**。 | [10% 人工复核评估](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.zh.md) |

**适用范围与研究边界：**
- 本地工作台（`app/`）与已发布的跨平台离线 CPU 演示包现已完整合入：主动重拍引导、12 月 2 日成对退化稳健视野自适应阶段二分类器（`Robust-B0` + `Robust-ResGlobal-320` / `Robust-ResDisc-2.0×`，冻结阈值 $\tau_{95}=0.735$）、10% 人工眼科复核分流（支持判阴边界优先与灰区不确定度切换）以及本地 JSON 复核任务包导出；独立训练的 54 头任务收益模型用于回顾性策略对比，工作台实时动作提示采用局部细节收益模型。
- 动作重拍回放基于可控与光学退化模拟。在真实同眼对的 $\tau_{95}$ 阈值下，18 对 HRF 稳健训练前后均有 6 对判定翻转（0.5 阈值下翻转率由 22.2% 降至 11.1%）；120 对 Real Fundus 上稳健模型有 6 对翻转，B0 为 2 对。
- 远端医生阅片端与回传状态同步（网络层封装）及新站点连续入组前瞻临床验证为下一阶段建设目标（见 [12 月 3 日应用审查](docs/progress/2026-12-03/project-review.zh.md) 与 [下一步计划](docs/operations/next-steps.md)）。

## 体验原型（正式演示包）

前往 [**GitHub Release**](https://github.com/henryhuge423/aiml26/releases/tag/demo-2026-12-06) 下载离线演示包。启动后打开适配常见桌面窗口的四步工作台，从 10 个真实眼底样例中选择，或打开正常字号的样例弹窗。其中四组提供第二张同眼照片供重拍比较。界面默认英文，右上角可切换中文。Release 同时提供 original-style 演示原版和带平滑光标的最新动画版。

| 安装包 | 大小 | 启动方式 | 验证状态 |
|---|---:|---|---|
| `eye-sentinel-demo-windows-x64.zip` | 约 316 MB | 解压后双击 `Start Demo.cmd` | 已在 Windows x64 实测本机第二阶段推理及复核任务包导出 |
| `eye-sentinel-demo-linux-x64.tar.gz` | 约 363 MB | 解压后运行 `./start-demo.sh` | 基于核验 Linux x64 运行时与依赖轮子打包 |
| `eye-sentinel-demo-macos-arm64.tar.gz` | 约 357 MB | Apple Silicon（macOS 14+）解压后打开 `Start Demo.command` | 架构与打包检查通过；待真机复测 |
| `eye-sentinel-demo.zip` | 约 231 MB | 解压后（需 Python 3.11 / 3.12）运行 `Start Demo.cmd` 或 `start_demo.py` | 含 ONNX 权重的独立 Python 版 |

下载后可使用 Release 附带的 `SHA256SUMS.txt` 核对校验和。

- **免安装静态回放：** 在浏览器中打开仓库本地副本里的 [site/index.html](site/index.html)，回放三组真实同眼照片，查看视盘定位并比较重拍前后的图像。界面可切换中英文。
- **从源码本地运行：** 项目根目录执行 `./tools/serve_capture_app.ps1`（主页 `http://127.0.0.1:8000`，工作台 `http://127.0.0.1:8000/capture`）；打包说明见 [tools/demo_bundle/README.md](tools/demo_bundle/README.md) 与 [tools/demo_bundle/PORTABLE.md](tools/demo_bundle/PORTABLE.md)。
- **研究权重与复现：** 见 [models/README.md](models/README.md)。

## 报告与文档导航

全部主要报告均提供中英文 Markdown、LaTeX 源码与编译 PDF。

| 日期 | 阶段成果 | 阅读入口 |
|---|---|---|
| **2026-12-03** | **研究进度与应用审查、最终流程图与便携演示包** | [当天目录](docs/progress/2026-12-03/README.md) · [中文报告](docs/progress/2026-12-03/project-review.zh.md) · [中文 PDF](docs/progress/2026-12-03/project-review.zh.pdf) · [English PDF](docs/progress/2026-12-03/project-review.en.pdf) |
| **2026-12-02** | **阶段二成对退化稳健训练、六项对抗审计与 10% 人工复核分流** | [当天目录](docs/progress/2026-12-02/README.md) · [审计报告](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.zh.md) · [中文 PDF](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.zh.pdf) · [English PDF](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.en.pdf) |
| **2026-12-02** | **可认证有界残差与 320px 输入等价性、综合进展总览** | [等价性专题](docs/progress/2026-12-02/certifiable-zero-upload/certifiable-zero-upload.zh.md) · [中文 PDF](docs/progress/2026-12-02/certifiable-zero-upload/certifiable-zero-upload.zh.pdf) · [综合进展总览](docs/progress/2026-12-02/progress-overview/progress-overview.zh.md) |
| **2026-12-01** | **面向筛查任务的动作价值学习与本地采集工作台** | [任务主动采集](docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.zh.md) · [主动采集与网页](docs/progress/2026-12-01/active-capture.zh.md) · [当天目录](docs/progress/2026-12-01/README.md) |
| **2026-11-11 – 11-30** | **前期实验档案（数据扩展、三种子对照、视盘质量阴性结果）** | [按日期查看全部进度报告](docs/progress/README.md) |

**主要索引：**
- [AI Agent 与评审交接指南](HANDOFF.md) · [Python 完整依赖](requirements.txt) · [稳健阶段二运行手册](docs/operations/robust-stage2-runbook.md)
- [文档总导航](docs/README.md) · [进度报告总索引](docs/progress/README.md) · [下一步与前瞻验证计划](docs/operations/next-steps.md)
- [完整目录说明](docs/DIRECTORY.md) · [工具入口](tools/README.md) · [公共模块](training/README.md) · [配置索引](configs/README.md) · [运行结果目录](runs/README.md)
- 第 11 组期末演示：[含最新动图的 PowerPoint](docs/presentation/Group11_eye_finalpresentation.pptx) · [PDF](docs/presentation/Group11_eye_finalpresentation.pdf) · [最终提交与版本说明](docs/presentation/README.md)
- 代码提交：[Group11_eye_code.zip](Group11_eye_code.zip) · [SHA-256 校验值](Group11_eye_code.zip.sha256)。可选启动脚本以文本源码保存；使用说明见包内 `START_HERE.txt`。
- [早期项目提案（11 月 6 日）](docs/historical/2026-11-06/proposal-1106.pdf)

## 数据与仓库范围

第二阶段模型使用 15,480 张训练图像和 2,046 张验证图像。按文件和像素匹配建立的关联组在训练、验证和评价之间无重叠。疾病评价集包含 17 个来源的 6,965 张图像，扩展评价集包含 18 个来源的 6,217 张图像。两集有重叠，合计 8,454 张不同原图。扩展评价集中的 1,004 张第三方 G1020 镜像图另行分析。见[数据准备说明](data/prepared/expanded_20261113/README.md)和[第二阶段模型审计](docs/progress/2026-12-02/robust-stage2-audit/robust-audit.zh.md)。

`app/` 与 `site/` 存放本地采集工作台与静态演示网页；`configs/`、`training/`、`tools/` 与 `tests/` 存放冻结配置、训练实现、打包脚本与自动化检查；`docs/` 保存中英文报告、PDF、LaTeX 与图表。原始图像数据、模型权重和完整运行日志保留在本地，GitHub 同步代码、文档、图表和核验后的结果汇总。

[数据工作区说明](data/README.md) · [联合数据版本](data/prepared/expanded_20261113/README.md) · [新增数据池](data/prepared/expansion_20261113/README.md)
