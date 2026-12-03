# Eye Sentinel 交互网页 / Interactive website

直接在浏览器打开 `index.html`。网页内置三个真实同眼照片示例与冻结模型结果，可离线体验分析、动作收益和图片比较。上传自己的照片时，点击工作台入口并运行项目中的 `tools/serve_capture_app.ps1`。

Open `index.html` directly in a browser. Three real same-eye image pairs and frozen model outputs support offline interaction. To upload your own images, start the project's `tools/serve_capture_app.ps1` and use the workbench link.

`site/` contains all HTML, CSS, JavaScript and previews required for static hosting. Regenerate it with `tools/build_active_website_20261201.py`. The uploaded-image workbench uses the Python backend; the portable demonstration uses embedded model outputs.
