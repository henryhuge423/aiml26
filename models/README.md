# 模型资源

[English](README.en.md) | 中文 · 2026 年 12 月 3 日更新

## 工作台与研究权重

`python tools/package_model_release.py` 将两个经过逐文件 SHA-256 验证的 ZIP 和 `SHA256SUMS.txt` 写入 `.build/model-release-20261203/`。

- 工作台包提供冻结配置需要的六个文件，用于本机上传分析。静态样例回放可直接打开网页体验。
- 稳健研究包提供 12 月 2 日实验选用的 Robust B0、ResGlobal-320 和 ResDisc-2.0× 权重及评价配置。完整复现实验还需要数据、清单、回放缓存和较早的对照权重。

将工作台 ZIP 按原路径解压到项目根目录，依照[英文安装说明](README.en.md#run-the-workbench)安装依赖并启动服务。公开发布前需核实训练来源条款对衍生权重的适用范围。[AIROGS 训练数据条款](https://airogs.grand-challenge.org/data-and-challenge/)

## 早期模型准备

项目使用 EfficientNet-B0 疾病分类模型、ResNet50 比较模型及 EfficientNet-B0 质量学生。质量教师采用作者发布的 FTHNet 实现与权重。`checkpoints/` 保存初始化与教师文件，`third_party/` 保存上游代码；训练后的权重位于各自 `runs/` 目录。

此前疾病模型与质量模型已完成 20 轮。本轮 `expanded_20261113` 的四组 EfficientNet-B0 各完成 1,200 次更新，保留验证选中权重和预算结束权重。结果与具体评价集见[最新总览](../docs/progress/2026-11-13/progress-overview.zh.md)和[训练报告](../docs/progress/2026-11-13/training-results/training-results.zh.md)。

初始化、教师和训练权重的完整 SHA256 记录在模型登记、配置指纹与运行产物中。权重保留本地；仓库同步训练实现、配置和精选结果汇总。环境与调用方法见[运行手册](../docs/operations/training-runbook.md)，初始模型与教师准备过程见[历史记录](../docs/historical/2026-11-09/model-preparation.md)。
