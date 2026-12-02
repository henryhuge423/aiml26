"""Write and render bilingual results for matched native-detail requests."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pymupdf
from PIL import Image,ImageOps,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/native_roi_20261202'
OUT=ROOT/'docs/progress/2026-12-02/native-resolution-request'
BUILD=ROOT/'.build/native_roi_20261202/report'
SCOPE='publication_evaluation'
MANIFEST=ROOT/'data/prepared/native_roi_20261202/manifest.csv'
LABELS={
    'joint_value':('联合收益分配','Joint value'),
    'staged_value':('先病例后分辨率','Case then resolution'),
    'uncertainty':('不确定性分配','Uncertainty'),
    'quality':('低质量优先：教师','Poor quality first: teacher'),
    'distilled_quality':('低质量优先：蒸馏','Poor quality first: distilled'),
    'random':('随机分配','Random'),
    'native_task_value':('原生信息：任务收益','Native: task value'),
    'native_uncertainty':('原生信息：不确定性','Native: uncertainty'),
    'low_same_cases':('同病例低分辨率','Low: same cases')}


def find(summary,policy,fraction=None):
    return next(r for r in summary['totals'] if r['scope']==SCOPE and r['policy']==policy and r['fraction']==fraction)


def dual(summary,policy,c=.6,b=.3):
    return next(r for r in summary['totals'] if r['scope']==SCOPE and r['policy']==policy and r['read_fraction']==c and r['native_fraction']==b)


def figures(single,two,training):
    records=pd.read_csv(RUN/'request-decisions.csv',keep_default_na=False)
    records=records[records.scope.eq(SCOPE)&records.fraction.eq(1)]
    pivot=records.pivot(index='actual_source_sha256',columns='policy',values='prediction')
    y=records.drop_duplicates('actual_source_sha256').set_index('actual_source_sha256').label.reindex(pivot.index)
    benefit=((pivot.low_same_cases>.5)!=y)&((pivot.native_task_value>.5)==y)
    manifest=pd.read_csv(MANIFEST,keep_default_na=False,low_memory=False)
    candidates=manifest[manifest.actual_source_sha256.isin(pivot.index[benefit])&~manifest.locator_fallback.astype(bool)]
    if candidates.empty:candidates=manifest[~manifest.locator_fallback.astype(bool)]
    example=candidates.sort_values('disc_diameter_native',ascending=False).iloc[0]
    for lang in ['zh','en']:
        zh=lang=='zh'
        plt.rcParams.update({'font.family':'Microsoft YaHei' if zh else 'DejaVu Sans','font.size':9,'axes.unicode_minus':False})
        fig,ax=plt.subplots(figsize=(10,1.8),layout='constrained')
        ax.set_xlim(0,10);ax.set_ylim(0,2);ax.axis('off')
        boxes=[(.1,1.1,2.2,.65),(3.05,1.1,3.1,.65),(7,1.1,2.8,.65),
            (3.05,.05,3.1,.65),(7,.05,2.8,.65)]
        texts=['全图缩略图 320\n全图判断与可得描述','预测局部解读收益\n预测新增像素收益','选择病例与数据包\n固定调用及数据预算',
            '低分辨率局部读取\n1 次模型调用，0 新像素包','原生视盘局部读取\n1 次调用，1 个原生包'] if zh else [
            '320-pixel thumbnail\nGlobal score and descriptors','Forecast local-read benefit\nForecast additional-pixel benefit',
            'Select cases and packets\nFixed call and data capacities','Low-resolution local read\n1 reader call, 0 native packets',
            'Native optic-disc read\n1 call, 1 native packet']
        for (x,y0,w,h),t in zip(boxes,texts):
            ax.add_patch(plt.Rectangle((x,y0),w,h,facecolor='#e5f0eb',edgecolor='#176c5b',linewidth=1.3))
            ax.text(x+w/2,y0+h/2,t,ha='center',va='center',fontsize=8)
        for a,b in [((2.3,1.43),(3,1.43)),((6.15,1.43),(6.95,1.43)),((4.6,1.05),(4.6,.73)),((8.4,1.05),(8.4,.73))]:
            ax.annotate('',xy=b,xytext=a,arrowprops={'arrowstyle':'->','color':'#176c5b','lw':1.4})
        fig.savefig(OUT/f'workflow.{lang}.png',dpi=200);plt.close(fig)
        fig,axes=plt.subplots(1,3,figsize=(9.5,3.2),layout='constrained')
        for ax,key,title in zip(axes,['global_path','low_path','native_path'],
            ['全图 320','同范围低分局部包','原图提取的局部包'] if zh else ['320-pixel global image','Matching low-resolution crop','Crop from original pixels']):
            with Image.open(ROOT/example[key]) as im:ax.imshow(im)
            ax.set_title(title);ax.axis('off')
        fig.savefig(OUT/f'pixel-example.{lang}.png',dpi=200);plt.close(fig)
        fig,ax=plt.subplots(figsize=(9.5,3.3),layout='constrained')
        for policy,color in [('native_task_value','#176c5b'),('native_uncertainty','#b69567'),('low_same_cases','#7b80ad')]:
            rows=[r for r in single['totals'] if r['scope']==SCOPE and r['policy']==policy]
            rows=sorted(rows,key=lambda r:r['fraction'])
            ax.plot([r['reader_calls'] for r in rows],[r['errors'] for r in rows],marker='o',lw=2,color=color,label=LABELS[policy][0 if zh else 1])
        ax.set_xlabel('额外局部模型调用次数' if zh else 'Additional local-reader calls')
        ax.set_ylabel('分类错误数' if zh else 'Classification errors')
        ax.grid(axis='y',alpha=.2);ax.spines[['top','right']].set_visible(False);ax.legend(frameon=False)
        fig.savefig(OUT/f'pixel-budget.{lang}.png',dpi=200);plt.close(fig)
        fig,ax=plt.subplots(figsize=(9.5,3.4),layout='constrained')
        budgets=[(.3,.1),(.6,.1),(.6,.3),(.6,.6),(1,.1),(1,.3),(1,.6)]
        positions=np.arange(len(budgets))
        for k,(policy,color) in enumerate([('joint_value','#176c5b'),('staged_value','#7b80ad'),('uncertainty','#b69567')]):
            ax.bar(positions+(k-1)*.24,[dual(two,policy,c,b)['errors'] for c,b in budgets],width=.23,
                color=color,label=LABELS[policy][0 if zh else 1])
        ax.set_xticks(positions,[f'{int(100*c)} / {int(100*b)}' for c,b in budgets])
        ax.set_xlabel('调用比例 / 原生包比例（%）' if zh else 'Reader calls / native packets (%)')
        ax.set_ylabel('分类错误数' if zh else 'Classification errors')
        ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.2);ax.legend(frameon=False,ncol=3,fontsize=8)
        fig.savefig(OUT/f'two-budgets.{lang}.png',dpi=200);plt.close(fig)
        curve=json.loads((RUN/'reader/validation-summary.json').read_text())['curve']
        fig,ax=plt.subplots(figsize=(9.5,2.8),layout='constrained')
        for resolution,color,label in [('native','#176c5b','原生包' if zh else 'Native crop'),('low','#7b80ad','低分局部包' if zh else 'Low-resolution crop')]:
            scores=[np.mean([r['brier'] for r in item['records'] if r['resolution']==resolution]) for item in curve]
            ax.plot([r['update'] for r in curve],scores,marker='o',lw=2,color=color,label=label)
        ax.axvline(training['selected_update'],color='#777',linestyle='--',label='所选更新' if zh else 'Selected update')
        ax.set_xlabel('新增训练更新' if zh else 'Additional training updates')
        ax.set_ylabel('验证来源平均 Brier' if zh else 'Source-mean validation Brier')
        ax.grid(alpha=.2);ax.spines[['top','right']].set_visible(False);ax.legend(frameon=False,fontsize=8)
        fig.savefig(OUT/f'training.{lang}.png',dpi=200);plt.close(fig)
    return dict(sample_id=example.sample_id,source=example.source,original_width=int(example.original_width),
        original_height=int(example.original_height),disc_native=float(example.disc_diameter_native),disc_thumbnail=float(example.disc_diameter_320))


def markdown(single,two,training,verified,example):
    base=find(single,'primary')
    full=find(single,'native_task_value',1)
    low=find(single,'low_same_cases',1)
    joint=dual(two,'joint_value')
    stage=dual(two,'staged_value')
    uncertain=dual(two,'uncertainty')
    sources=pd.DataFrame(single['source_records'])
    sources=sources[sources.scope.eq(SCOPE)&sources.fraction.eq(1)]
    src=sources.pivot(index='source',columns='policy',values='errors')
    src['images']=sources.drop_duplicates('source').set_index('source').images
    rows=pd.read_csv(MANIFEST,keep_default_na=False,low_memory=False)
    public=set(rows.loc[rows.role.eq('publication_evaluation'),'actual_source_sha256'])
    disease=set(rows.loc[rows.role.eq('disease_evaluation'),'actual_source_sha256'])
    overlap=len(public&disease)
    for lang in ['zh','en']:
        zh=lang=='zh'
        pair=next(r for r in two['paired'] if r['scope']==SCOPE and r['comparison']=='staged_value' and r['read_fraction']==.6 and r['native_fraction']==.3)
        interval='['+', '.join(f'{100*x:.2f}' for x in pair['interval_95'])+']'
        table=['| 分配策略 | 错误 | 漏判 / 误报 |' ,'|---|---:|---:|'] if zh else ['| Allocation | Errors | Misses / false positives |','|---|---:|---:|']
        for policy in ['joint_value','staged_value','uncertainty','distilled_quality','quality','random']:
            r=dual(two,policy)
            table.append(f'| {LABELS[policy][0 if zh else 1]} | {r["errors"]} | {r["fn"]} / {r["fp"]} |')
        source_table=['| 来源 | 图数 | 全图＋低分 ROI | 全图＋原生 ROI |','|---|---:|---:|---:|'] if zh else ['| Source | Images | Global + low ROI | Global + native ROI |','|---|---:|---:|---:|']
        for source,r in src.sort_values('images',ascending=False).iterrows():
            source_table.append(f'| {source} | {int(r.images)} | {int(r.low_same_cases)} | {int(r.native_task_value)} |')
        table_text='\n'.join(table)
        source_table_text='\n'.join(source_table)
        protocol=json.loads((RUN/'request-training-summary.json').read_text())
        chosen=protocol['selected_risk']
        gain=base['errors']-joint['errors']
        info=low['errors']-full['errors']
        count=len(public)
        if zh:
            content=f'''# 按诊断价值分配原生视盘信息与模型调用

2026 年 12 月 2 日 · 多来源回顾性实验

## 从画质评分推进到可请求的诊断信息

本轮任务是青光眼二分类筛查：阳性采用各来源公开的青光眼或可转诊青光眼标签，阴性采用对应的对照标签。全图缩小到 320 像素后，视盘可能只剩几十个像素；原始照片仍保存着更细的盘缘、视杯和血管结构。设备可以保留原图、先发送缩略图，再按诊断价值请求视盘局部包。局部模型调用和新增像素分别计入预算。

在 **{count:,} 张、{len(src)} 个来源**的扩展评价图上，调用上限对应 **{joint['reader_calls']:,} 次局部读取**、**{joint['native_requests']:,} 个原生包**。联合分配取得 **{joint['errors']:,} 个错误**，全图基础判断为 **{base['errors']:,} 个**，相差 {gain:+,} 个。相同预算的两阶段收益分配为 {stage['errors']:,} 个，不确定性分配为 {uncertain['errors']:,} 个。

![缩略图可得信息预测两类收益，再分配病例、模型调用和原生包。](workflow.zh.png){{width=99%}}

{table_text}

两阶段方案与联合方案共享同一收益预测器、候选病例和诊断模型；前者先选病例再选分辨率。联合相对两阶段的错误率差为 {100*pair['error_rate_delta']:+.2f} 个百分点，按图像关联组配对重采样的 95% 区间为 **{interval}**。

\\newpage

## 新增原生像素带来了多少信息

两种局部包取自同一张实际源照片、同一物理范围，均显示为 320×320，使用同一个 ResNet-50 和同一个概率组合。原生包从原图取得细节；低分包从已经收到的全图缩略图取得对应区域。训练时两种包各有一半的抽样机会。

![相同范围的两种局部包；例图来自 {example['source']}，源图 {example['original_width']}×{example['original_height']}。原图与缩略图的预测视盘直径约为 {example['disc_native']:.0f} 与 {example['disc_thumbnail']:.0f} 像素。包内视盘显示约 160 像素；低分包的放大不会恢复已丢失的细节。](pixel-example.zh.png){{width=99%}}

全部病例追加一次相同的局部读取时，全图＋低分包产生 **{low['errors']:,} 个错误**，全图＋原生包为 **{full['errors']:,} 个**，原生信息相差 **{info:+,} 个**。这项配对比较保持局部模型和显示范围一致，直接测量原始像素供给的诊断作用。

![同病例、同额外模型调用下的原生与低分辨率补充；每个点使用完整 {count:,} 张扩展评价图。](pixel-budget.zh.png){{width=99%}}

\\newpage

## 分别配置数据与计算资源

低分包可从已有缩略图生成，消耗一次局部模型调用。原生包消耗同样的一次调用，并额外请求 320×320×3 个 8 位像素，即每包 **307,200 字节原始 RGB 数据**。主要配置的额外原生负载为 {joint['additional_raw_rgb_bytes']/1024**2:.1f} MiB，共同缩略图另计。该实验衡量固定原始像素负载；PNG/JPEG 编码尺寸另存于裁剪记录。

收益预测器分别估计低分局部解读收益和原生局部解读收益；二者之差表示增加原始细节的收益。在调用与原生包两个限制下，联合方案为每个病例分配“维持全图判断、低分局部读取、原生局部读取”中的一个选项。

![七种调用与原生包配置；同一组横坐标中的策略具有相同资源消耗。](two-budgets.zh.png){{width=99%}}

完整预算、来源和逐图结果分别保存在运行目录中的 `resolution-budget-results.csv`、`request-source-results.csv` 和 `resolution-budget-decisions.csv`。所有分配前特征都来自缩略图、原图尺寸或已有全图描述；原生局部分数仅在所选分配的最终判断中使用。

\\newpage

## 多来源训练与已有数据的用途

疾病训练池包含 **15,480 张实际源照片、15 个来源**。验证使用 **2,046 张图**。训练从已有全图 ResNet-50 的第 2,400 次更新初始化，新增 **{training['final_update']:,} 次更新**；根据两种分辨率的来源平均验证 Brier 分数，选择 **新增第 {training['selected_update']:,} 次更新**。Brier 分数是预测概率与真实二元标签差的平方平均，越低表示概率预测越准确。

![局部读者完整训练曲线；虚线标出选择的 checkpoint，最后更新单独保留。](training.zh.png){{width=99%}}

Chákṣu 的 414 张训练和 103 张验证轮廓支持冻结的视盘定位器。FIQS 的已有连续质量教师、EyeQ 的有序等级教师，以及 100 张 EyeQ 图上的 FunPiQ 像素标注提供质量监督。质量信息在全部疾病训练照片上蒸馏到全图模型描述和低分统计，在线选择器使用这份轻量预测；质量教师对照使用其原有网络。历史 Real Fundus 与 HRF 的 78 对实拍结果继续提供真实质量与选图背景。

收益模型在独立于读者训练照片的验证图上拟合，用关联组交叉预测提供当前与补充判断的风险监督；另外尝试训练池辅助监督。内部留出按 60% 调用、30% 原生包的错误选择配置。本轮选择为 {chosen['leaves']} 个树叶、最小叶样本 {chosen['minimum']}、辅助训练池权重 {chosen['auxiliary_train_weight']}。

\\newpage

## 来源结果与研究贡献

下表是所有病例局部读取时的分类错误数，两个结果使用相同的局部读者与诊断组合。

{source_table_text}

扩展评价包含 RIM-ONE DL 和已标明来源的第三方镜像；GFID/Harvard 的相同副本按 KEH 使用。疾病评价范围还包含开发图与原始留出图；它与扩展评价有 **{overlap:,} 张相同原图**，分别汇总其覆盖范围。已排除与读者训练、收益拟合照片相同的实际源图。现有评价集此前已用于研究，本轮结果属于回顾性多来源实验。

研究贡献是把**额外局部解读的价值**与**真正新增像素的价值**分别测量并用于分配，使同一筛查系统可以按可用算力和传输量请求解剖信息。原图尺寸较小的来源提供重采样对照；定位回退继续保留，默认尺寸不计为实测解剖直径。

多尺度青光眼判断与任务驱动放大已由 [Fu 等，DE-Net，2018](https://doi.org/10.1109/TMI.2018.2837012)、[Recasens 等，Learning to Zoom，2018](https://doi.org/10.1007/978-3-030-01240-3_4)、[Wang 等，Glance and Focus，2020](https://arxiv.org/abs/2010.05300) 建立基础。本轮在同照片、同读者的原生/低分配对实验中，将病例选择与两类资源配置结合起来。

复现命令见[运行手册](../../../operations/native-roi-runbook.md)；独立数值、源图和预算检查见[验证记录](../../../../runs/native_roi_20261202/verification.json)。
'''
        else:
            content=f'''# Allocating native optic-disc evidence and reader calls by diagnostic value

December 2, 2026 · Retrospective multi-source experiment

## From image quality to requestable diagnostic information

The task is binary glaucoma screening. Positive labels follow each source's published glaucoma or referable-glaucoma labels; negatives use the corresponding controls. A 320-pixel whole-image thumbnail may leave only a few dozen pixels across the optic disc, while the original retains finer rim, cup and vessel detail. A device can retain the original, send the thumbnail first, and supply optic-disc packets when requested by diagnostic value. Local-reader calls and additional pixels have separate budgets.

On **{count:,} photographs from {len(src)} sources**, the primary capacity permits **{joint['reader_calls']:,} local reads** and **{joint['native_requests']:,} native packets**. Joint allocation produces **{joint['errors']:,} errors**, compared with **{base['errors']:,}** for the whole-image baseline, a difference of {gain:+,}. At the same resource consumption, staged value allocation produces {stage['errors']:,} errors and uncertainty allocation {uncertain['errors']:,}.

![Thumbnail information forecasts both benefits, then allocates cases, reader calls and native packets.](workflow.en.png){{width=99%}}

{table_text}

Joint and staged value allocation share the same value predictor, candidates and diagnostic models. The staged policy selects cases before assigning resolution. Joint minus staged error rate is {100*pair['error_rate_delta']:+.2f} percentage points, with a paired association-group bootstrap 95% interval of **{interval}**.

\\newpage

## Measuring information supplied by native pixels

Both local packets come from the same actual source photograph and physical extent. Both are displayed at 320×320 and use one ResNet-50 and one probability fusion function. The native packet extracts original detail; the low-resolution packet uses the corresponding region of the received thumbnail. Training samples the two packet types equally.

![Matched local packets from {example['source']}; source image {example['original_width']}×{example['original_height']}. Predicted disc diameters in the original and thumbnail are approximately {example['disc_native']:.0f} and {example['disc_thumbnail']:.0f} pixels. The displayed disc is about 160 pixels across in either packet; enlarging the low-resolution crop cannot recover lost detail.](pixel-example.en.png){{width=99%}}

With one identical local-reader call for every photograph, global + low-resolution packets produce **{low['errors']:,} errors** and global + native packets **{full['errors']:,}**, a native-information difference of **{info:+,}**. This paired comparison holds the local network and displayed extent constant and measures the diagnostic effect of the original pixel supply.

![Native and low-resolution supplementation at the same case selection and reader calls; every point covers all {count:,} expansion-evaluation photographs.](pixel-budget.en.png){{width=99%}}

\\newpage

## Allocating data and computation separately

A low-resolution packet is generated from the existing thumbnail and consumes one local-reader call. A native packet consumes the same call plus 320×320×3 eight-bit pixels: **307,200 raw RGB bytes per packet**. The primary configuration adds {joint['additional_raw_rgb_bytes']/1024**2:.1f} MiB of native payload; common thumbnails are counted separately. This experiment uses fixed raw-pixel payloads. PNG/JPEG sizes are retained separately in the crop records.

The predictor estimates benefits for low-resolution and native local interpretation. Their difference represents the benefit of additional original detail. Subject to both call and packet capacities, joint allocation assigns one option to each photograph: retain the global interpretation, read the low-resolution crop, or read the native crop.

![Seven call and native-packet capacities; policies at the same horizontal position consume identical resources.](two-budgets.en.png){{width=99%}}

Complete budget, source and per-photo results are retained as `resolution-budget-results.csv`, `request-source-results.csv` and `resolution-budget-decisions.csv`. All planning features come from thumbnails, original dimensions or available global descriptors. Native local scores are used only to obtain diagnoses after allocation.

\\newpage

## Multi-source training and the use of existing data

The disease training pool contains **15,480 actual source photographs from 15 sources**, with **2,046 validation photographs**. The local reader starts from the existing whole-image ResNet-50 at update 2,400 and receives **{training['final_update']:,} additional updates**. Selection by source-mean validation Brier, averaged across both resolutions, chooses **additional update {training['selected_update']:,}**. Brier is the mean squared difference between predicted probability and the binary label; lower values indicate more accurate probabilities.

![Complete local-reader training curve; the dashed line marks the selected checkpoint and the final update is retained separately.](training.en.png){{width=99%}}

The frozen disc locator uses 414 training and 103 validation Chákṣu contours. Existing FIQS continuous-quality and EyeQ ordered-grade teachers, plus FunPiQ pixel annotations on 100 EyeQ photographs, provide quality supervision. Quality information is distilled across the disease training pool into global descriptors and low-resolution statistics. The online selector uses this lightweight prediction; quality-teacher controls retain their original networks. The existing 78 Real Fundus and HRF capture pairs provide real-quality and image-selection context.

Request values are fitted on validation photographs separate from reader training, with association-group cross-predictions supplying current and supplementary diagnostic risks. Auxiliary training-pool supervision is also tested. Internal selection minimizes errors at 60% calls and 30% native packets. The selected configuration has {chosen['leaves']} leaves, minimum leaf size {chosen['minimum']} and auxiliary-pool weight {chosen['auxiliary_train_weight']}.

\\newpage

## Source results and research contribution

This table gives classification errors with a local read for every photograph. Both conditions share the local reader and diagnostic fusion.

{source_table_text}

Expansion evaluation includes RIM-ONE DL and an explicitly identified third-party mirror. The identical GFID/Harvard copy is used as KEH. Disease evaluation also covers development and original reserved photographs; it shares **{overlap:,} original photographs** with expansion evaluation, so each scope describes its own coverage. Actual source photos used for reader training or request fitting are excluded. These evaluation sets have been explored previously; the results are retrospective multi-source experiments.

The contribution measures and allocates **the value of another local interpretation** and **the value of genuinely additional pixels** separately. One screening system can thereby request anatomical evidence according to computation and transmission capacity. Small-original sources provide resampling controls. Localization fallbacks are retained, and their prescribed sizes are excluded from measured anatomical-diameter summaries.

Multi-scale glaucoma interpretation and task-driven zooming have foundations in [Fu et al., DE-Net, 2018](https://doi.org/10.1109/TMI.2018.2837012), [Recasens et al., Learning to Zoom, 2018](https://doi.org/10.1007/978-3-030-01240-3_4) and [Wang et al., Glance and Focus, 2020](https://arxiv.org/abs/2010.05300). This experiment combines case selection with separate resource allocation in paired native/thumbnail tests using the same photograph and reader.

See the [runbook](../../../operations/native-roi-runbook.en.md) for commands and the [verification record](../../../../runs/native_roi_20261202/verification.json) for independent source, numerical and budget checks.
'''
        (OUT/f'native-resolution.{lang}.md').write_text(content,encoding='utf-8')


def render():
    BUILD.mkdir(parents=True,exist_ok=True)
    records={}
    for lang in ['zh','en']:
        stem=f'native-resolution.{lang}'
        tex=OUT/f'{stem}.tex'
        subprocess.run(['pandoc',str(OUT/f'{stem}.md'),'-s','-t','latex','-o',str(tex),
            '-V','mainfont=Cambria','-V','CJKmainfont=Microsoft YaHei','-V','monofont=Consolas',
            '-V','fontsize=10pt','-V','geometry:margin=0.65in','-V','colorlinks=true'],cwd=OUT,check=True,capture_output=True)
        content=tex.read_text(encoding='utf-8').replace('\\begin{figure}','\\begin{figure}[H]')
        content=content.replace('\\begin{document}','\\usepackage{float}\n\\setCJKmonofont{Microsoft YaHei}\n'+
            ('\\renewcommand{\\figurename}{图}\n' if lang=='zh' else '')+'\\begin{document}')
        tex.write_text(content,encoding='utf-8')
        for iteration in range(2):
            process=subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error',f'-output-directory={BUILD}',str(tex)],cwd=OUT,capture_output=True)
            (BUILD/f'{stem}-build{iteration}.log').write_bytes(process.stdout+process.stderr)
            process.check_returncode()
        shutil.copyfile(BUILD/f'{stem}.pdf',OUT/f'{stem}.pdf')
        pages=[]
        with pymupdf.open(OUT/f'{stem}.pdf') as document:
            for i,page in enumerate(document):
                assert page.get_text().strip()
                path=BUILD/f'page-{lang}-{i+1:02d}.png'
                page.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(path)
                pages.append(path)
        for start in range(0,len(pages),4):
            sheet=Image.new('RGB',(1700,2280),'#ddd')
            for i,path in enumerate(pages[start:start+4]):
                im=ImageOps.contain(Image.open(path).convert('RGB'),(820,1080))
                x=(i%2)*850+(850-im.width)//2;y=(i//2)*1140+30
                sheet.paste(im,(x,y));ImageDraw.Draw(sheet).text((x,y-20),f'{lang.upper()} page {start+i+1}',fill='black')
            sheet.save(BUILD/f'contact-{lang}-{start//4+1}.jpg',quality=97)
        log=(BUILD/f'{stem}-build1.log').read_text(errors='replace')
        records[lang]=dict(pages=len(pages),overfull_boxes=log.count('Overfull \\hbox'),missing_characters=log.count('Missing character'))
    (BUILD/'render-verification.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
    print(json.dumps(records,indent=2))


def main():
    global RUN,MANIFEST
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',default='runs/native_roi_20261202')
    args=parser.parse_args()
    RUN=ROOT/args.run
    binding=json.loads((RUN/'request-training-summary.json').read_text())
    MANIFEST=ROOT/binding.get('manifest_path','data/prepared/native_roi_20261202/manifest.csv')
    OUT.mkdir(parents=True,exist_ok=True)
    single=json.loads((RUN/'evaluation-summary.json').read_text())
    two=json.loads((RUN/'resolution-evaluation-summary.json').read_text())
    training=json.loads((RUN/'reader/training-summary.json').read_text())
    verified=json.loads((RUN/'verification.json').read_text())
    example=figures(single,two,training)
    markdown(single,two,training,verified,example)
    (OUT/'figure-example.json').write_text(json.dumps(example,indent=2),encoding='utf-8')
    render()


if __name__=='__main__':main()
