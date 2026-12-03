# 主动采集网页与自动实验

[English](active-capture-runbook.en.md) · [研究报告](../progress/2026-12-01/active-capture.zh.md)

**课堂展示：** 直接打开 [site/index.html](../../site/index.html)。三个真实同眼示例、动作收益排序、照片比较和实验数据均可在浏览器运行。`site/` 是完整静态网站目录，复制该目录即可展示或交给静态网站托管。

**上传自己的照片：** 在项目根目录运行 `./tools/serve_capture_app.ps1`，打开 <http://127.0.0.1:8000/capture>。主页为 <http://127.0.0.1:8000>。应用默认允许两次追加拍摄，可选择 0–3 次；所有照片直接获得自动质量、动作和疾病分析，图像观察可选。

网页中，影像选优分用于比较同眼照片，区域条形图表示标准化的局部边缘变化，预计动作增益表示模型预测的局部 SSIM 变化。真实照片对用于示例回放；按动作恢复对应退化的实验结果用于评价收益模型。

本地会话和图片仍存于 `runs/capture_app_local/`。模型配置位于 `configs/active_capture_20261201/app-models.json`，绑定前轮定位、质量与疾病权重，以及本轮动作回归和真实配对校准权重。

复算：

```powershell
tools/training_python.cmd tools/evaluate_active_capture_20261201.py
tools/training_python.cmd tools/evaluate_active_capture_20261201.py --disease
tools/training_python.cmd tools/freeze_active_capture_app_20261201.py
tools/training_python.cmd tools/build_active_website_20261201.py
python tools/verify_active_website_20261201.py
python tools/report_active_capture_20261201.py
```

训练入口为 `tools/train_active_capture_20261201.py` 和 `tools/train_capture_ranker_20261201.py`，输入与结果说明见[运行目录](../../runs/active_capture_20261201/README.md)。动作模型已有输出时要求新运行目录；前轮报告和权重保持原路径。
