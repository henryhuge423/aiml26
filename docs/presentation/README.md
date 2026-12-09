# 最终展示

[English](README.en.md) | 中文

当前交付已同步 GitHub [`6342a63`](https://github.com/henryhuge423/aiml26/commit/6342a63)：第 5 页采用 `image detail prioritization` 和 `diagnostic prioritization`，完整 PDF 已从该 PPT 重新导出。目录中的交付文件仅保留最终 PPT 和完整 PDF；排练 PDF 与 v2 见[同步前归档](../../archive/presentation_versions/2026-12-08/pre-github-sync/README.md)。[同步说明与核验](../progress/2026-12-08/presentation-sync/README.md)。

最终版经过视觉布局检查，共 14 页：九页主展示和五页答疑附录。方法和结果页减少重复文字，完整复核表及预算依据放在附录。第 8 页恢复用户 v2 的六项费用：小计 36 万美元，剩余 14 万美元用于新增或意外支出。第 7、8 页恢复 Barzin 的旧版完整说明，保留新的费用表；设备框对齐并使用 regular PC。第 9 页增加 Key Conclusions，并放大致谢。全部页底小字及备注里的源文件引用已清理。正式 pitch 为第 1–9 页，放映结束停在总结页；第 10–14 页供提问时手动跳转。

- **提交与展示**：[Group11_eye_finalpresentation.pptx](Group11_eye_finalpresentation.pptx) · [完整 PDF](Group11_eye_finalpresentation.pdf)。PPT 保留动画；PDF 为同版静态页面。
- **调整说明**：[Barzin 最新修改与页面预览](../progress/2026-12-08/presentation-barzin/README.md) · [中文 PDF](../progress/2026-12-08/presentation-barzin/feedback-review.zh.pdf)。[此前预算说明](../progress/2026-12-08/presentation-budget/README.md)、[此前布局说明](../progress/2026-12-08/presentation-layout/README.md) 和 [首轮整合说明](../progress/2026-12-08/presentation-integration/README.md) 保留历史调整记录。主体讲稿保留，预算备注同步原版金额。

第 3 页展示三阶段结构和训练规模，第 5 页保留等量重拍曲线，第 6 页展示模型与复核规则对照。附录覆盖数据、模型架构与训练选择、完整结果对照、验证与下一步、逐项预算。重拍、判读和复核来自独立开展的实验；干净判读队列合并开发与测试用途。当前工作台预测细节收益，实验策略预测筛查收益。

第 4 页的 35 秒动画进入页面后自动播放一次并停在结果。它使用真实工作台画面和 API 输出，并按展示节奏安排操作；不是未经编辑的屏幕录制。现有 Real Fundus 同眼样例 `refocus` 的两张照片选择分数为 11.6、86.2，第二张判读分数为 0.001。该已有配对不能证明建议的重拍动作造成了改善。

[MP4](demo/eye-sentinel-flow.mp4) · [GIF](demo/eye-sentinel-flow.gif) · [演示预览](demo/contact-sheet.jpg) · [工作台说明](../../app/README.md)

[Barzin 修改前版本](../../archive/presentation_versions/2026-12-08/pre-barzin-feedback/README.md) · [恢复预算前布局版](../../archive/presentation_versions/2026-12-08/pre-budget-restoration/README.md) · [首轮整合版](../../archive/presentation_versions/2026-12-08/pre-layout-review/README.md) · [整合前的提交版和用户 v2](../../archive/presentation_versions/2026-12-08/pre-v2-integration/README.md) · [完整八页附录的历史版本](../../archive/presentation_versions/2026-12-08/README.md) · [四页附录的历史说明](../progress/2026-12-08/presentation-qa/README.md) · [全部展示历史](../../archive/presentation_versions/README.md)。原始讲稿恢复过程与更早展示记录见历史说明，未改写历史版本。

同步前本地版本的构建：`python tools/apply_barzin_presentation_feedback_20261208.py`，恢复第 7、8 页旧内容、保留费用表、调整结论并清理页脚与源文件备注。预算恢复使用 `tools/restore_presentation_budget_20261208.py`。此前布局构建使用 `tools/refine_presentation_layout_20261208.py`。先在 `.build` 检查，再复制交付文件；需要 Windows 桌面 PowerPoint。重建演示动画：启动端口 8011 的工作台后运行 `python tools/build_workbench_animation.py`。训练与数据管线路径未变。
