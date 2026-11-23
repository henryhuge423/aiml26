# 视盘局部质量实验运行与复核

[English](disc-experiment-runbook.en.md) | 中文 · 2026 年 11 月 22 日

本轮已经完成。阅读[完整报告](../progress/2026-11-22/README.md)或[运行结果目录](../../runs/disc_quality_20261122/README.md)，查看定位未通过、排序无增益及不进入疾病重训的判定。

## 在 GitHub 检出内容上复算数字

Git 同步报告、冻结协议及复算需要的分数、指标和重抽样权重。以下核验只读取这些记录，不加载原图或模型权重；需要项目 Python 环境中的 PyTorch、NumPy、pandas、SciPy、scikit-learn、Pillow 和 OpenCV。从项目根目录执行：

```powershell
Get-Content runs/disc_quality_20261122/completion/pipeline_status.json
tools/training_python.cmd -m pytest -q tests/test_disc_quality_20261122.py tests/test_review_policy.py
tools/training_python.cmd tools/verify_disc_completion_20261122.py
```

数值核验复算 229 张几何验收图、1,540 张测量、729 对失焦、原图分数一致性、掩膜剂量、78 张名额及主要配对区间。默认只读，归档报告与结果不被重写。

## 本轮使用的执行顺序

下面记录训练和分析入口。取得原图、官方标签、历史关联审计及旧模型权重后，才能重新执行这些阶段。已完成实验的日常复核使用上面的只读命令；修改数据、配置或规则时建立新的实验目录和协议。

| 阶段 | 项目 Python 脚本 |
|---|---|
| 冻结与初始标签审计 | `tools/audit_justraigs_disc_20261122.py --freeze` |
| 定位训练数据准备 | `tools/prepare_disc_locator_20261122.py` |
| 定位训练 | `tools/train_disc_locator_20261122.py --smoke`，然后去掉 `--smoke`；中断后用 `--resume` |
| 独立测试获取与关联审计 | `tools/prepare_disc_geometry_20261122.py` |
| 可信同图标签连接 | `tools/join_justraigs_verified_20261122.py` |
| 几何验收与区域测量 | `tools/measure_disc_quality_20261122.py` |
| 局部失焦 | `tools/stress_disc_20261122.py --smoke`，通过原图复跑后去掉 `--smoke` |
| 配对、征象与排序分析 | `tools/analyze_disc_quality_20261122.py` |

这些阶段统一接受 `--config configs/disc_quality_20261122/protocol.json`，输出位于 `runs/disc_quality_20261122/`。`completion/` 保存后续完整结果，目录根保留首轮训练快照的输入与审计。推理保留归档的 CPU 归一化、连续 NCHW 内存格式和批次成员，六模型各 16 张原图的最大分数差均为 0。

## 报告与历史记录

`tools/report_disc_startup_20261122.py` 和 `tools/report_disc_results_20261122.py` 使用已有结果生成报告；图表和 PDF 环境还需要 Matplotlib、PyMuPDF、Pandoc、XeLaTeX 与本机字体。构建产物进入 `.build/`，最终 Markdown、PDF、LaTeX 和图表在日期目录内。例行核验不重新生成历史报告。

配置、清单、权重和逐图输出都保留原路径。下载缓存、原始照片、分割掩膜、模型权重和盲法阅片图片留在本地。Git 共享的逐图记录是公开研究照片的标识和派生数值。
