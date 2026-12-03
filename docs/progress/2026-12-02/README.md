# 2026 年 12 月 2 日：多来源训练与主动采集

[English](README.en.md)

| 主题 | 报告与 PDF |
|---|---|
| **阶段二成对退化稳健训练、六项对抗审计与人工复核分流（最新）** | [中文](robust-stage2-audit/robust-audit.zh.md) · [中文 PDF](robust-stage2-audit/robust-audit.zh.pdf) · [English](robust-stage2-audit/robust-audit.en.md) · [English PDF](robust-stage2-audit/robust-audit.en.pdf)。去掉站不住脚的台式机省算力与云端缩略图筛查申明；干净 17 来源刷新 **AUROC 0.9614 / Sens@95% 81.0% / Brier 0.0786**，6,217 张 CoFe/ArcNet 在 $\tau_{95}$ 少 152/214 错（少 161/276 漏判）；普通 CPU 全量仅 0.10 秒/眼可本地离线运行；**10% 人工眼科复核**（现实 85%/95% 医生）将干净集检出率推至 **92.5%**（漏判砍半），远程仅需同步这 10% 复核原图（省 90%）。 |
| 可认证有界残差判读与 320px 输入等价性 | [中文](certifiable-zero-upload/certifiable-zero-upload.zh.md) · [中文 PDF](certifiable-zero-upload/certifiable-zero-upload.zh.pdf) · [English](certifiable-zero-upload/certifiable-zero-upload.en.md) · [English PDF](certifiable-zero-upload/certifiable-zero-upload.en.pdf)。端到端有界残差 `ResDisc-2.0×` 与 `ResGlobal-320`（$\alpha_{\max}=2.5$）；严格对照证明 AI 筛查在 320px 输入下已追平原生高分视盘裁剪；跨五档临床阈值严格 0 翻转；视野自适应路由将疾病集 95% 特异度灵敏度推至 **80.2%**。[复现手册](../../operations/certifiable-resdisc-runbook.md)。 |
| 综合进展总览、机制审计与 Global Health 叙事评估 | [中文](progress-overview/progress-overview.zh.md) · [中文 PDF](progress-overview/progress-overview.zh.pdf) · [English](progress-overview/progress-overview.en.md) · [English PDF](progress-overview/progress-overview.en.pdf)。六组双语图表、完整术语与数据集速查，整合相机端主动重拍与通信/计算端三成稀疏判读，并给出分层归因审计与创新性/全球健康叙事审查。[专题目录](progress-overview/README.md)。 |
| 共享全图条件更新与稀疏原生信息读取 | [中文](native-resolution-request/native-resolution.zh.md) · [中文 PDF](native-resolution-request/native-resolution.zh.pdf) · [English](native-resolution-request/native-resolution.en.md) · [English PDF](native-resolution-request/native-resolution.en.pdf)。实际追加局部调用约少 70%，新原生包少 72–73%，两种操作点均与各自全量判读逐图零分类差异。[复现手册](../../operations/native-roi-runbook.md)。 |
| 多来源诊断、连续证据融合与动作学习 | [中文](multiview-acquisition/multiview-acquisition.zh.md) · [中文 PDF](multiview-acquisition/multiview-acquisition.zh.pdf) · [English](multiview-acquisition/multiview-acquisition.en.md) · [English PDF](multiview-acquisition/multiview-acquisition.en.pdf)。使用全部 15,480 张疾病训练图，学习保留连续观察及下一次拍摄的诊断价值；18 个来源的等量拍摄评价与独立成对退化主干训练。 |
| 部分重拍改善的跨来源评价 | [中文](partial-acquisition.zh.md) · [中文 PDF](partial-acquisition.zh.pdf) · [English](partial-acquisition.en.md) · [English PDF](partial-acquisition.en.pdf)。6,217 张图、18 个来源，比较即时与两步任务收益。 |

新训练与方法见[运行手册](../../operations/multiview-acquisition-runbook.md)；本日首轮报告保留原有结果。
