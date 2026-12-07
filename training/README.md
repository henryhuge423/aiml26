# 公共训练与分析实现

[English](README.en.md) | 中文 · [执行脚本](../tools/README.md) · [交接指南](../HANDOFF.md)

本目录保存由各轮实验和本地工作台（`app/`）复用的全部 33 个公共模块。文件路径参与训练输入指纹，保持原位不变。

## 核心训练、数据与退化模块

| 模块 | 职责 |
|---|---|
| `data.py`、`models.py`、`engine.py` | 冻结清单加载、SHA-256 校验、模型初始化、训练循环与断点恢复。 |
| `processes.py` | 训练子进程生命周期管理与异常恢复。 |
| `fundus_degradation.py`、`calibrated_defocus.py` | 眼底增强、解析退化及基于同眼实拍标定的离焦/曝光模拟。 |
| `eyeq_quality.py`、`teacher.py`、`cache.py` | 质量监督、FTHNet 教师目标与事务型教师特征缓存。 |
| `pixel_quality.py` | 基于人工质量掩码的像素级眼底质量监督。 |

## 阶段一：主动采集、任务价值与重拍策略

| 模块 | 职责 |
|---|---|
| `active_capture.py` | 局部细节目标、按动作预测增益、实拍同眼排序校准与工作台实时采集决策。 |
| `task_capture.py` | 累积动作状态、筛查损失收益及等量/连续采集分配（54 个动作回归头）。 |
| `fundus_acquisition.py`、`acquisition_value.py` | CoFe/ArcNet 光学退化、部分改善重拍转移及即时与后续联合价值预测。 |
| `multiview_acquisition.py` | 观测历史多视图证据融合与边际诊断采集价值。 |
| `capture_quality.py`、`retake_policy.py` | 可见缺陷提示、可判读确认、一次重拍选图与成本决策。 |
| `joint_evidence.py`、`retained_evidence.py` | 重拍与二次判读联合规划及跨重拍证据保留（消融阴性对照）。 |

## 阶段二：可认证有界残差与多分辨率判读

| 模块 | 职责 |
|---|---|
| `certifiable_resdisc.py` | 有界残差网络 `BoundedResidualDiscNet`（$\alpha_{\max}=2.5$）、缩略图元数据特征与零翻转数学证书。 |
| `native_roi.py`、`conditioned_fundus.py` | 缩略图到原图的视盘坐标映射、抗锯齿配对裁剪与局部证据条件更新。 |
| `selective_readout.py`、`resolution_allocation.py`、`native_feedback.py` | 廉价特征驱动的稀疏判读选择、算力/上传双预算分配与低分优先反馈规划。 |

## 阶段三：专科人工复核分流

| 模块 | 职责 |
|---|---|
| `triage.py` | 单眼 10% 专科复核分流（`borderline_negative`、`gray_zone_uncertainty`、持续不可判读路由）与 `eye-sentinel-review-packet-v1` JSON 导出。 |
| `review_policy.py` | 固定复核名额、模拟阅片收益与患病率调整。 |

## 视盘定位与局部质量分析

| 模块 | 职责 |
|---|---|
| `disc_segmenter.py`、`disc_location.py` | 多尺度视盘分割及原图/模型空间几何坐标恢复。 |
| `disc_locator.py` | 冻结第 20 轮视盘定位器推理适配。 |
| `disc_quality.py`、`disc_regions.py`、`disc_analysis.py` | 完整标识连接、JustRAIGS 征象解析、等尺寸区域测量、同剂量局部失焦与仅验证集拟合错误风险模型。 |

实验入口在 `tools/`，冻结配置在 `configs/`，核验数值汇总在 `runs/`，双语报告在 `docs/progress/`。原图、权重和清单使用的数据路径保持不变。
