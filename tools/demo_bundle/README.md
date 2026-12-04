# Eye Sentinel demo

## Run the demo

1. Extract the ZIP to a folder you can write to. Install Python 3.11 or 3.12 if needed.
2. On Windows, double-click `Start Demo.cmd`. On macOS with Apple Silicon or Linux x64, run `python3.11 start_demo.py` or `python3.12 start_demo.py` from the extracted folder.
3. The browser opens at [127.0.0.1:8765](http://127.0.0.1:8765/). Pick a synthetic case on the home page, open the workbench, choose the 10% specialist triage rule, and enter a participant code such as `DEMO-01`. Upload both photos of the case in the same session, inspect the field-adaptive robust Stage-2 screening score and triage disposition, and export either the specialist review packet or full session JSON.

On first launch the script creates a private Python environment in `.venv` and downloads dependencies. The bundled ONNX checkpoints run locally on CPU. After setup, the workbench and its assets run completely offline. Keep the terminal open while using the demo. Press Ctrl+C to stop it. You can set a different port with `--port`.

The ZIP includes the English-first website with a Chinese language switch, its local backend, and eight frozen inference files (optic-disc locator, defect classifier, quality model, six action-gain heads, same-eye ranker, paired-degradation Robust EfficientNet-B0, `Robust-ResGlobal-320`, and `Robust-ResDisc-2.0x`) with validation-calibrated 10% specialist triage cutoffs (`tau95 = 0.735`). The four synthetic cases cover blur corrected by refocusing, underexposure, an obstructed view, and blur that persists after a retake. The illustrations are for demonstration and the resulting model scores are experimental. Uploaded photos and session records stay on your computer under `runs/capture_app_local/`.

For a portable release with the Python runtime included, follow `START-HERE.md` in that archive.

## 中文

解压到有写入权限的目录，使用 Python 3.11 或 3.12。Windows 双击 `Start Demo.cmd`，macOS Apple Silicon 或 Linux x64 在解压目录运行 `python3.11 start_demo.py` 或 `python3.12 start_demo.py`。首次启动需要联网安装依赖，之后可完全离线运行。在工作台选择 10% 人工复核策略并填写示例编号 `DEMO-01`，上传首页同眼合成样例即可体验主动重拍建议、视野自适应稳健阶段二判读（`Robust-ResGlobal-320` / `Robust-ResDisc-2.0×`）、10% 人工复核分流与复核任务包 / 完整记录 JSON 导出。网页右上角可一键切换中文。
