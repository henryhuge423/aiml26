# 公共训练与分析实现

[English](README.en.md) | 中文 · [执行脚本](../tools/README.md)

本目录保存由各轮实验复用的代码。文件路径参与训练输入指纹，保持原位。

| 模块 | 职责 |
|---|---|
| `task_capture.py` | 累积动作状态、筛查损失收益、等量与连续采集分配。 |
| `data.py`、`models.py`、`engine.py` | 冻结清单加载、初始化校验、训练与检查点恢复。 |
| `processes.py` | 训练子进程的生命周期管理。 |
| `fundus_degradation.py` | 眼底增强与退化。 |
| `eyeq_quality.py`、`teacher.py` | 质量监督和教师目标。 |
| `review_policy.py` | 固定复核名额、阅片收益和类别比例调整。 |
| `disc_quality.py` | 完整标识连接、JustRAIGS 征象解释、角色保护及坐标换算。 |
| `disc_locator.py` | 固定第 20 轮定位器的推理适配。 |
| `disc_regions.py` | 等尺寸区域测量、同剂量局部失焦及配对有效性。 |
| `disc_analysis.py` | 仅验证集拟合的错误风险与实拍配对估计。 |
| `disc_segmenter.py` | 多尺度视盘分割与原图几何恢复。 |
| `active_capture.py` | 局部细节目标、按动作预测增益、真实配对校准与自动采集决策。 |
| `capture_quality.py`、`retake_policy.py` | 可见缺陷提示、可判读确认、一次重拍选图与成本决策。 |

实验入口在 `tools/`，冻结配置在 `configs/`，派生数值在 `runs/`，双语报告在 `docs/progress/`。原图、权重和清单使用的数据路径保持不变。
