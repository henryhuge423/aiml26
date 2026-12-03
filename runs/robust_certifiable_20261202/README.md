# 阶段二成对退化稳健有界残差训练与五项对抗审计记录（2026-12-02）

[English](README.en.md)

本目录保存 `Robust-ResGlobal-320` 与 `Robust-ResDisc-2.0×`（均完成 1,000 步成对解析光学退化微调、均选中第 1,000 步）的验证曲线及五项严格对抗审计汇总。权重文件（`*.pt`）保留在本地。

- [resglobal/training-summary.json](resglobal/training-summary.json) · [resglobal/validation-curve.json](resglobal/validation-curve.json)
- [resdisc/training-summary.json](resdisc/training-summary.json) · [resdisc/validation-curve.json](resdisc/validation-curve.json)
- [five-benchmark-audit.json](five-benchmark-audit.json)：干净 8,454 图、CoFe 6,217 图、ArcNet 6,217 图、138 对真实同眼照及 CPU/GPU 延迟的完整审计记录。
- [human-review-triage-summary.json](human-review-triage-summary.json)：5% / 10% / 15% 人工眼科医生复核分流评估（含理想与现实 85%/95% 阅片者及配对 95% 区间）。

完整双语报告见 [docs/progress/2026-12-02/robust-stage2-audit/](../../docs/progress/2026-12-02/robust-stage2-audit/README.md)。
