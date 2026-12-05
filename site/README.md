# Eye Sentinel 交互网页 / Interactive website

直接在浏览器打开 `index.html`。网页默认英文，可切换中文。内置三个真实同眼照片示例与冻结模型结果，支持离线回放。上传自己的照片前，请先[安装工作台权重并启动本地服务](../models/README.md)。

Open `index.html` directly in a browser. Three real same-eye image pairs and frozen model outputs support offline interaction. English is the default. Use the language switch in the header to choose 中文. To analyze your own photos, install the [workbench model files](../models/README.en.md#run-the-workbench), start the local service, and follow the workbench link.

`site/` contains all HTML, CSS, JavaScript and previews required for static hosting. Regenerate it with `tools/build_active_website_20261201.py`. The static replay uses embedded model outputs. The local workbench and the portable release use a Python backend to analyze images.
