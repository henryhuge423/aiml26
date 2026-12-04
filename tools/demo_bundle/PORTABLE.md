# Eye Sentinel portable demo

Extract the whole archive to a writable folder. Start the launcher listed below. It opens the local workbench at http://127.0.0.1:8765/. Keep the terminal open while using it and press Ctrl+C to stop.

| Package | Launcher |
| --- | --- |
| Windows x64 | Double-click `Start Demo.cmd`. |
| macOS Apple Silicon (macOS 14+) | Open `Start Demo.command` or run `bash "Start Demo.command"` from the extracted folder. |
| Linux x64 (glibc 2.28+) | Run `./start-demo.sh` from the extracted folder. |

Python 3.11, the CPU ONNX inference libraries, frozen capture + Robust Stage-2 screening weights (`Robust-B0`, `Robust-ResGlobal-320`, `Robust-ResDisc-2.0x`), 10% specialist triage cutoffs (`tau95 = 0.735`), and the English/Chinese web interface are all bundled. Startup runs locally with no dependency downloads or internet connection required.

Try the four synthetic cases on the home page. Download the first photo and retake of a case and submit them in the same workbench session to inspect retake guidance, field-adaptive robust screening, 10% triage disposition, and local JSON review-packet export. Uploaded images and sessions stay locally in `runs/capture_app_local/`.

## 中文

完整解压到可写目录。Windows x64 双击 `Start Demo.cmd`；Apple Silicon Mac（macOS 14+）打开 `Start Demo.command`（或在终端运行 `bash "Start Demo.command"`）；Linux x64（glibc 2.28+）运行 `./start-demo.sh`。浏览器会自动打开本机工作台，右上角可切换中文。包内已自带 Python 运行时、CPU ONNX 推理库、采集与稳健阶段二模型（`Robust-B0`、`Robust-ResGlobal-320`、`Robust-ResDisc-2.0×`）及 10% 人工复核分流配置，启动与分析均无需联网。

首页提供四组同眼合成样例。在工作台里用同一记录上传首拍与重拍，可体验重拍建议、稳健筛查分数、10% 复核分流结论及复核任务包 JSON 导出。照片与记录保存在本目录的 `runs/capture_app_local/`。
