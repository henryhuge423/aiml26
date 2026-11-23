"""Write bilingual startup analysis with PDFs, LaTeX, and page renders."""
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from training.data import sha256
from tools.audit_justraigs_disc_20261122 import write_json


def main():
    run=ROOT/'runs/disc_quality_20261122'
    out=ROOT/'docs/progress/2026-11-22'
    build=ROOT/'.build/disc-quality-20261122'
    out.mkdir(parents=True,exist_ok=True)
    build.mkdir(parents=True,exist_ok=True)
    summary=json.loads((run/'locator/run_summary.json').read_text())
    labels=json.loads((run/'justraigs_audit.json').read_text())
    data=json.loads((run/'locator-data-audit.json').read_text())
    verification=json.loads((run/'training-verification.json').read_text())
    assert verification['passed'] and summary['epochs_completed']==20
    snapshot=dict(recorded_at_utc=datetime.now(timezone.utc).isoformat(),training=summary,label_audit=labels,
                  data_audit=data,training_verification=verification,
                  evidence_sha256={p:sha256(ROOT/p) for p in [
                      'configs/disc_quality_20261122/protocol.json','runs/disc_quality_20261122/locator/run_summary.json',
                      'runs/disc_quality_20261122/justraigs_audit.json','runs/disc_quality_20261122/locator-data-audit.json',
                      'runs/disc_quality_20261122/training-verification.json',
                      'docs/progress/2026-11-21/research-results.json',
                      'docs/superpowers/plans/2026-11-22-optic-disc-quality-justraigs.md']})
    write_json(out/'startup-evidence.json',snapshot)
    first=summary['history'][0]['training_loss']
    last=summary['final_training_loss']
    duration=summary['elapsed_seconds']
    zh=f'''# 视盘局部质量实验：计划核查与首轮定位训练

2026 年 11 月 22 日 · [English](disc-experiment-startup.en.md) · [中文 PDF](disc-experiment-startup.zh.pdf)

## 当前结论

**首轮自动视盘定位训练已经完成：517 张照片，20 轮，340 次参数更新，固定第 20 轮权重。** 局部质量是否能帮助捕获历史漏判，仍须通过独立定位验收、真实照片配对、同图局部失焦和固定名额排序来检验。本轮完成了这些实验所需的样本冻结、原模型预测核验、标签审计及定位训练。

最新的[11 月 21 日研究报告](../2026-11-21/research-synthesis.zh.md)及其六份中英文主文件哈希与归档验证一致。此前两套疾病架构各有三个匹配种子；主分析使用第 2,400 次更新的权重。在同一批 **773 张 AIROGS 开发照片**、78 个复核名额下，E 不确定性、E 判阴优先、双模型判阴优先的平均名单外漏判分别为 27.3、12.7、7.3 张。E 指 EfficientNet-B0。这些数值评价名单外的历史错误，实际阅片后的最终错误还取决于阅片者判断。

此前全图质量信息未带来稳定增益。因此，[11 月 22 日实施计划](../../superpowers/plans/2026-11-22-optic-disc-quality-justraigs.md)先问局部信息是否被全图统计稀释，再决定疾病模型是否需要提高分辨率或加入视盘裁剪。这个实验顺序有依据。定位器负责找到视神经离开眼球的区域；自动清晰度指标测量像素表现；JustRAIGS 征象记录专家据以转诊的结构表现，三者应分别评价。

## 已冻结的分析人群

| 数据角色 | 照片数 | 本轮用途 |
|---|---:|---|
| AIROGS 模型验证 val | 767 | 设置疾病阈值，估计指标转换，拟合排序 |
| AIROGS 规则开发 boundary | 773 | 回顾性评价，含 380 阳性、393 阴性 |
| Chákṣu 项目训练子集 | 517 | 训练视盘中心与直径定位器 |

数据版本仍为 **expanded_20261113**。清单和 release 的 SHA-256 已核对。六套疾病预测先在原来的全部来源上按样本、来源、标签及关联组核验，再筛选 AIROGS；验证与开发的已知关联组无交叉。每个架构、种子用验证阴性分数的 95% 分位数（higher）设阈值，分数严格高于阈值判阳，质量分沿用 q_eyeq。预留疾病测试的本轮推理数为 **0**。

\\newpage

## 数据源调整与训练结果

AutoMorph 公开配置将训练目录记为 GAMMA_REFUGE/training，但没有可逐图核验的训练成员清单，尚无法完成与项目保护角色和几何验收集的关联核对。代码许可证为 Apache-2.0。REFUGE 的 Download 与 REFUGE2018 入口此次返回 HTTP 403。因此，本轮采用已审计的 Chákṣu 项目训练子集，并将这一调整写入冻结协议。该方案属于计划中独立轮廓训练路线的数据源调整。

517 张图全部来自 Chákṣu 官方 Train，且在项目清单中均为 train；没有使用项目 val、boundary 或 test 的 Chákṣu 照片。参考轮廓采用官方 **Disc/Majority** 多专家共识掩膜，前景值为 255。三个相机来源为 Remidio 426 张、Forus 47 张、Bosch 44 张。官方 ZIP 只按字节范围取得必要轮廓块，逐成员校验 CRC32，再保存输出 SHA-256；每幅掩膜尺寸与原照片一致。

这一子集有 517 个已知照片关联组，患者 ID 全部缺失。已知图像关联由既有数据审计排除；独立几何验收仍需对新照片及可用患者关系单独审计。相机比例偏向 Remidio，因此后续验收必须按相机报告失败与分母。

| 训练设置或记录 | 实际值 |
|---|---|
| 模型初始化 | 项目已校验的 ImageNet EfficientNet-B0 |
| 输入与目标 | 补边后 320×320；归一化中心及 log(D/320) |
| 训练预算 | 20 轮；每轮 17 次更新，共 340 次 |
| 图片抽取次数 | 10,340；每轮遍历同一 517 张训练图 |
| 优化器与损失 | AdamW；学习率与权重衰减均为 0.0001；Smooth L1 |
| 随机种子 | 20261122；无额外图像增强 |
| 批量与数值精度 | 有效批量 32；微批量 8 累积梯度；FP32 |
| 设备与耗时 | RTX 3060 Laptop GPU；{duration:.1f} 秒 |
| 首轮／末轮训练损失 | {first:.6f} ／ {last:.6f} |
| 权重选择 | 固定 epoch20.pt；未按验证结果挑选轮次 |

微批量设置适应本机 6 GB 显存，批归一化统计也按 8 张计算，因此不能将其解释为完整 32 张前向批量。训练损失反映训练样本上三项回归目标的拟合，并非外部定位精度或青光眼检出率。六张训练照片的逆变换推理检查均返回有效位置；其中一张中心偏差约为专家视盘直径的 0.55 倍，进一步说明应先做几何验收。

\\newpage

## JustRAIGS 标签审计与下一阶段

官方标签 CSV 为 9,205,084 字节，MD5 与 Zenodo 公布的值一致。实际表中有 **101,423 行：3,270 RG、98,153 NRG**；RG 表示达到青光眼转诊标准。各征象按官网规则解释：只纳入与最终 RG 分类一致的阅片者，征象分歧保留缺失，NRG 图上的零值不作为征象明确缺如。

**1,540 张分析照片均未建立可信的 JustRAIGS 匹配。** 官方表使用 TRAIN000000 一类标识，本地文件使用 EyePACS-TRAIN-RG-759 一类带类别的编号。现有元数据没有可验证的对应关系，数字尾号不能作为原图身份依据。标签表已取得，但可用征象数仍为 0。当前可交付的是匹配可行性与缺失审计；只取得 CSV 的本轮没有下载 JustRAIGS 图像压缩包。

下一阶段按以下顺序执行，保持本轮定位权重冻结。

1. **独立几何验收。** 取得并审计 Chákṣu 官方 Test 中至少 100 张有完整参考轮廓的可用图。至少 90% 有定位结果；全部验收图中至少 90% 的图，其边长 2D 裁剪覆盖至少 95% 专家视盘面积；成功定位图的中心误差除以专家直径的第 90 百分位不超过 0.5。当前该阶段待完成。
2. **冻结区域测量。** 在全部 767＋773 张图上保留定位与对照失败记录。视盘及非视盘裁剪同尺寸、同缩放，排除背景与裁剪边缘；完整指标冻结后才载入原有 26 对质量匹配病例的分组。配对病例使用此前验证选中权重定义，主敏感性实验继续固定疾病模型第 2,400 次更新。
3. **完成三个对照。** 真实照片估计局部清晰度与共同漏判的关联；同图两个位置以相同掩膜和模糊强度比较疾病分数变化；仅在 val 拟合错误排序，在全部 773 张开发图上精确取 78 张。原图复跑分数差须不超过 0.0001，再做正式失焦推理。缺定位的图保留在排序分母中。

视盘排序相对仅疾病分数，须平均多捕获至少 2 张历史漏判、配对 95% 区间下界高于 0、三个种子均不减少，且平均少捕获的误报不超过 1 张。几何验收通过后，排序达到该门槛，或真实配对和同图失焦的主效应区间同时支持预设方向，才进入更高分辨率与裁剪疾病模型的训练。本轮尚无这些效果的结果。

10 项工程测试已通过，覆盖完整标识、重复 ID、征象缺失与分歧、保护角色、坐标回转及空／切边掩膜。训练预算、权重哈希和旧报告哈希已复核。原始数据与历史报告保持原路径。

运行材料见[证据快照](startup-evidence.json)、[冻结协议](../../../configs/disc_quality_20261122/protocol.json)、[训练完成记录](../../../runs/disc_quality_20261122/locator/run_summary.json)和[标签审计](../../../runs/disc_quality_20261122/justraigs_audit.json)。
'''
    en=f'''# Optic-disc quality experiments: plan review and first locator training

November 22, 2026 · [中文](disc-experiment-startup.zh.md) · [English PDF](disc-experiment-startup.en.pdf)

## Current assessment

**The first automatic optic-disc locator completed 20 epochs and 340 optimizer updates on 517 photographs. Epoch 20 is frozen.** Whether local quality helps capture historical referral misses still requires independent geometry acceptance, matched photographs, local defocus, and equal-capacity ranking. This round completed sample freezing, archived disease-prediction verification, label auditing, and locator training.

The [November 21 synthesis](../2026-11-21/research-synthesis.en.md) and all six bilingual main files match their archived delivery hashes. Each disease architecture already has three matched seeds; the primary comparison uses update 2,400. On the same **773 AIROGS development photographs** with 78 review slots, mean misses outside the review list were 27.3 for E uncertainty, 12.7 for E negative-call priority, and 7.3 for two-model negative-call priority. E denotes EfficientNet-B0. These counts describe historical errors outside the selected list; final errors after review also depend on reader judgments.

Whole-image quality has not added a stable benefit. The [November 22 implementation plan](../../superpowers/plans/2026-11-22-optic-disc-quality-justraigs.md) therefore asks whether whole-image statistics dilute local information before investing in higher-resolution or disc-crop disease models. This order follows the existing evidence. A locator identifies where the optic nerve leaves the eye; sharpness metrics describe pixels; JustRAIGS features describe structural findings used by experts for referral. Each has a separate role.

## Frozen analysis population

| Data role | Photographs | Purpose |
|---|---:|---|
| AIROGS model validation, val | 767 | Disease thresholds, feature transformations, ranking fits |
| AIROGS rule development, boundary | 773 | Retrospective evaluation; 380 positives, 393 negatives |
| Chákṣu project-training subset | 517 | Disc center and diameter regression |

The release remains **expanded_20261113**. Manifest and release SHA-256 hashes were checked. All six disease-prediction sets were verified across their original sources by sample, source, label, and association group before filtering AIROGS. Known validation and development association groups do not cross roles. Each architecture and seed uses the validation-negative 95th percentile (higher) as its threshold, calls positive strictly above it, and retains q_eyeq as the whole-image quality score. This round performed **zero** reserved disease-test inferences.

\\newpage

## Source amendment and completed training

AutoMorph's public configuration names GAMMA_REFUGE/training, but provides no image-level training roster sufficient to audit overlap with protected project roles and geometry acceptance data. Its code license is Apache-2.0. REFUGE Download and REFUGE2018 endpoints returned HTTP 403 during this attempt. The frozen protocol records the resulting amendment: use the already-audited Chákṣu project-training subset for the independent contour-training route.

All 517 images belong to official Chákṣu Train and project train. No project val, boundary, or test Chákṣu photographs were used. Targets come from official **Disc/Majority** consensus masks, whose foreground is 255. Camera counts are Remidio 426, Forus 47, and Bosch 44. Only necessary annotation blocks were obtained from the official ZIP using exact HTTP ranges; each member's CRC32 and output SHA-256 were recorded. Every mask matches its photograph's dimensions.

There are 517 known photograph-association groups, with no available patient IDs. Existing image-association exclusions are inherited from the frozen release; new acceptance photographs and available patient relationships still need separate auditing. Because training is dominated by Remidio, geometry acceptance must report camera-specific denominators and failures.

| Setting or record | Actual value |
|---|---|
| Initialization | Project-verified ImageNet EfficientNet-B0 |
| Input and targets | Padded 320×320; normalized center and log(D/320) |
| Budget | 20 epochs; 17 updates per epoch, 340 total |
| Photograph draws | 10,340; the same 517 training images each epoch |
| Optimizer and loss | AdamW; learning rate and weight decay 0.0001; Smooth L1 |
| Seed | 20261122; no additional image augmentation |
| Batch and precision | Effective batch 32; microbatch 8 with accumulated gradients; FP32 |
| Device and time | RTX 3060 Laptop GPU; {duration:.1f} seconds |
| First / final training loss | {first:.6f} / {last:.6f} |
| Checkpoint rule | Fixed epoch20.pt; no validation-based epoch selection |

Microbatches accommodate the local 6 GB GPU. Batch-normalization statistics are also computed on eight images, so this is not equivalent to a full 32-image forward batch. Training loss measures fit to the three regression targets; it does not measure external localization accuracy or glaucoma detection. Original-coordinate inference checks returned valid locations on six training photographs; one center error was approximately 0.55 expert-disc diameters. Independent geometry acceptance remains necessary.

\\newpage

## JustRAIGS audit and next experiments

The official CSV is 9,205,084 bytes and matches Zenodo's published MD5. The actual table contains **101,423 rows: 3,270 RG and 98,153 NRG**. RG means referable glaucoma. Feature interpretation follows the official website: retain graders agreeing with the final RG decision, preserve unresolved feature disagreement as missing, and do not treat zero entries on NRG photographs as confirmed absence.

**None of the 1,540 analysis photographs has a verified JustRAIGS match.** Official labels use identifiers such as TRAIN000000; local filenames use class-specific identifiers such as EyePACS-TRAIN-RG-759. Existing metadata provide no verified crosswalk. Numeric suffixes cannot establish photograph identity. The CSV is available, but usable feature counts remain zero. The present finding is a feasibility and missingness audit; no JustRAIGS image archive was downloaded in this CSV-only round.

The next stages retain the frozen locator.

1. **Independent geometry acceptance.** Acquire and audit at least 100 usable official Chákṣu Test photographs with complete reference contours. At least 90% must yield locations; at least 90% of all acceptance images must have a 2D-wide crop covering at least 95% of expert-disc area; the 90th percentile of center error divided by expert diameter among successful locations must be at most 0.5. This stage is pending.
2. **Freeze regional measurements.** Retain localization and control failures on all 767+773 images. Disc and off-disc crops share dimensions and resizing, excluding background and crop edges. Load the original 26 matched case-control pairs only after complete measurements are frozen. Their groups retain the earlier validation-selected checkpoint definition; the main defocus experiment retains disease update 2,400.
3. **Run three controls.** Matched photographs estimate the association between local sharpness and shared misses. Defocus compares two locations using identical mask geometry and blur settings. Error ranking is fitted only on val and selects exactly 78 of all 773 development photographs. Original-image reruns must differ from archived scores by at most 0.0001 before formal defocus inference. Missing localizations remain in the ranking denominator.

Disc ranking must capture at least two additional historical misses on average versus disease scores alone, with a paired 95% interval above zero, no seed losing misses, and at most one fewer false positive captured on average. After geometry acceptance, either this ranking criterion or directional intervals supporting both matched-image and local-defocus primary effects permits subsequent higher-resolution and crop disease-model training. None of these effect estimates is available in this round.

Ten engineering tests passed, covering complete identifiers, duplicate IDs, missing and disputed features, protected roles, coordinate round trips, and empty or border masks. Training budget, checkpoint hashes, and previous report hashes were independently checked. Original data and historical report paths were preserved.

Artifacts: [evidence snapshot](startup-evidence.json), [frozen protocol](../../../configs/disc_quality_20261122/protocol.json), [completed training](../../../runs/disc_quality_20261122/locator/run_summary.json), and [label audit](../../../runs/disc_quality_20261122/justraigs_audit.json).
'''
    for lang,text in [('zh',zh),('en',en)]:
        (out/f'disc-experiment-startup.{lang}.md').write_text(text,encoding='utf-8')
    renders={}
    import pymupdf
    from PIL import Image, ImageOps, ImageDraw
    for lang in ('zh','en'):
        stem=f'disc-experiment-startup.{lang}'
        tex=out/f'{stem}.tex'
        subprocess.run(['pandoc',str(out/f'{stem}.md'),'-s','-t','latex','-o',str(tex),
                        '-V','mainfont=Cambria','-V','CJKmainfont=Microsoft YaHei','-V','monofont=Consolas',
                        '-V','fontsize=10pt','-V','geometry:margin=0.70in','-V','colorlinks=true'],cwd=out,capture_output=True,check=True)
        text=tex.read_text(encoding='utf-8')
        tex.write_text(text.replace('\\begin{document}','\\setCJKmonofont{Microsoft YaHei}\n\\begin{document}'),encoding='utf-8')
        for iteration in range(2):
            result=subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error',f'-output-directory={build}',str(tex)],cwd=out,capture_output=True)
            (build/f'{stem}-build{iteration}.log').write_bytes(result.stdout+result.stderr)
            result.check_returncode()
        shutil.copyfile(build/f'{stem}.pdf',out/f'{stem}.pdf')
        doc=pymupdf.open(out/f'{stem}.pdf')
        pages=[]
        for i,page in enumerate(doc):
            assert page.get_text().strip() and '\ufffd' not in page.get_text()
            path=build/f'page-{lang}-{i+1:02d}.png'
            page.get_pixmap(matrix=pymupdf.Matrix(1.6,1.6)).save(path)
            pages.append(path)
        sheet=Image.new('RGB',(len(pages)*640,930),'#dddddd')
        for i,path in enumerate(pages):
            thumb=ImageOps.contain(Image.open(path).convert('RGB'),(630,890))
            sheet.paste(thumb,(i*640+(640-thumb.width)//2,25))
            ImageDraw.Draw(sheet).text((i*640+10,5),f'{lang.upper()} page {i+1}',fill='black')
        sheet.save(build/f'contact-{lang}.jpg',quality=97)
        log=(build/f'{stem}-build1.log').read_text(errors='replace')
        warnings=[line for line in log.splitlines() if 'Overfull' in line or 'Missing character' in line]
        renders[lang]=dict(pages=len(pages),all_pages_rendered=True,layout_warnings=warnings,
                           artifact_sha256={suffix:sha256(out/f'{stem}.{suffix}') for suffix in ('md','tex','pdf')})
    write_json(out/'render-verification.json',renders)
    print(json.dumps(renders,indent=2))


if __name__=='__main__':
    main()
