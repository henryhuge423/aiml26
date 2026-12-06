# 期末演示

[English](README.en.md) | 中文

采用 original-style 版式，推荐使用下面的实录剪辑版。

## 当前推荐：新版前端的实际录制

- [新版工作台 PPT](Group11_eye_finalpresentation_original_style_demo_workbench.pptx)：第 4 页内嵌 25 秒 MP4，自动播放一次并保留结果。
- [静态 PDF](Group11_eye_finalpresentation_original_style_demo_workbench.pdf)。
- [视频](demo-workbench/eye-sentinel-workbench.mp4)、[GIF](demo-workbench/eye-sentinel-workbench.gif)与[四步预览](demo-workbench/contact-sheet.jpg)。
- 新版完整网页的[中文结果截图](demo-workbench/frontend-result.zh.png)与[英文结果截图](demo-workbench/frontend-result.en.png)。

前端已采用原示意视频的两栏布局：左侧大图，右侧随输入、重拍和筛查步骤切换。视频直接录制运行中的工作台主面板，保留其整体布局与真实控件，裁掉外围页眉并等比例缩放；不再重新组合面板。操作使用真实样例选择和第二张照片分析按钮，数值来自本机模型。重拍样例仍为既有同眼照片，不能据此证明建议动作的效果。

工作台的真实文件上传、同眼记录、手动动作选择、重拍次数限制、较好照片保留、两种人工复核策略、无法判读与转诊处置，以及记录导出均继续可用。网页与录屏使用同一套前端代码。改动入口与核验方法见 [工作台说明](../../../app/README.zh.md)。

在端口 8011 启动本地工作台后，运行 `python tools/record_redesigned_workbench.py` 可重录并生成 PPT/PDF。原始完整网页视频与真实 API 响应保存在 `.build/workbench-redesign-20261205/`，来源说明见 `demo-workbench/provenance.json`。

## 此前的实际工作台剪辑

- [实录剪辑版 PPT](Group11_eye_finalpresentation_original_style_demo_faithful.pptx)：内嵌 25 秒 MP4，进入第 4 页自动播放一次，结束后保留结果。
- [静态 PDF](Group11_eye_finalpresentation_original_style_demo_faithful.pdf)：第 4 页保留最终比较画面。
- [25 秒视频](demo-faithful/eye-sentinel-workbench.mp4)、[GIF](demo-faithful/eye-sentinel-workbench.gif)与[四步预览](demo-faithful/contact-sheet.jpg)。
- [未剪辑的实际网页录屏](demo-faithful/unedited-workbench.mp4)：保留完整页面布局、等待和滚动，可用于核对剪辑版。

这版直接使用实际 `/capture?lang=en` 工作台的录屏与页面截图。网页代码、按钮、照片、文字和模型输出保持原样。剪辑时裁剪、放大并组合真实界面局部，压缩首次模型加载等待，在网页画面外添加步骤字幕。因此它保留实际控件和操作顺序，画面布局经过演示取景，并非完整网页的逐帧原样播放。

这次实际运行选择 `refocus` 样例，素材来自 Real Fundus 的既有同眼照片。首张照片的选优分为 11.6，工作台建议重新对焦，预计局部细节收益为 7.4 分；首张稳健筛查分数为 0.123，进入判阴边界人工复核队列。分析第二张照片后，系统保留第二张，选优分为 86.2，稳健筛查分数为 0.001，最终处置为常规随访。筛查阈值为当前稳健阶段二配置中的 0.735。样例的第二张输入记录为常规重拍，不表示现场实施了建议动作。

实录剪辑版依次展示选择两张照片的样例、查看重拍建议、点击真实的“Analyze second photo”按钮，以及比较照片和最终筛查处置。其余八页及讲稿沿用原版，第 4 页更新了实际样例、讲稿和播放提示。

重建：先在端口 8010 启动实际工作台，执行 `python tools/record_workbench_demo.py`，再执行 `python tools/build_faithful_presentation_demo.py`。生成 PPT 和 PDF 需要 Windows 桌面 PowerPoint。原始 WebM 与实际 API 会话响应保存在 `.build/presentation-demo-faithful-20261205/`，来源和剪辑说明见 `demo-faithful/edit-provenance.json`。

## 此前的流程示意版

以下版本重新制作了界面，使用静态回放中早期模型的预计算结果；它们不是当前工作台录屏，保留作为对照。第 4 页的 25 秒示意依次展示首张照片输入、重拍建议、同眼第二张照片输入，以及照片对比和研究筛查结果。

- [含 MP4 的演示 PPT](Group11_eye_finalpresentation_original_style_demo.pptx)：推荐用于正式放映；进入第 4 页自动播放一次，结束后保留结果。
- [含 GIF 的演示 PPT](Group11_eye_finalpresentation_original_style_demo_gif.pptx)：在幻灯片放映模式下循环播放。
- [静态 PDF](Group11_eye_finalpresentation_original_style_demo.pdf)：第 4 页保留最终对比画面。
- [MP4](demo/eye-sentinel-flow.mp4)、[GIF](demo/eye-sentinel-flow.gif)、[浏览器预览](demo/flow.html)与[四步预览图](demo/flow-contact-sheet.jpg)。浏览器页面点击顶部步骤可暂停并跳到该步骤。
- 原版 [original-style PPT](../../../docs/presentation/Group11_eye_finalpresentation_original_style.pptx) 和 [PDF](../../../docs/presentation/Group11_eye_finalpresentation_original_style.pdf) 保留。

演示素材来自 Real Fundus 同眼照片对 00001，数值沿用 `site/demo-data.js` 中早期模型的预计算输出。上传操作是流程示意；第二张是既有照片，两张照片之间的变化不能归因于建议动作。照片选优分为 8.8 和 86.4，原始分数之差四舍五入为 77.5 分。曝光动作预计增加 12.7 分局部结构细节，含义不同于照片选优分。第二张照片的研究筛查分数为 0.0006335，低于研究阈值 0.5991035；该分数不是人群患病概率。第 5 页的任务驱动重拍实验与第 6 页的稳健阶段二结果来自各自独立评价。

MP4 为 1600 × 664、24 帧/秒，无音轨；GIF 为 1120 × 465、12 帧/秒。演示中各环节停留约 5、7、5、8 秒，结果画面包含滑动对比。新增版本保持其余八页及其讲稿，更新第 4 页的讲稿和播放提示。视频嵌入 PPT，放映无需另开浏览器或联网。

重建素材及 PPT：`python tools/build_presentation_demo.py`。在安装桌面 PowerPoint 的 Windows 上执行 `python tools/finalize_presentation_demo.py`，设置自动播放并导出静态 PDF。HTML、数据源、关键帧和素材来源校验值保存在 `demo/` 中。
