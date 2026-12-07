# 模型资源

[English](README.en.md) | 中文 · 2026 年 12 月 7 日更新

## 当前工作台配置与便携 ONNX 发布包

当前本地工作台（`app/capture_inference.py`）默认加载 8 文件冻结配置 [configs/robust_workbench_20261203/app-models.json](../configs/robust_workbench_20261203/app-models.json)：

- **阶段一采集模型（5 个文件）**：视盘分割器（`locator`）、缺陷分类器（`defects`）、全图质量学生（`quality`）、局部细节动作增益预测器（`actions`）与同眼选图排序器（`ranker`）。
- **阶段二稳健筛查模型（3 个文件）**：`Robust-B0`（`disease`，1,200 次成对退化额外更新，验证选中第 +600 次）、`Robust-ResGlobal-320`（`resglobal`，第 1,000 / 1,000 次更新，$\alpha_{\max}=2.5$）与 `Robust-ResDisc-2.0×`（`resdisc`，第 1,000 / 1,000 次更新，$\alpha_{\max}=2.5$）。
- **冻结阈值与 10% 分流参数**：$\tau_{95}=0.735071$（在 2,046 张多来源验证集上按 95% 特异度标定），支持 `borderline_negative` 与 `gray_zone_uncertainty` 两种专科复核分流策略。

已导出并打包的 CPU ONNX 离线演示包发布在 GitHub Release [`demo-2026-12-06`](https://github.com/henryhuge423/aiml26/releases/tag/demo-2026-12-06)（含 Windows x64、Linux x64、Apple Silicon macOS 与独立 Python 包及 `SHA256SUMS.txt`）。静态回放网页（`site/index.html`）内置预计算结果，无需安装权重即可直接打开。

### 从源码运行本地工作台

在仓库根目录使用 Python 3.11 或 3.12，按 `configs/robust_workbench_20261203/app-models.json` 中记录的路径与 SHA-256 放置 8 个权重文件（加载前自动校验哈希）：

```bash
python -m pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python -m uvicorn app.server:app --host 127.0.0.1 --port 8000
```

打开 `http://127.0.0.1:8000/capture` 即可体验内置样例或上传研究用眼底图，照片与会话记录保留在本机 `runs/capture_app_local/`。

### 构建演示包与研究权重包

- **便携 / 独立 ONNX 演示包（当前 8 文件稳健配置）**：运行 `python tools/package_demo.py`（调用 `tools/export_demo_inference.py`，输出至 `.build/eye-sentinel-slim/`），或用 `python tools/package_portable_demo.py` 构建自带 Python 运行时的跨平台包，见 [tools/demo_bundle/PORTABLE.md](../tools/demo_bundle/PORTABLE.md)。
- **拆分 PyTorch 研究权重包（早期 6 文件工作台＋12 月 2 日稳健模型）**：`python tools/package_model_release.py` 在 `.build/model-release-20261203/` 下生成两个逐文件 SHA-256 校验的 ZIP（分别对应早期 6 文件 [configs/active_capture_20261201/app-models.json](../configs/active_capture_20261201/app-models.json) 与 12 月 2 日[六项审计](../docs/progress/2026-12-02/robust-stage2-audit/robust-audit.zh.md)稳健权重）。

对外分发衍生权重前需核实训练数据来源条款，见 [AIROGS 训练数据条款](https://airogs.grand-challenge.org/data-and-challenge/)与[数据来源说明](../data/README.md)。

## 早期模型准备

项目使用 EfficientNet-B0 疾病分类模型、ResNet-50 比较模型及 EfficientNet-B0 质量学生；质量教师采用作者发布的 FTHNet 实现与权重。`checkpoints/` 保存初始化与教师文件，`third_party/` 保存上游代码，训练后的权重保留在对应 `runs/` 目录。

初始化、教师和训练权重的完整 SHA-256 记录在配置指纹与运行产物中；权重保留在本地，仓库与代码提交包同步实现代码、配置和精选数值汇总。详见[训练手册](../docs/operations/training-runbook.md)、[稳健阶段二手册](../docs/operations/robust-stage2-runbook.md)与[历史记录](../docs/historical/2026-11-09/model-preparation.md)。
