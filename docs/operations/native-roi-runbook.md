# 原生视盘信息与双资源分配

[English](native-roi-runbook.en.md)

本轮用同一张照片构建 320 像素全图、从原始分辨率取得的视盘裁剪，以及从 320 像素全图取得的同范围裁剪。后两种图交给同一个 ResNet-50；诊断组合也共享参数。由此可以测量新像素的作用，并分别配置局部读取次数和原生裁剪数据。

在仓库根目录，使用现有训练环境依次执行：

```powershell
.\tools\training_python.cmd tools/prepare_native_roi_20261202.py
.\tools\training_python.cmd tools/train_native_roi_20261202.py
.\tools\training_python.cmd tools/cache_native_roi_20261202.py
.\tools\training_python.cmd tools/evaluate_native_roi_20261202.py
.\tools\training_python.cmd tools/evaluate_resolution_budgets_20261202.py
```

裁剪保存在 `data/prepared/native_roi_20261202/`，训练与评价记录保存在 `runs/native_roi_20261202/`。生成器记录实际原图路径、文件校验值、图像尺寸和坐标映射。MSHF 使用已有的同分辨率无损 PNG 转换。定位失败时保留中央区域并记录回退；不删除对应来源。回退尺寸是规定的裁剪大小，不作为实测视盘直径。

局部读者的训练池包含 15,480 张照片、15 个来源。原生与低分辨率裁剪各有一半的抽样机会。计划进行 4,000 次新增更新，在 2,046 张验证图上按两种分辨率的来源平均 Brier 分数选择 checkpoint。训练摘要分别记录选择的更新和最后更新。

收益模型只使用缩略图统计、全图模型描述、预测位置与原图尺寸。FIQS、EyeQ 和 FunPiQ 的已有质量模型提供离线监督，线性蒸馏模型从这些已有描述中预测质量信息。最终选择器不读取尚未请求的原生裁剪分数或纹理。

双资源实验中，低分辨率裁剪消耗一次局部模型调用；原生裁剪消耗一次相同的模型调用和一份额外的 320×320×3 原生像素包。原始 RGB 数据每包 307,200 字节，不包含共同缩略图。主要配置为 60% 的局部调用、30% 的原生包。联合方案、两阶段收益方案、不确定性方案和质量方案使用相同的预算及诊断组合。

现有评价照片属于已经探索过的多来源数据；结果应写为回顾性实验。逐图判断、来源结果、预算表和配对区间均保存在运行目录，主报告须结合这些记录解释新增原生信息的收益。

代码、协议和摘要可提交到 Git。权重、源照片与大规模缓存继续保留在本地。同步使用仓库已有的凭据脚本：

```powershell
.\tools\push_github.ps1 -Direct
```

该脚本通过本地 `.secrets/github.token` 和临时 askpass 文件认证；不将 token 写入远端地址或提交内容。
