# 期末演示

[English](README.en.md) | 中文

本目录仅保留一个最终提交版本：动画版。文件名遵循课程要求。

- **最终提交**：[Group11_eye_finalpresentation.pptx](Group11_eye_finalpresentation.pptx) · [对应 PDF](Group11_eye_finalpresentation.pdf)。第 4 页自动播放一次，结束后保留结果。提交 PPT 可保留动画；PDF 展示同一版本的静态画面。

PPT 基于 GitHub 提交 `40458ce`，Xinhao 的第 3、4 页讲稿恢复为 12 月 6 日 22:58 的 `3692232`，Jax 的第 5、6 页讲稿恢复为当日 23:48 的 `c9f7a12`，包括原来的中英文混排格式。Zihan 的第 1、2 页已核对，与 `d8daeb6` 及最新提交一致。幻灯片、其他讲稿和动画保留同步版本。PDF 展示同一版幻灯片；本次仅修复讲稿，PDF 无需重导出。静态版和同步时的历史文件见 [2026-12-07 归档](../../archive/presentation_versions/2026-12-07/README.md)。已核对并恢复各自最后提交的讲稿，未重新润色或整理格式。

[35 秒 MP4](demo/eye-sentinel-flow.mp4) · [GIF](demo/eye-sentinel-flow.gif) · [四步预览](demo/contact-sheet.jpg) · [旧版本 archive](../../archive/presentation_versions/README.md)。

最新动画使用当前工作台的真实界面画面与模型输出，加入 60 fps 平滑光标、点击反馈、页面过渡和原生对比滑块画面。它是按展示节奏制作的流程动画；按钮、布局和数值对应实际网页，动作时间经过编排。网页的桌面布局已适配窗口高度，四步流程无需上下滚动。详细功能入口见[工作台说明](../../app/README.zh.md)。

动画使用 Real Fundus 的既有同眼照片样例 `refocus`。首张照片选优分为 11.6，工作台建议重新对焦，预计局部细节收益为 7.4 分；第二张照片选优分为 86.2，稳健筛查分数为 0.001，最终处置为常规随访。既有照片的变化不能证明建议动作的效果。

重建：在端口 8011 启动实际工作台，运行 `python tools/build_workbench_animation.py`。PPT/PDF 生成需要 Windows 桌面 PowerPoint。界面来源校验值和动画参数见 `demo/provenance.json`，实际 API 响应与原生画面保存在 `.build/workbench-animation-20261206/`。历史版本及素材在 archive 中保留。
