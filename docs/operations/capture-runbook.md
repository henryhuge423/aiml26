# 眼底采集应用

[English](capture-runbook.en.md) · [本轮结果](../progress/2026-12-01/capture-workflow.zh.md)

在项目根目录执行：

```powershell
tools/training_python.cmd -m pip install -r app/requirements.txt
./tools/serve_capture_app.ps1
```

浏览器打开 <http://127.0.0.1:8000>。默认在 CPU 上推理，首次请求加载权重。更换端口可执行 `./tools/serve_capture_app.ps1 -Port 8001`。

填写受检者编号、眼别、设备与操作者，上传首拍。根据提示核对取景、对焦、曝光和遮挡；最多上传一次同眼重拍，并记录实际采取的动作。点击照片下方的“查看原图”可以检查原始分辨率。分别确认整个视盘、上方盘缘、下方盘缘和视杯边界是否可判。全部为“可以”后展示保留照片的疾病模型判阳或判阴；不确定或不能判断时可结束采集并提交人工评估。重拍更差时保留首拍，导出的 JSON 同时保留两张照片的测量与动作记录。

四项确认是操作者观察，不是专家参考诊断。合成退化模型仅提供提示；跨设备的统一 q 门槛未验证，因此没有启用。疾病判阳门槛 0.599103 来自 767 张 AIROGS-light-v2 验证图的阴性分数第 95 百分位，模型分数不表示目标人群患病概率。该应用用于研究演示。

本地记录保存在 `runs/capture_app_local/sessions.sqlite3`，无损 PNG 保存在同一目录。刷新后恢复当前浏览器的记录，“新建记录”建立另一只眼或另一位受检者的采集。新建不会删除历史记录。

`configs/capture_20261201/app-models.json` 绑定四项本地权重及 SHA-256。疾病模型使用 seed 20261115、第 2,400 次更新；整图 q 使用 formal_v3 验证选中的 best；视盘分割使用本轮第 29 轮；退化识别使用本轮梯度提升分类器。复制应用到另一台机器时须同时复制这些本地权重，仓库不存放权重与受检照片。

复算入口：

```powershell
tools/training_python.cmd tools/analyze_capture_20261201.py
tools/training_python.cmd tools/analyze_capture_readers_20261201.py
tools/training_python.cmd tools/verify_capture_inference_20261201.py
tools/training_python.cmd -m pytest tests/test_capture_workflow.py tests/test_retake_policy.py tests/test_disc_quality_20261122.py -q
python tools/verify_capture_browser_20261201.py
python tools/report_capture_20261201.py
```

浏览器验证需要默认 Python 中的 Playwright 与 Chromium。该验证中的四项全 Y 是流程测试输入，不写入盲评评分表，也不作为研究结果。盲评脚本读取既有两份 156 张评分表，空白保持缺失；当前专家评分仍未收到。

新训练需使用新的输出目录，修改新协议的 `run_dir` 后运行 `tools/train_capture_models_20261201.py`。既有输出不会被覆盖。训练时冻结的三个源文件保存在运行目录的 `training-sources/`，其中 `capture_quality.py` 是后续选图规则修改前的版本；特征提取函数未变。完整训练输入与源文件哈希见 `protocol-binding.json`。
