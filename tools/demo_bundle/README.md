# Eye Sentinel demo

## Run the demo

1. Extract the ZIP to a folder you can write to. Install Python 3.11 or 3.12 if needed.
2. On Windows, double-click `Start Demo.cmd`. On macOS with Apple Silicon or Linux x64, run `python3.11 start_demo.py` or `python3.12 start_demo.py` from the extracted folder.
3. The browser opens at [127.0.0.1:8765](http://127.0.0.1:8765/). Pick a synthetic case on the home page, open the workbench, and enter a participant code such as `DEMO-01`. Upload both photos of the case in the same session and select the simulated retake action. Finish the session to export a JSON record.

On first launch the script creates a private Python environment in `.venv` and downloads dependencies. The bundled checkpoints run on CPU. After setup, the workbench and its assets run locally without an internet connection. Keep the terminal open while using the demo. Press Ctrl+C to stop it. You can set a different port with `--port`.

The ZIP includes the English-first website with a Chinese language switch, its local backend, and the six frozen inference files. The four synthetic cases cover blur corrected by refocusing, underexposure, an obstructed view, and blur that persists after a retake. The illustrations are for demonstration and the resulting model scores are experimental. Any photos you upload and their session records are written to `runs/capture_app_local/` inside the extracted folder.

For a portable release with the runtime included, follow the `START-HERE.md` file in that archive.

## 中文

解压到有写入权限的目录，使用 Python 3.11 或 3.12。Windows 双击 `Start Demo.cmd`，macOS Apple Silicon 或 Linux x64 在解压目录运行 `python3.11 start_demo.py` 或 `python3.12 start_demo.py`。首次启动需要联网安装依赖，之后可以离线运行。浏览器中打开工作台，填写示例编号 `DEMO-01`，上传首页的合成样例。完成采集后可下载 JSON。网页右上角可切换中文。
