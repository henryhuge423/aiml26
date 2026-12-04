# Eye Sentinel demo

## Run the demo

1. Extract the ZIP to a folder you can write to. Install Python 3.11 or 3.12 if needed.
2. On Windows, double-click `Start Demo.cmd`. On macOS with Apple Silicon or Linux x64, run `python3.11 start_demo.py` or `python3.12 start_demo.py` from the extracted folder.
3. The browser opens the [workbench](http://127.0.0.1:8765/capture). Choose a triage rule and click any of the ten real retinal samples to run the local backend. For a case with two photographs, click **Analyze second photo** to compare same-eye captures. Finish the session and export a review packet or the full JSON record.

On first launch the script creates a private Python environment in `.venv` and downloads dependencies. The bundled ONNX checkpoints run locally on CPU. After setup, the workbench and its assets run completely offline. Keep the terminal open while using the demo. Press Ctrl+C to stop it. You can set a different port with `--port`.

The samples cover retake guidance, full-field and fallback screening, routine follow-up, referral, specialist review, and ungradable images. The four pairs contain existing same-eye photographs, with the second image used to demonstrate the retake workflow. The ZIP includes the bilingual interface, local backend, and frozen ONNX inference files. Uploaded photos and sessions stay on your computer under `runs/capture_app_local/`.

For a portable release with the Python runtime included, follow `START-HERE.md` in that archive.

## 中文

解压到有写入权限的目录，使用 Python 3.11 或 3.12。Windows 双击 `Start Demo.cmd`，macOS Apple Silicon 或 Linux x64 在解压目录运行 `python3.11 start_demo.py` 或 `python3.12 start_demo.py`。首次启动需要联网安装依赖，之后可完全离线运行。启动后直接打开工作台，点选 10 个真实眼底样例之一即可运行本机后端。四组同眼案例支持分析第二张照片并对比选图。可切换复核策略，查看筛查路由与分流结果，结束后导出复核任务包或完整 JSON。右上角可切换中文。
