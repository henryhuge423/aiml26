"""Publish completed disc experiments as bilingual Markdown, LaTeX, and reviewed PDFs."""
from datetime import datetime,timezone
import json
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()


def write_json(path,value):
    Path(path).write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')


def ci(value,digits=3):
    return f'{value[0]:.{digits}f}, {value[1]:.{digits}f}'


def main():
    run=ROOT/'runs/disc_quality_20261122/completion';out=ROOT/'docs/progress/2026-11-22';build=ROOT/'.build/disc-results-20261122'
    build.mkdir(parents=True,exist_ok=True)
    r=json.loads((run/'summary.json').read_text());assert r['status']=='complete'
    audit=json.loads((run/'geometry-association-audit.json').read_text());geo=r['geometry']['overall'];match=r['matched_cases']
    stress=r['stress'];ranking=r['ranking']['all_773'];sharp=r['sharpness_drop_difference']['sigma2']
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    import numpy as np
    names={'zh':['仅疾病分数','加全图 q','加全图指标','加预测视盘指标','加非视盘指标','q＋预测视盘指标'],
           'en':['Disease scores','+ whole-image q','+ whole-image metrics','+ predicted-disc metrics','+ off-disc metrics','q + predicted-disc metrics']}
    schemes=list(ranking)
    for lang in ('zh','en'):
        font=font_manager.FontProperties(fname='C:/Windows/Fonts/msyh.ttc').get_name() if lang=='zh' else 'DejaVu Sans'
        plt.rcParams.update({'font.family':font,'font.size':10,'axes.unicode_minus':False})
        fig,axes=plt.subplots(1,2,figsize=(8.4,2.6),layout='constrained')
        axes[0].bar([0,1],[100*geo['localized_fraction'],100*geo['coverage_fraction']],color=['#216b89','#b55d40'])
        axes[0].axhline(90,color='#4b4b4b',ls='--');axes[0].set_ylim(0,110)
        axes[0].set_xticks([0,1],['返回位置','裁剪覆盖合格'] if lang=='zh' else ['Location returned','Crop coverage passed'])
        axes[0].set_ylabel('比例（229 张验收图，%）' if lang=='zh' else '% of 229 acceptance images')
        cameras=list(r['geometry']['per_camera'])
        axes[1].bar(range(3),[r['geometry']['per_camera'][c]['normalized_center_error_p90'] for c in cameras],color='#b55d40')
        axes[1].axhline(.5,color='#4b4b4b',ls='--');axes[1].set_xticks(range(3),cameras)
        axes[1].set_ylabel('中心误差 / 专家直径：P90' if lang=='zh' else 'Center error / expert diameter: P90')
        for ax in axes:ax.spines[['top','right']].set_visible(False)
        fig.savefig(out/f'disc-geometry.{lang}.png',dpi=190);plt.close(fig)
        fig,axes=plt.subplots(1,2,figsize=(8.4,2.5),layout='constrained')
        x=match['point'];lo,hi=match['paired_95pct'];axes[0].errorbar(x,0,xerr=[[x-lo],[hi-x]],fmt='o',color='#216b89',capsize=4)
        axes[0].axvline(0,color='#888',ls='--');axes[0].set_yticks([])
        axes[0].set_title('26 对真实照片' if lang=='zh' else '26 matched photograph pairs')
        axes[0].set_xlabel('漏判减正确阳性：局部 log 清晰度' if lang=='zh' else 'Miss minus correct positive: local log sharpness')
        for i,model in enumerate(('e','r')):
            entry=stress[f'{model}_sigma2'];x=entry['mean'];lo,hi=entry['paired_95pct'];axes[1].errorbar(x,i,xerr=[[x-lo],[hi-x]],fmt='o',capsize=4,color='#216b89')
        axes[1].axvline(0,color='#888',ls='--');axes[1].set_yticks([0,1],['EfficientNet-B0','ResNet-50'])
        axes[1].set_title('强失焦：352 张合格阳性' if lang=='zh' else 'Strong defocus: 352 eligible positives')
        axes[1].set_xlabel('logit(非视盘) − logit(预测视盘)' if lang=='zh' else 'logit(off-disc) − logit(predicted disc)')
        for ax in axes:ax.spines[['top','right']].set_visible(False)
        fig.savefig(out/f'disc-real-and-defocus.{lang}.png',dpi=190);plt.close(fig)
        fig,ax=plt.subplots(figsize=(8.4,2.9),layout='constrained')
        for i,scheme in enumerate(schemes[1:]):
            entry=ranking[scheme];x=entry['fn_gain_vs_disease'];lo,hi=entry['fn_gain_paired_95pct'];ax.errorbar(x,i,xerr=[[x-lo],[hi-x]],fmt='o',capsize=4,color='#216b89')
            ax.scatter(list(entry['per_seed_fn_gain'].values()),np.full(3,i)+.14,s=22,facecolors='none',edgecolors='#b55d40')
        ax.axvline(0,color='#888',ls='--');ax.set_yticks(range(5),names[lang][1:]);ax.invert_yaxis()
        ax.set_xlabel('相对仅疾病分数：多捕获的历史漏判（78 张名额）' if lang=='zh' else 'Additional historical misses versus disease scores (78 slots)')
        ax.spines[['top','right']].set_visible(False)
        fig.savefig(out/f'disc-ranking.{lang}.png',dpi=190);plt.close(fig)
    tables={}
    for lang in ('zh','en'):
        header='| 方案 | 平均漏判捕获 | 平均误报捕获 | 平均精确率 AP |\n|---|---:|---:|---:|\n' if lang=='zh' else '| Scheme | Mean misses captured | Mean false positives captured | Mean AP |\n|---|---:|---:|---:|\n'
        tables[lang]=header+''.join(f'| {label} | {ranking[key]["mean_fn_captured"]:.2f} | {ranking[key]["mean_fp_captured"]:.2f} | {ranking[key]["mean_average_precision"]:.3f} |\n' for label,key in zip(names[lang],schemes))
    zh=f'''# 视盘局部质量与 JustRAIGS：完整实验结果

2026 年 11 月 22 日 · [English](disc-experiment-results.en.md) · [中文 PDF](disc-experiment-results.zh.pdf)

## 结论与实验完成情况

**本轮冻结方案不进入独立疾病测试或分辨率／视盘裁剪重训。** 独立定位验收未通过；在相同 78 张名额下，预测视盘指标平均比仅疾病分数少捕获 1 张历史漏判；真实照片的主要配对区间跨过 0。局部失焦有分数效应，但这一结果不足以支持当前定位方案的临床区域解释或后续疾病重训。

本轮的标签审计、独立几何验收、完整区域测量、同图局部失焦、真实照片配对、征象可用性及固定名额排序均已执行完成。数据不足的征象比较按预设规则给出描述性结果；几何、收益与重训门槛均已作出结论，没有等待中的计算任务。[首轮训练报告](disc-experiment-startup.zh.md)保留训练当时的状态，本报告给出后续全部结果。

疾病分析使用 **expanded_20261113** 的 AIROGS-light-v2：val 767 张用于阈值与排序拟合；boundary 773 张用于评价，含 380 张转诊阳性、393 张阴性、772 个已知关联组。主分析固定 EfficientNet-B0（E）与 ResNet-50（R）的三个种子 20261115、20261116、20261117，第 2,400 次更新；每个模型以验证阴性分数的 95% 分位数设阈值，高于阈值判阳。预留疾病测试推理数为 **0**。

## 独立几何验收：未通过

定位器用已审计的 517 张 Chákṣu 项目 train 照片和官方多数专家视盘轮廓完成 20 轮、340 次更新，固定第 20 轮。此次取得官方 Test 的全部 **336 张照片及轮廓**，按既有 SIFT／几何关联方法与 85,530 个历史唯一文件哈希审计；105 张有确认或未决关联，另 2 张为验收内重复，最终验收 **229 张**。这一步核对图像关联，患者 ID 仍未知。

![虚线分别是 90% 比例门槛与 0.5 个专家直径的中心误差门槛。](disc-geometry.zh.png){{width=98%}}

229/229 张返回位置，但只有 **169/229（73.8%）** 的完整裁剪覆盖至少 95% 专家视盘面积，低于 90% 门槛；中心误差／专家直径的第 90 百分位为 **0.828**，超过 0.5。Bosch／Forus／Remidio 的验收分母为 39／24／166，覆盖合格数为 32／16／121；5 张裁剪切边。因此，后续测量与失焦描述的是**预测区域的探索性结果**，不能视为已验证的视盘定位结果。

\\newpage

## 真实照片与同图局部失焦

全部 **1,540 张** 验证与开发图保留测量行；1,496 张同时有有效预测视盘与等尺寸非视盘区域，37 张缺少对照，7 张预测视盘裁剪的视野覆盖不足。两个局部区域缩到 128×128，统计亮度、绿色通道对比度与 log Laplacian 方差；全图沿用补边后 320×320 的历史算法。Laplacian 方差描述局部高频细节，取对数后较大值通常代表更高锐度，并非专家可判读性评分。

原有 26 对全图 q 匹配照片全部有主要指标。共同漏判减正确阳性的局部 log 锐度差为 **{match['point']:.3f} [{ci(match['paired_95pct'])}]**，未支持明确下降。共同漏判定义仍来自此前验证选中权重：至少两个匹配种子中 E、R 均判阴；局部失焦和排序主分析继续使用第 2,400 次更新。局部亮度、对比度、模型输入直径和非视盘锐度的配对平均差分别为 −0.030、−0.020、−1.15 像素、−0.206。

全部 380 张开发阳性中，共同漏判 26 张的局部锐度中位数为 −7.629，其余 354 张为 −7.893；共同漏判组全图 q 也较高。这与匹配病例的均值比较口径不同，表明小样本选择影响解释。阴性对照 26 张的局部锐度中位数为 −7.720，指标范围与两组阳性重叠。

![横线为 95% 配对重抽样区间。两面板单位不同；失焦正值表示预测视盘位置使分数下降更多。](disc-real-and-defocus.zh.png){{width=98%}}

同图失焦纳入 **729/773（94.3%）** 张照片，其中阳性 352/380、阴性 377/393。每张产生两位置×两强度四个变体；六套冻结权重共完成 **17,496 次变体推理**。圆形软掩膜的半径、权重总量与模糊强度一致。六模型各 16 张原图复跑与归档分数的最大绝对差均为 **0**；归一化在 CPU 上完成，并保留归档批次以匹配原流程。

强档 sigma=2 像素时，主效应 logit(非视盘失焦分数)−logit(预测视盘失焦分数)为 **E {stress['e_sigma2']['mean']:.3f} [{ci(stress['e_sigma2']['paired_95pct'])}]，R {stress['r_sigma2']['mean']:.3f} [{ci(stress['r_sigma2']['paired_95pct'])}]**。弱档 E／R 为 0.241／0.151，方向一致。但强档预测视盘区域的实际 log 锐度下降还多 **{sharp['mean']:.3f} [{ci(sharp['paired_95pct'])}]**，加上定位验收失败，结论只能描述相同高斯设置下的预测区域效应。

强档 E 在三个种子中，预测视盘／非视盘失焦后的阳转阴为 18/12、31/19、31/13 张；对应分母是原来判阳的 308、313、305 张合格阳性。377 张合格阴性的失焦后误报为 21/18、19/18、14/17 张，原始误报为 17、22、17 张。

\\newpage

## 固定 78 张名额：没有局部质量增益

主模型始终为 E，疾病阈值固定。错误风险基线用阈值中心化的疾病对数几率 z、abs(z) 和 z²；分别加入 q_eyeq、全图三指标、预测视盘三指标、非视盘三指标及 q＋预测视盘指标。中位数填补、标准化和 C=1 逻辑回归全部仅在 val 拟合，目标是任一转诊错误。所有方案都在完整 773 张开发图中排序，平分按样本 ID 取先后，精确取 78 张。

{tables['zh']}

平均精确率 AP 衡量风险排序对全部历史错误的识别，不只评价 78 张名单。表中漏判捕获数以 380 张参考阳性为背景，误报捕获以 393 张参考阴性为背景；这些是被列入名单的历史错误，尚不等于实际阅片全部纠正。

![实心点为三种子平均差，横线为共享关联组重抽样区间，空心点为各个种子。](disc-ranking.zh.png){{width=98%}}

预测视盘指标相对基线的漏判捕获差为 **−1.00 [−3.00, +1.67] 张**，三种子分别 **−1、−5、+3**；误报捕获平均差为 −0.33 张。相对全图／非视盘指标的漏判差为 +1.00 [−1.67, +2.67]／+1.33 [−2.00, +3.67]，均未明确胜过对照。已有 q 时再加预测视盘指标为 **−1.00 [−3.00, +2.00]**。

20 张开发图缺少有效区域配对，其中 13 张阳性、0 张共同漏判；它们仍保留在主排序分母中。在两区域有效的 753 张图上，以同一验证拟合模型、76 张名额比较，预测视盘方案相对基线平均差为 **−1.33 [−3.33, +1.67]**，未改变判断。

所有排序方案与种子共享 **2,000 次关联组重抽样**；每次按抽样照片数向上取整 10% 名额，再等权平均三个种子。区间取 2.5% 和 97.5% 分位数，描述当前开发样本变异，保持已训练种子和验证拟合固定。真实配对以完整配对及其关联组为单位重抽样。

\\newpage

## JustRAIGS 征象：完成可用性评价

官方 CSV 的 MD5 校验通过，实际有 101,423 行。首轮仅按文件完整标识无法连接本地重编号照片；此次从既有**已确认同图的关联边**恢复官方 TRAIN 标识，并复核原图与本地文件哈希。得到 10 张候选，2 张因共享官方标识被隔离，最终 **8 张 boundary 阳性**匹配、1,530 张未匹配、2 张重复未决；不存在新发现的跨 val／boundary 同眼关联。

按官网规则仅用与最终 RG 分类一致的阅片者，保留征象分歧和缺失。预设“上或下盘缘异常”在 6 张中明确存在、0 张明确缺如、2 张缺失；两组各 20 个关联组的门槛没有满足。其他十项征象也没有可报告比较区间的分层，已保存各自原始分母和缺失数。本轮征象结论是**匹配可行性与描述性记录**，不推断哪种征象导致漏判或失焦敏感。

8 张匹配阳性的 q 中位数为 0.615、共同漏判比例为 1/8；372 张未成功匹配阳性的相应值为 0.582、25/372。匹配病例来自已有原图审计范围，并非代表性抽样；本轮没有为了扩大样本再取得 JustRAIGS 图像压缩包。

## 按预设门槛关闭本轮实验

| 判定项目 | 结果 |
|---|---|
| 独立几何验收 | 未通过覆盖率与中心误差门槛 |
| 78 名额排序收益 | 未达到平均多捕获 2 张、区间下界为正、三种子不减少的要求 |
| 真实配对＋失焦机制证据 | 真实配对区间跨 0；模拟效应也受定位与实际锐度剂量差影响 |
| JustRAIGS 主要征象比较 | 已完成描述性审计；缺少明确缺如对照组 |
| 当前方案进入疾病重训或独立疾病测试 | 不进入 |

训练、审计、测量、推理、分析与复核全部完成。**本轮不把训练完成或模拟效应当作局部分支有效的证据。** 若另设定位或高分辨率方案，应使用新协议和未用过的几何验收数据；这不属于当前冻结方案的待执行步骤。

25 项测试通过。配置、权重、逐图记录、排序分数、原图复跑、共享重抽样权重及命令已归档；核心分母和区间可从逐图数据复算。历史训练报告和数据管线路径保留。[完整机器结果](../../../runs/disc_quality_20261122/completion/summary.json) · [逐图排序](../../../runs/disc_quality_20261122/completion/ranking_scores.csv) · [冻结配置](../../../configs/disc_quality_20261122/protocol.json)。
'''
    en=f'''# Optic-disc quality and JustRAIGS: completed experiments

November 22, 2026 · [中文](disc-experiment-results.zh.md) · [English PDF](disc-experiment-results.en.pdf)

## Conclusion and completion

**This frozen approach does not advance to independent disease testing or resolution/disc-crop retraining.** Independent localization failed acceptance. With the same 78 slots, predicted-disc metrics captured one fewer historical miss on average than disease scores alone. The primary matched-photograph interval crossed zero. Local defocus changed scores, but does not establish an anatomical regional benefit for the current locator or support disease retraining.

Label auditing, independent geometry acceptance, complete regional measurement, paired defocus, matched photographs, feature availability, and equal-capacity ranking have all been executed. Data-limited feature comparisons received their prespecified descriptive conclusions. Geometry, benefit, and retraining decisions are closed, with no pending computations. The [first training report](disc-experiment-startup.en.md) preserves the initial snapshot; this report presents the completed follow-through.

Disease analyses use AIROGS-light-v2 from **expanded_20261113**: 767 val photographs for thresholds and ranking fits, and 773 boundary photographs for evaluation, including 380 referable positives, 393 negatives, and 772 known association groups. Primary analyses retain EfficientNet-B0 (E) and ResNet-50 (R), seeds 20261115–20261117, at update 2,400. Each threshold is the validation-negative 95th percentile; scores strictly above it are positive. Reserved disease-test inference remains **zero**.

## Independent geometry acceptance failed

The locator completed 20 epochs and 340 updates on 517 audited Chákṣu project-train photographs and official majority-expert contours, freezing epoch 20. All **336 official Test photographs and contours** were acquired. The existing SIFT/geometric association method screened 85,530 historical unique file hashes; 105 photographs had confirmed or unresolved associations and two were acceptance duplicates, leaving **229** eligible images. This is an image-association audit; patient IDs remain unknown.

![Dashed lines show the 90% proportion and 0.5 expert-diameter center-error criteria.](disc-geometry.en.png){{width=98%}}

All 229 images returned locations, but only **169/229 (73.8%)** had an intact crop covering at least 95% of expert-disc area, below the required 90%. The 90th percentile of center error divided by expert diameter was **0.828**, above 0.5. Bosch/Forus/Remidio denominators were 39/24/166, with 32/16/121 adequate crops and five cut crops overall. Subsequent measurements and defocus therefore describe **exploratory predicted-region results**, rather than validated anatomical disc locations.

\\newpage

## Matched photographs and paired local defocus

All **1,540** validation/development measurement rows were retained. Both equal-size regions were usable in 1,496 images; 37 lacked a control, and seven predicted-disc crops had inadequate field coverage. Local crops were resized to 128×128 for luminance, green-channel contrast, and log Laplacian variance; whole-image measurements retained the historical padded 320×320 method. Laplacian variance describes high-frequency detail; larger logged values generally indicate greater sharpness, rather than expert assessability.

All 26 original whole-image-q matched pairs had the primary metric. Shared misses minus correct positives had a local log-sharpness difference of **{match['point']:.3f} [{ci(match['paired_95pct'])}]**, without a clear decrease. Shared misses retain the earlier validation-selected definition: E and R both negative in at least two matched seeds. Defocus and ranking retain update 2,400. Mean paired differences in local luminance, contrast, input-space diameter, and off-disc sharpness were −0.030, −0.020, −1.15 pixels, and −0.206.

Across all 380 development positives, the 26 shared misses had median local sharpness −7.629, versus −7.893 in the other 354; their whole-image q was also higher. This population comparison differs from the matched-pair mean and shows why selection matters. The 26 negative controls had median local sharpness −7.720 and overlapped both positive groups in range.

![Bars show paired 95% bootstrap intervals. Panels have different units; positive defocus effects mean a greater score decrease at the predicted-disc location.](disc-real-and-defocus.en.png){{width=98%}}

Defocus included **729/773 (94.3%)** photographs: 352/380 positives and 377/393 negatives. Two locations and two strengths produced four variants per image; six frozen checkpoints completed **17,496 variant inferences**. Circular soft masks shared radius, total weight, and Gaussian settings. Each model's 16 original-image anchors exactly matched archived scores, with maximum difference **zero**. CPU normalization and archived batch membership preserved the original inference procedure.

At sigma=2 pixels, logit(off-disc score)−logit(predicted-disc score) was **E {stress['e_sigma2']['mean']:.3f} [{ci(stress['e_sigma2']['paired_95pct'])}], R {stress['r_sigma2']['mean']:.3f} [{ci(stress['r_sigma2']['paired_95pct'])}]**. Weak effects were E/R 0.241/0.151, with the same direction. However, the strong predicted-disc region also lost **{sharp['mean']:.3f} [{ci(sharp['paired_95pct'])}]** more actual log sharpness. Together with failed geometry acceptance, this supports only a predicted-region effect under equal Gaussian settings.

Strong E defocus caused predicted-disc/off-disc positive-to-negative transitions of 18/12, 31/19, and 31/13, with denominators 308, 313, and 305 originally positive eligible referable images. Among 377 eligible reference negatives, post-defocus false positives were 21/18, 19/18, and 14/17; original counts were 17, 22, and 17.

\\newpage

## Exactly 78 slots: no local-quality gain

E and its disease threshold remain fixed. Baseline error risk uses threshold-centered disease log odds z, abs(z), and z². Alternatives add q_eyeq, three whole-image metrics, three predicted-disc metrics, three off-disc metrics, or q plus predicted-disc metrics. Median imputation, scaling, and C=1 logistic regression use val only, targeting any referral error. Every method ranks all 773 development images and selects exactly 78, breaking ties by sample ID.

{tables['en']}

Average precision (AP) measures identification of all historical errors across the risk ordering. Misses are considered against 380 reference positives and false positives against 393 negatives. Captured historical errors are list entries, not proof that readers will correct every case.

![Solid points show three-seed mean differences, bars shared-group bootstrap intervals, and hollow points the individual seeds.](disc-ranking.en.png){{width=98%}}

Predicted-disc metrics changed misses captured by **−1.00 [−3.00, +1.67]**, with seed differences **−1, −5, +3**; mean false-positive capture changed by −0.33. Differences versus whole-image/off-disc metrics were +1.00 [−1.67, +2.67]/+1.33 [−2.00, +3.67], without a clear advantage. Adding predicted-disc metrics when q was already present gave **−1.00 [−3.00, +2.00]**.

Twenty development images lacked a usable region pair, including 13 positives and no shared misses; all remained in the primary denominator. Restricting evaluation to 753 images with both regions, while retaining the same validation fits and selecting 76 images, gave predicted-disc minus baseline **−1.33 [−3.33, +1.67]**, preserving the conclusion.

All methods and seeds share **2,000 association-group resamples**. Each resample selects the ceiling of 10% of its photo count, then averages the three fixed seeds equally. Intervals use the 2.5th and 97.5th percentiles and describe current development-sample variation, keeping trained seeds and validation fits fixed. Matched-photograph resampling preserves complete pairs and connections through either member's association group.

\\newpage

## JustRAIGS features: availability assessment completed

The official CSV passed MD5 verification and contains 101,423 rows. The initial filename-only join could not connect local renamed images. This round recovered official TRAIN identifiers through **previously confirmed same-photo association edges**, rechecking original and local file hashes. Ten candidate photographs yielded **eight matched boundary positives** after two sharing an official identifier were isolated; 1,530 remained unmatched and two ambiguous duplicates. No new fellow-eye link crossed val/boundary roles.

Official rules retain graders agreeing with final RG and preserve feature disagreements and missingness. The primary superior-or-inferior rim abnormality was present in six images, explicitly absent in zero, and missing in two. The required 20 association groups per stratum were unavailable. None of the ten other features supported a comparison interval; raw denominators and missing counts were saved. This round establishes **matching feasibility and descriptive availability**, without attributing misses or defocus sensitivity to a specific feature.

Matched positives had median q 0.615 and shared-miss fraction 1/8; the 372 positives without a successful match had q 0.582 and fraction 25/372. Matches reflect the scope of existing original-image audits rather than representative sampling. No additional JustRAIGS image archive was acquired to expand this round.

## Close the experiment using the prespecified criteria

| Decision | Outcome |
|---|---|
| Independent geometry | Failed crop coverage and center-error criteria |
| Benefit with 78 slots | Failed two additional mean misses, positive interval, and no losing seed |
| Matched-image plus defocus mechanism | Matched interval crosses zero; simulated effect also depends on geometry and actual sharpness dose |
| Primary JustRAIGS feature comparison | Descriptive audit complete; no explicitly absent control stratum |
| Disease retraining or independent disease testing | Do not advance this frozen approach |

Training, acquisition, auditing, measurement, inference, analysis, and checks are complete. **Training completion and a simulated effect do not establish a useful local disease branch.** A different locator or resolution approach would need a new protocol and unused geometry acceptance data; it is not a pending step of this frozen experiment.

Twenty-five tests passed. Configuration, checkpoints, per-image data, risk scores, original reruns, shared bootstrap weights, and commands are archived. Core denominators and intervals can be recomputed. Historical training reports and pipeline paths were preserved. [Machine-readable results](../../../runs/disc_quality_20261122/completion/summary.json) · [Per-image ranking](../../../runs/disc_quality_20261122/completion/ranking_scores.csv) · [Frozen configuration](../../../configs/disc_quality_20261122/protocol.json).
'''
    for lang,text in [('zh',zh),('en',en)]:
        (out/f'disc-experiment-results.{lang}.md').write_text(text,encoding='utf-8')
    import pymupdf
    from PIL import Image,ImageOps,ImageDraw
    renders={}
    for lang in ('zh','en'):
        stem=f'disc-experiment-results.{lang}';tex=out/f'{stem}.tex'
        subprocess.run(['pandoc',str(out/f'{stem}.md'),'-s','-t','latex','-o',str(tex),'-V','mainfont=Cambria','-V','CJKmainfont=Microsoft YaHei',
                        '-V','monofont=Consolas','-V','fontsize=10pt','-V','geometry:margin=0.65in','-V','colorlinks=true'],cwd=out,capture_output=True,check=True)
        source=tex.read_text(encoding='utf-8').replace('\\begin{figure}','\\begin{figure}[H]')
        source=source.replace('\\begin{document}','\\usepackage{float}\n\\setCJKmonofont{Microsoft YaHei}\n'+('\\renewcommand{\\figurename}{图}\n' if lang=='zh' else '')+'\\begin{document}')
        tex.write_text(source,encoding='utf-8')
        for iteration in range(2):
            p=subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error',f'-output-directory={build}',str(tex)],cwd=out,capture_output=True)
            (build/f'{stem}-build{iteration}.log').write_bytes(p.stdout+p.stderr);p.check_returncode()
        shutil.copyfile(build/f'{stem}.pdf',out/f'{stem}.pdf');doc=pymupdf.open(out/f'{stem}.pdf');pages=[]
        for i,page in enumerate(doc):
            assert page.get_text().strip() and '\ufffd' not in page.get_text()
            path=build/f'page-{lang}-{i+1:02d}.png';page.get_pixmap(matrix=pymupdf.Matrix(1.7,1.7)).save(path);pages.append(path)
        for start in range(0,len(pages),4):
            sheet=Image.new('RGB',(1600,2180),'#dddddd')
            for i,path in enumerate(pages[start:start+4]):
                thumb=ImageOps.contain(Image.open(path).convert('RGB'),(780,1040));x=(i%2)*800+(800-thumb.width)//2;y=(i//2)*1090+25
                sheet.paste(thumb,(x,y));ImageDraw.Draw(sheet).text((x,y-20),f'{lang.upper()} page {start+i+1}',fill='black')
            sheet.save(build/f'contact-{lang}-{start//4+1}.jpg',quality=97)
        log=(build/f'{stem}-build1.log').read_text(errors='replace')
        renders[lang]=dict(pages=len(pages),all_pages_rendered=True,layout_warnings=[x for x in log.splitlines() if 'Overfull' in x or 'Missing character' in x],
                          artifact_sha256={suffix:sha256(out/f'{stem}.{suffix}') for suffix in ('md','tex','pdf')})
    write_json(out/'completion-render-verification.json',renders)
    write_json(out/'completed-experiment-evidence.json',dict(completed_at_utc=datetime.now(timezone.utc).isoformat(),decisions=r['decisions'],
               result_sha256=sha256(run/'summary.json'),protocol_sha256=r['protocol_sha256'],
               outputs_sha256={p.name:sha256(p) for p in run.iterdir() if p.suffix in ('.json','.csv','.npz')},
               report_figures_sha256={p.name:sha256(p) for p in out.glob('disc-*.png')},protected_test_inference=0))
    print(json.dumps(renders,indent=2))


if __name__=='__main__':main()
