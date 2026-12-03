# Eye Sentinel portable demo

Extract the whole archive to a writable folder. Start the launcher listed below. It opens the local workbench at http://127.0.0.1:8765/. Keep the terminal open while using it and press Ctrl+C to stop.

| Package | Launcher |
| --- | --- |
| Windows x64 | Double-click `Start Demo.cmd`. |
| macOS Apple Silicon (macOS 14+) | Open `Start Demo.command` or run `bash "Start Demo.command"` from the extracted folder. |
| Linux x64 (glibc 2.28+) | Run `./start-demo.sh` from the extracted folder. |

Python, the CPU inference libraries, frozen inference weights and the English/Chinese web interface are included. Startup runs on the local machine with no dependency downloads. Use an existing web browser.

Try the four synthetic cases on the home page. Download the first photo and retake of a case and submit them in the same workbench session. The case descriptions indicate the simulated capture conditions. Model output on these illustrations is for demonstrating the workflow. Uploaded images and sessions are written to `runs/capture_app_local/` in this folder.

## 中文

完整解压到可写目录。Windows x64 双击 `Start Demo.cmd`。Apple Silicon Mac（macOS 14 或以上）打开 `Start Demo.command`，也可在终端执行 `bash "Start Demo.command"`。Linux x64（glibc 2.28 或以上）运行 `./start-demo.sh`。浏览器会打开本机演示，右上角可切换中文。运行时、CPU 库和权重都已随包提供，启动时无需联网下载。

首页提供四组同眼合成样例。在工作台里用同一采集记录上传首拍和重拍。照片及记录保存在本目录的 `runs/capture_app_local/`。
