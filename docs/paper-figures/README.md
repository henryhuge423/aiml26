# Eye Sentinel 论文图表

[整套图表 PDF](eye-sentinel-figures.pdf) · [可编辑图件包](eye-sentinel-figure-assets.zip) · [英文图注与数据来源](captions.en.md) · [队列表 Word](table-01.docx) · [队列表 PDF](table-01.pdf) · [主结果表 Word](table-02.docx) · [主结果表 PDF](table-02.pdf)

主图沿用草稿编号。队列图列为图 S5，供 Methods 的 “Study cohorts, grouping, and leakage prevention” 引用。图中文字采用英文，便于直接排入稿件。绘图脚本和数据链接以项目目录为基准。

| 图 | 读者要看清什么 | 文件 |
| --- | --- | --- |
| 1 | 从眼底照片、局部质量特征和全幅分类信号，到补拍建议和筛查输出 | [SVG](figure-01.svg) · [PNG](figure-01.png) |
| 2 | 四个彩色掩膜如何形成 28 个特征，同眼示例中的两个目标为何偏好不同动作，以及 61 维模型的筛选结果 | [SVG](figure-02.svg) · [PNG](figure-02.png) |
| 3 | AIROGS 等预算下的错误构成、预算响应、补拍动作构成及结构保真度的取舍 | [SVG](figure-03.svg) · [PNG](figure-03.png) |
| 4 | 光学恢复与持续雾化的模拟流程、等预算筛查结果、各来源的效应与误差差值 | [SVG](figure-04.svg) · [PNG](figure-04.png) |
| 5 | 两组真实同眼照片的视盘放大图、图像质量变化和筛查分数的阈值读法 | [SVG](figure-05.svg) · [PNG](figure-05.png) |
| S1 | 局部结构恢复和诊断增益停止阈值的预算取舍 | [SVG](figure-s1.svg) · [PNG](figure-s1.png) |
| S2 | 多图融合的实测差异，以及提高漏筛代价时增加的误报 | [SVG](figure-s2.svg) · [PNG](figure-s2.png) |
| S3 | 鲁棒分类器的离线筛查性能及真实同眼配对的一致性 | [SVG](figure-s3.svg) · [PNG](figure-s3.png) |
| S4 | 固定约 10% 专科复核容量下，漏筛与误报的取舍 | [SVG](figure-s4.svg) · [PNG](figure-s4.png) |
| S5 | 数据来源、分组防泄漏、拟合与评估角色，以及镜像排除分析 | [SVG](figure-s5.svg) · [PNG](figure-s5.png) |

## 主图参考

- **Nature，RETFound 图 1。** 用真实视网膜影像标明输入，把不同阶段并列组织。新版图 1 让整幅眼底图和视盘放大框先建立空间关系。 [RETFound 图 1](https://www.nature.com/articles/s41586-023-06555-x.pdf#page=3)
- **CVPR 2024，MVSelect 图 2、5。** 用首幅图像、选出的额外视图和反馈路径说明为什么需要下一次观察。新版主图用动作图标和名次标记直接展示两种排序目标。 [MVSelect 图 2、5](https://openaccess.thecvf.com/content/CVPR2024/papers/Hou_Learning_to_Select_Views_for_Efficient_Multi-View_Understanding_CVPR_2024_paper.pdf#page=2)
- **npj Digital Medicine，基层青光眼筛查图 2、3。** 将拍摄与操作者最后得到的筛查输出配对展示。新版工作台流程用相机、保留照片、读图模型和筛查去向的示意图表达。 [筛查试验图 2、3](https://www.nature.com/articles/s41746-025-01768-y)

独立的配色调研补充查看了五篇文章。MedSAM 图 2b 用颜色连接输入框与输出分割，De Fauw 等的图 1 让实际 OCT 组织图承担中间步骤，VPTTA 图 1 用小图标标记两条流程的差异，One-Prompt 图 1 用对齐的影像排列说明交互成本，EyeCLIP 图 4a 在多个小图中复用方法颜色。 [MedSAM](https://www.nature.com/articles/s41467-024-44824-z.pdf#page=2) · [De Fauw 等](https://storage.googleapis.com/deepmind-media/assets/De%20Fauw%20et.%20al%20Nature%20Medicine%202018%20.pdf#page=2) · [VPTTA](https://openaccess.thecvf.com/content/CVPR2024/papers/Chen_Each_Test_Image_Deserves_A_Specific_Prompt_Continual_Test-Time_Adaptation_CVPR_2024_paper.pdf#page=1) · [One-Prompt](https://openaccess.thecvf.com/content/CVPR2024/papers/Wu_One-Prompt_to_Segment_All_Medical_Images_CVPR_2024_paper.pdf#page=1) · [EyeCLIP](https://www.nature.com/articles/s41746-025-01772-2.pdf#page=6)

主图用钴蓝和朱橙区分诊断增益与细节增益。图内保留必要的轴标、图例和数值，模拟设定、统计口径与来源见英文图注。 [英文图注与来源](captions.en.md)

## 图件投稿尺寸

正文图 1–5 和附录图 S1–S5 均按 BMC Medical Imaging 的 170 mm 双栏宽排版。整套校样在 A4 页面上以实际宽度放图。图内字号按最终尺寸验收，最小 8 pt，优先放大轴标、数值和面板编号。图题和图注随稿件提供。每张图提供一页嵌入字体的矢量 PDF、可编辑 SVG 和 300 dpi PNG。图件本身与图注的总高度均低于 225 mm。 [期刊图件规范](https://link.springer.com/journal/12880/submission-guidelines)

日后重绘单张图时，先运行相应的 `figure-*.py`，再运行 `python prepare_bmc_figures.py . --select figure-01` 并替换图号。该步骤校验实际字号、线宽、字体和嵌入照片的分辨率，并统一导出尺寸。

## 表格投稿版式

表 1 在一页 A4 内按五个研究模块列出数据集、划分、样本数和用途。模型拟合与验证、Real Fundus 与 HRF 配对各列一行，表注交代计数单位、跨研究重用和镜像排除。 [队列表数据与来源](tables.en.md)

两张表均按 BMC Medical Imaging 的要求使用 Word 原生表格，采用黑白横线、表上标题和表下说明，数值省略千位逗号。表 2 保留六组、94 行结果，跨四页重复列头。独立的 Brier 列便于对比策略，粗体标出四项有配对置信区间的等预算主要比较。期刊允许将超过一页的长表放在稿件末尾，并在正文标出引用位置。 [期刊表格规范](https://link.springer.com/journal/12880/submission-guidelines) · [Lv 等，表 2–4](https://bmcmedimaging.biomedcentral.com/counter/pdf/10.1186/s12880-025-01981-x.pdf#page=10) · [Lim 等，表 1](https://link.springer.com/content/pdf/10.1186/s12880-022-00933-z.pdf#page=5) · [主结果表数据与来源](results-table.en.md)

## 论文叙事

用“还有一次补拍机会，应把它用在哪只眼、调整什么”引入。图 1 交代系统输入输出，图 2 把创新落在**每个候选调整的训练目标**上。局部 SSIM 增益衡量视盘结构还能恢复多少，Brier 增益衡量冻结筛查模型的预测损失预计能下降多少。拍得更清楚与改变筛查决定可以分别发生，图 5 用真实同眼照片把这个区别具体化。

图 3 提供核心证据。对 770 张 AIROGS 测试照片，顺序策略在同样 462 次模拟补拍下把总错误从 144 降到 108，差值的配对 95% CI 为 −53 到 −20。少了 44 次漏筛，增加 8 次误报。诊断增益把预算集中到 354 只眼，细节增益覆盖 404 只眼且平均局部 SSIM 更高。按诊断增益排序时，被选补拍组的初始分数到筛查阈值的距离中位数为 0.304，未补拍组为 0.473。图 4 则给出边界，部分光学恢复时有效果，持续性白内障样雾化时两种排序的总错误相近。 [图 3 原始结果](../../runs/task_capture_test_20261201/evaluation-summary.json) · [图 4 原始结果](../../runs/publication_acquisition_20261201/evaluation-summary.json)

WHO 估计，全球约 770 万人的远视力受损或失明与青光眼有关。对眼科资源有限的地区，这项工作的意义落在两种容量约束。基层或外展筛查点可以在受筛查者仍在现场时优先补拍可能影响转诊的照片。若现场验证支持这一结果，补拍排序可帮助非专科人员利用有限的相机和人员时间。能够完成确认性检查的转诊路径同样重要。图 S4 展示相同专科复核容量下的模拟取舍，并同时报告敏感度与特异度。可把这项工作的贡献表述为**按筛查收益分配有限补拍**，与已有的便携式离线青光眼筛查及自动拍摄工作衔接。现场成效需要记录真实相机操作、复拍耗时、漏筛、额外转诊和完成转诊。 [WHO 视力损害资料](https://www.who.int/news-room/fact-sheets/detail/blindness-and-visual-impairment) · [便携式离线筛查研究](https://www.nature.com/articles/s41433-023-02826-z) · [基层自动拍摄研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC12216711/) · [南印度基层转诊研究](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0325974)

## 入稿前核对

- **两个筛查阈值。** 补拍实验冻结 EfficientNet-B0，阈值为 0.599103，取 767 张 AIROGS 验证照片中阴性样本的分数第 95 百分位。鲁棒工作台的固定阈值为 0.735071。在 6,965 张干净照片上，后者的实测敏感度和特异度是 84.8% 与 93.3%。扫阈值得到的 95% 特异度对应 81.0% 敏感度。 [阈值来源](../operations/capture-runbook.en.md) · [鲁棒分类器评估](../progress/2026-12-02/robust-stage2-audit/robust-audit.en.md)
- **当前工作台的输入。** 定位成功时使用 ResGlobal 检查点，回退时使用 ResDisc 检查点。两条分类路径都接收 320 × 320 的全幅图像。128 × 128 视盘裁剪用于局部质量特征。台面补拍建议使用 SSIM 增益。诊断增益的等预算结果来自独立的研究回放。 [工作台推理代码](../../app/inference.py) · [工作台配置](../../configs/robust_workbench_20261203/app-models.json)
- **真实图像对。** 图 1 使用一组 HRF 同眼归档照片，动作排名是示意。图 5 的低、高质量顺序按参考质量排列。已保存的数据没有标注实际拍摄顺序或相机操作。HRF 11 的历史模型分数跨过了阈值，但没有可核实的青光眼参考标签。图 5 使用的 Real Fundus 照片可公开获取，转载许可尚未核实。 [配对评估](../../runs/capture_20261201/pairs-summary.json) · [图 5 图像溯源](figure-05.note.md)
- **停止比较的预算。** 图 S1 保留五个实际停止点。草稿里的 759 次诊断增益补拍和 696 次固定预算补拍用量不同，比较两者时需要给出各自的预算。 [停止分析原始结果](../../runs/task_capture_20261201/evaluation-summary.json)
- **跨来源校准。** 在部分光学恢复模拟里，RIM-ONE DL 的两步诊断增益策略比细节增益少 10 个总错误，但共用阈值仍把 313 张阴性照片中的 250 张判为阳性。平均错误下降与某一来源的转诊负担应分别报告。 [跨来源结果](../progress/2026-12-02/partial-acquisition.en.md)
- **文献中的统计口径。** “超过 90%”是低或中等人类发展指数国家研究中既往未检出的原发性开角型青光眼比例。12.70 和 3.41 分别是非洲、亚洲相对欧洲的**未检出比值比**。 [Soh 等的系统综述](https://www.aaojournal.org/article/S0161-6420%2821%2900277-3/fulltext)
