# 原生视盘信息与双资源分配

[English](native-roi-runbook.en.md)

本轮用同一张照片构建 320 像素全图、从原始分辨率取得的视盘裁剪，以及从 320 像素全图取得的同范围裁剪。后两种图交给同一个 ResNet-50；诊断组合也共享参数。由此可以测量新像素的作用，并分别配置局部读取次数和原生裁剪数据。

最终主结果见 [三成读取复现全量判读](../progress/2026-12-02/native-resolution-request/native-resolution.zh.md)。正式运行目录是 `runs/native_roi_20261202/canonical_conditioned/`；`refined` 和早期 `conditioned` 是保留的探索记录。

主实验使用已完成的稳健全图与局部编码器权重，重新在统一像素流程中训练条件更新头。所有最终图像、低分裁剪与实际执行均使用 `.envs/training` 的 Pillow 13.0 / JPEG 8.0 / Turbo 3.1.3；图像生成不能改用默认 Python。已有编码器作为预训练，权重及原训练阶段校验值记录在运行摘要中。

```powershell
.\tools\training_python.cmd tools/run_canonical_roi_20261202.py
.\tools\training_python.cmd tools/run_sparse_native_inference_20261202.py --mode native
.\tools\training_python.cmd tools/run_sparse_native_inference_20261202.py --mode low
.\tools\training_python.cmd tools/verify_canonical_pixels_20261202.py
.\tools\training_python.cmd tools/verify_sparse_native_20261202.py
.\tools\training_python.cmd tools/verify_native_roi_20261202.py --run runs/native_roi_20261202/canonical_conditioned
.\tools\training_python.cmd tools/prepare_native_report_example_20261202.py
python tools/report_sparse_native_20261202.py
```

报告渲染使用默认 Python，但只读取已生成的无损 PNG；它不从原始 JPEG 生成模型输入。实际推理将图像转成连续 NCHW 后按 32 张批处理，用与缓存一致的 CUDA 混合精度。

最终局部范围为 1.25 倍预测视盘直径，显示约 256 像素视盘。定位回退保留完整图幅；该情况下原生包与已接收全图逐像素相同，可以只调用局部模型、无需补传。主操作点按初始共享全图分数的不确定性排序，选约 30% 局部调用，记录实际原生包数；输入等价复用同时适用于全量对照。

以下命令说明此前的编码器训练与探索流程，历史输出保留。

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
