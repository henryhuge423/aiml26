"""Publish the canonical, actually executed sparse fundus-reading result in both languages."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
import tools.report_native_roi_20261202 as renderer

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/native_roi_20261202/canonical_conditioned'
OUT=ROOT/'docs/progress/2026-12-02/native-resolution-request'
SCOPES=['publication_evaluation','disease_evaluation']
SHORT={'DATASET_101/ODIR-5K':'ODIR-5K','DATASET_101/ACRIMA':'ACRIMA',
    'Kaggle-Eye_diseases_classification':'Kaggle Eye Diseases','airogs-light-v2':'AIROGS light-v2',
    'glaucoma_third_party_mirror':'Third-party mirror','rim_one_dl':'RIM-ONE DL',
    'airogs_original_rg':'AIROGS original RG',
    'fundus_avseg':'Fundus-AVSeg','hygd-1.1.0':'HYGD','lag_part1':'LAG','les_av':'LES-AV'}


def get(summary,scope,policy,fraction=None):
    return next(r for r in summary['totals'] if r['scope']==scope and r['policy']==policy and r['fraction']==fraction)


def figures(summary,training):
    with np.load(RUN/'evidence.npz') as f:p0=f['primary'].copy();pn=f['native'].copy();pl=f['low'].copy()
    index=pd.read_csv(RUN/'evidence-index.csv')
    binding=json.loads((RUN/'request-training-summary.json').read_text())
    rows=pd.read_csv(ROOT/binding['manifest_path'],keep_default_na=False,low_memory=False)
    lookup=dict(zip(index.sha256,range(len(index))))
    rows['evidence_index']=rows.sha256.map(lookup)
    excluded=set(rows.loc[rows.role.isin(['train','validation']),'actual_source_sha256'])
    for lang in ['zh','en']:
        zh=lang=='zh'
        plt.rcParams.update({'font.family':'Microsoft YaHei' if zh else 'DejaVu Sans','font.size':9,'axes.unicode_minus':False})
        fig,ax=plt.subplots(figsize=(10,1.65),layout='constrained')
        ax.set_xlim(0,10);ax.set_ylim(0,1.6);ax.axis('off')
        labels=['320 全图与可得描述\n共享全图判断','按全图不确定性\n选取局部调用名额','复用已有缩略图\n或请求原生局部包','相同局部编码器\n共享条件诊断更新'] if zh else [
            '320-pixel thumbnail\nShared global judgment','Global uncertainty\nAllocate local-read slots',
            'Reuse thumbnail pixels\nor request native crop','Same local encoder\nShared conditional update']
        for i,label in enumerate(labels):
            x=i*2.5
            ax.add_patch(plt.Rectangle((x,.4),2.2,.8,facecolor='#e6f0eb',edgecolor='#176c5b',lw=1.3))
            ax.text(x+1.1,.8,label,ha='center',va='center',fontsize=8)
            if i<3:ax.annotate('',xy=(x+2.47,.8),xytext=(x+2.21,.8),arrowprops={'arrowstyle':'->','color':'#176c5b'})
        fig.savefig(OUT/f'workflow.{lang}.png',dpi=220);plt.close(fig)
        fig,axes=plt.subplots(1,3,figsize=(9.5,3.1),layout='constrained')
        for ax,file,title in zip(axes,['example-global.png','example-low.png','example-native.png'],
            ['接收的 320 全图','同范围低分局部包','从原图取得的局部包'] if zh else ['Received 320-pixel image','Matching low-resolution crop','Crop from original pixels']):
            with Image.open(OUT/file) as im:ax.imshow(im)
            ax.set_title(title);ax.axis('off')
        fig.savefig(OUT/f'pixel-example.{lang}.png',dpi=220);plt.close(fig)
        fig,axes=plt.subplots(1,2,figsize=(10,3.5),layout='constrained')
        for scope,ax in zip(SCOPES,axes):
            group=rows[rows.role.eq(scope)&~rows.actual_source_sha256.isin(excluded)].drop_duplicates('actual_source_sha256')
            ids=group.evidence_index.to_numpy();y=group.label.to_numpy()
            order=np.argsort(np.abs(p0[ids]-.5),kind='stable')
            for name,p,color in [('low',pl,'#7b80ad'),('native',pn,'#176c5b')]:
                errors=[]
                for fraction in [0,.1,.2,.3,.5,.6,1]:
                    output=p0[ids].copy();selected=order[:int(np.ceil(fraction*len(ids)))];output[selected]=p[ids][selected]
                    errors.append(int(((output>.5)!=y).sum()))
                ax.plot([0,10,20,30,50,60,100],errors,marker='o',lw=2,color=color,
                    label=('已有像素局部计算' if name=='low' else '原生局部读取') if zh else ('Read thumbnail pixels' if name=='low' else 'Read native pixels'))
            ax.axvline(30,color='#999',ls='--',lw=1)
            ax.set_title(('扩展评价' if scope==SCOPES[0] else '疾病评价')+f' · {len(ids):,}' if zh else ('Expansion' if scope==SCOPES[0] else 'Disease')+f' · {len(ids):,}')
            ax.set_xlabel('追加局部调用比例（%）' if zh else 'Additional local calls (%)')
            ax.set_ylabel('分类错误数' if zh else 'Classification errors')
            ax.grid(axis='y',alpha=.2);ax.spines[['top','right']].set_visible(False);ax.legend(frameon=False,fontsize=8)
        fig.savefig(OUT/f'pixel-budget.{lang}.png',dpi=220);plt.close(fig)
        fig,ax=plt.subplots(figsize=(9.5,2.7),layout='constrained')
        curve=training['curve']
        ax.plot([r['update'] for r in curve],[r['validation_brier'] for r in curve],marker='o',color='#176c5b',lw=2)
        ax.axvline(training['selected_updates'],color='#777',ls='--')
        ax.set_xlabel('条件诊断头更新次数' if zh else 'Conditional-head training updates')
        ax.set_ylabel('验证 Brier：三种信息状态均值' if zh else 'Validation Brier: mean over three states')
        ax.grid(alpha=.2);ax.spines[['top','right']].set_visible(False)
        fig.savefig(OUT/f'training.{lang}.png',dpi=220);plt.close(fig)


def write(summary,training,actual,actual_low,sparse):
    example=json.loads((OUT/'figure-example.json').read_text())
    request=json.loads((RUN/'request-training-summary.json').read_text())
    rows=pd.read_csv(ROOT/request['manifest_path'],keep_default_na=False,low_memory=False)
    source=pd.DataFrame(summary['source_records'])
    source=source[source.scope.eq(SCOPES[0])&source.fraction.eq(1)]
    pivot=source.pivot(index='source',columns='policy',values='errors')
    pivot['images']=source.drop_duplicates('source').set_index('source').images
    a={r['scope']:r for r in actual['records']};l={r['scope']:r for r in actual_low['records']}
    s={r['scope']:r for r in sparse['records']}
    baselines=[get(summary,scope,'primary') for scope in SCOPES]
    total_train=rows[rows.role.eq('train')].drop_duplicates('actual_source_sha256')
    for lang in ['zh','en']:
        zh=lang=='zh'
        operation=['| 信息处理 | 扩展评价错误 | 疾病评价错误 | 局部调用 | 原生包（两范围） |','|---|---:|---:|---:|---:|'] if zh else [
            '| Information processing | Expansion errors | Disease errors | Local calls | Native packets (two scopes) |','|---|---:|---:|---:|---:|']
        op_rows=[('共享全图判断' if zh else 'Shared global judgment',baselines[0]['errors'],baselines[1]['errors'],'0','0 / 0'),
            ('稀疏低分局部计算' if zh else 'Sparse thumbnail reading',l[SCOPES[0]]['errors'],l[SCOPES[1]]['errors'],'30%','0 / 0'),
            ('稀疏原生信息补充' if zh else 'Sparse native supplementation',a[SCOPES[0]]['errors'],a[SCOPES[1]]['errors'],'30%',f'{a[SCOPES[0]]["actual_native_packets"]:,} / {a[SCOPES[1]]["actual_native_packets"]:,}'),
            ('全量原生判读' if zh else 'All-native reading',a[SCOPES[0]]['errors'],a[SCOPES[1]]['errors'],'100%',f'{a[SCOPES[0]]["full_native_packets_after_same_equivalence_rule"]:,} / {a[SCOPES[1]]["full_native_packets_after_same_equivalence_rule"]:,}')]
        for name,e1,e2,c,b in op_rows:operation.append(f'| {name} | {e1:,} | {e2:,} | {c} | {b} |')
        op='\n'.join(operation)
        detailed=['| 范围 / 处理 | 错误 | 漏判 | 误报 |','|---|---:|---:|---:|'] if zh else ['| Scope / processing | Errors | Misses | False positives |','|---|---:|---:|---:|']
        for scope,base in zip(SCOPES,baselines):
            scope_name=('扩展' if scope==SCOPES[0] else '疾病') if zh else ('Expansion' if scope==SCOPES[0] else 'Disease')
            for label,r in [('全图' if zh else 'Global',base),('低分局部' if zh else 'Thumbnail',l[scope]),('原生局部' if zh else 'Native',a[scope])]:
                detailed.append(f'| {scope_name} / {label} | {r["errors"]:,} | {r["fn"]:,} | {r["fp"]:,} |')
        detail='\n'.join(detailed)
        counts=['| 训练来源 | 照片数 |','|---|---:|'] if zh else ['| Training source | Photographs |','|---|---:|']
        for key,n in total_train.source.value_counts().items():counts.append(f'| {SHORT.get(key,key.upper())} | {n:,} |')
        count_table='\n'.join(counts)
        source_table=['| 来源 | 图数 | 低分局部错误 | 原生局部错误 |','|---|---:|---:|---:|'] if zh else ['| Source | Images | Thumbnail errors | Native errors |','|---|---:|---:|---:|']
        for key,r in pivot.sort_values('images',ascending=False).iterrows():source_table.append(f'| {SHORT.get(key,key.upper())} | {int(r.images):,} | {int(r.low_same_cases):,} | {int(r.native_task_value):,} |')
        source_table='\n'.join(source_table)
        savings=[100*(1-a[scope]['actual_native_packets']/a[scope]['full_native_packets_after_same_equivalence_rule']) for scope in SCOPES]
        payload=[a[scope]['additional_raw_rgb_bytes']/1024**2 for scope in SCOPES]
        if zh:
            text=f'''# 用三成局部读取复现全量原生判读

2026 年 12 月 2 日 · 青光眼筛查中的共享条件更新与数据、计算配置

本轮取得一个实际执行验证的结果：在 **6,217 张扩展评价图**和 **6,965 张疾病评价图**上，仅追加 **1,866 / 2,090 次局部模型调用**，即约 30% 的病例，便逐图复现全量原生局部判读的二分类输出。错误为 **{a[SCOPES[0]]['errors']:,} / {a[SCOPES[1]]['errors']:,}**，相对同一共享全图基线少 **{baselines[0]['errors']-a[SCOPES[0]]['errors']} / {baselines[1]['errors']-a[SCOPES[1]]['errors']}**。

系统先获得 320 像素全图和原图尺寸，在全图判断上学习局部表征带来的修正。已有缩略图可供再次局部计算；需要细节时才取得原生局部包。两种输入共用局部编码器和条件诊断更新，模型调用与原生数据分别计费。该方法将数据获取和已有数据的解读连接到同一诊断目标。

主操作点按共享全图分数距 0.5 的距离排序，读取最近的 30% 病例；每一张图仍保留全图判断。

![先形成共享全图判断，再按名额选择局部读取；可复用已有图或请求原生包，最终使用相同的条件更新。](workflow.zh.png){{width=99%}}

{op}

两个范围的原生包数在最后一列依次列出。相同的全图输入复用规则同时用于稀疏和全量策略；新原生包分别减少 **{savings[0]:.2f}% / {savings[1]:.2f}%**，追加局部调用约减少 **70%**。这些比例指追加资源，共同的全图处理另计。

\\newpage

**局部信息是在已有判断上学习的更新。** 全图模型提供基础分数和可得描述，局部 ResNet-50 在调用后提供表征。条件头学习两者的关系；尚未调用局部分支时，局部项为零，使用同一共享全图基线。

$$z_0=\\operatorname{{logit}}(p_{{B0}})+g_\\theta(x_0),\\qquad z_v=z_0+a_v\\Delta_\\theta(x_0,e_v).$$

这里 $x_0$ 是缩略图统计、全图表征、预测位置、原图尺寸和蒸馏质量信息；$e_v$ 是实际调用获得的局部表征；$a_v$ 表示局部信息是否可用。原生和低分输入使用相同的 $\\Delta_\\theta$，没有专门的分辨率身份标签。

局部区域边长为预测视盘直径的 1.25 倍，显示为 320×320；包内视盘约占 256 像素。原生包从原始照片提取，低分包从已经收到的全图裁出，两者对应同一物理范围。定位回退保留完整图幅，所有来源继续参与。

![PAPILA 的阳性例图：源照片 {example['original_width']}×{example['original_height']}，原图与缩略图中的预测视盘尺度约 {example['disc_native']:.0f} / {example['disc_thumbnail']:.0f} 像素。低分局部预测 {example['low_prediction']:.3f}，原生局部预测 {example['native_prediction']:.3f}；原生包保留更清楚的细血管和组织边界。](pixel-example.zh.png){{width=99%}}

请求框覆盖全图时，原生处理得到的 320 图与已接收缩略图逐像素相同，可直接计算已有图，原生包成本为零。该规则来自可知的处理流程，保持同样的局部模型调用，不剔除对应病例。最终输入、缓存及实际推理采用同一 Pillow 13.0 / JPEG 8.0 解码和重采样版本。

\\newpage

**计算已有像素与获取原生信息形成两个有效操作点。** 30% 的低分局部计算、零原生补传，同样逐图复现全量低分判读，错误为 **{l[SCOPES[0]]['errors']:,} / {l[SCOPES[1]]['errors']:,}**。继续使用原生细节后，分别再少 **{l[SCOPES[0]]['errors']-a[SCOPES[0]]['errors']} / {l[SCOPES[1]]['errors']-a[SCOPES[1]]['errors']}** 个错误。

![预算曲线采用共享全图分数的不确定性排序；虚线为 30% 调用。两种数据输入共用同一诊断更新，30% 点分别保留各自全量的分类结果。](pixel-budget.zh.png){{width=99%}}

{detail}

阳性采用各来源公开的青光眼或可转诊青光眼标签，阴性采用对应对照；漏判指阳性判阴性，误报指阴性判阳性。报告的总错误对漏判和误报等权计数。原生相较低分局部，漏判少 {l[SCOPES[0]]['fn']-a[SCOPES[0]]['fn']} / {l[SCOPES[1]]['fn']-a[SCOPES[1]]['fn']}，误报相差 {a[SCOPES[0]]['fp']-l[SCOPES[0]]['fp']:+} / {a[SCOPES[1]]['fp']-l[SCOPES[1]]['fp']:+}。

每个原生包按 320×320×3 个 8 位像素计，即 307,200 字节原始 RGB。实际稀疏原生负载为 **{payload[0]:.1f} / {payload[1]:.1f} MiB**，共同缩略图另计。等价性定义为固定 0.5 阈值的逐图分类；未读取病例保留全图概率，因此概率指标不要求与全量处理相同。

\\newpage

**全部疾病训练来源共同支持这份诊断更新。** 训练池有 15,480 张实际源照片、15 个来源，验证为 2,046 张。下表列出训练池，不将 KEH 与其相同的 GFID/Harvard 副本重复计数。

{count_table}

全图 EfficientNet-B0 使用此前选中的稳健表示；局部 ResNet-50 先完成 4,000 次更新，选第 2,500 次，再以精细范围完成 2,000 次更新，选第 2,000 次。冻结这两个编码器后，在统一像素流程中学习共享条件头：训练抽样包含 50% 全图状态、25% 原生局部、25% 低分局部。条件头最终更新 **{training['final_updates']:,} 次**，按三种状态的验证平均 Brier 选 **第 {training['selected_updates']:,} 次**。

![条件头完整验证曲线；虚线标记所选更新，最后更新独立保留。Brier 为预测概率与二元标签差的平方平均，越低表示概率预测越准确。](training.zh.png){{width=99%}}

FIQS 连续质量、EyeQ 有序等级及 100 张 EyeQ 上的 FunPiQ 像素标注提供质量监督，蒸馏到已有全图描述和低分统计。在线选择器使用轻量质量预测。Chákṣu 的 414 / 103 张轮廓支持视盘定位；既有 Real Fundus 与 HRF 的 78 对实拍继续提供质量和选图背景。

\\newpage

**来源结果显示原生信息的用途随图像供给变化。** 下表是全部病例追加局部读取的错误，原生与低分共用物理范围、局部编码器及条件更新。

{source_table}

扩展评价包括 RIM-ONE DL 和已明确标识的第三方镜像。疾病评价还覆盖开发与原始留出图；两个范围共享 4,728 张原图，分别汇总其覆盖范围。训练、验证与评价的实际源照片没有交集。既有评价集此前已用于研究，本轮是回顾性多来源计算实验。

实际稀疏运行只在选中病例执行 R50，仅非等价区域读取原图并形成包。逐图核对确认两种操作点均与各自全量分类零差异；像素验证覆盖 1,848 张，其中包括全部 1,813 个可复用全图的源照片。所有选择前输入来自缩略图和已知尺寸。

多尺度眼底方法与任务驱动放大见 [Fu 等，DE-Net，2018](https://doi.org/10.1109/TMI.2018.2837012)、[Recasens 等，Learning to Zoom，2018](https://doi.org/10.1007/978-3-030-01240-3_4) 与 [Wang 等，Glance and Focus，2020](https://arxiv.org/abs/2010.05300)。本轮贡献把已有像素的计算与原生像素的获取分开定价，在共享全图条件更新中训练，并以实际逐图运行展示资源效率。

复现见[运行手册](../../../operations/native-roi-runbook.md)；训练、预算、逐图判断和数值检查见[运行目录](../../../../runs/native_roi_20261202/canonical_conditioned/)。
'''
        else:
            text=f'''# Thirty-percent local reading reproduces all-native glaucoma classifications

December 2, 2026 · Shared conditional updates with separate data and computation resources

This result is verified by actual execution. On **6,217 expansion-evaluation photographs** and **6,965 disease-evaluation photographs**, only **1,866 / 2,090 local-reader calls**, approximately 30% of cases, reproduce every binary classification from all-native local reading. Errors are **{a[SCOPES[0]]['errors']:,} / {a[SCOPES[1]]['errors']:,}**, respectively **{baselines[0]['errors']-a[SCOPES[0]]['errors']} / {baselines[1]['errors']-a[SCOPES[1]]['errors']} fewer** than the same shared global baseline.

The system starts with a 320-pixel thumbnail and original dimensions, then learns what a local representation adds to the global judgment. Existing thumbnail pixels can be read again locally; original detail is acquired when needed. Both inputs share the local encoder and conditional update, while reader calls and native data have separate costs. This connects data acquisition and interpretation to one diagnostic objective.

The main operating point reads the 30% of cases whose shared global scores are closest to 0.5. Every photograph retains its global judgment.

![Form the shared global judgment, allocate local-read slots, then reuse received pixels or request a native packet before the same conditional update.](workflow.en.png){{width=99%}}

{op}

Packet counts in the final column follow the two evaluation scopes. The same full-field input reuse rule applies to sparse and all-native processing. Additional native packets decrease by **{savings[0]:.2f}% / {savings[1]:.2f}%** and additional local calls by approximately **70%**. These are additional resources; common whole-image processing is counted separately.

\\newpage

**Local evidence is learned as an update to an available judgment.** The global model supplies a base score and available descriptors; ResNet-50 supplies the local representation after a paid call. The conditional head learns their relationship. Without a local call, the local term is zero and the same shared global baseline is used.

$$z_0=\\operatorname{{logit}}(p_{{B0}})+g_\\theta(x_0),\\qquad z_v=z_0+a_v\\Delta_\\theta(x_0,e_v).$$

Here $x_0$ contains thumbnail statistics, global features, predicted geometry, original dimensions and distilled quality; $e_v$ is the representation obtained by a local call; $a_v$ marks its availability. Native and low-resolution inputs use the same $\\Delta_\\theta$, with no separate resolution identity label.

The crop spans 1.25 predicted disc diameters and is displayed at 320×320, with a disc roughly 256 pixels across. The native crop uses original detail and the low-resolution crop uses the received thumbnail; both cover the same physical extent. Localization fallbacks retain the whole field and all sources remain in the workflow.

![A positive PAPILA example: source {example['original_width']}×{example['original_height']}; predicted disc scales in original and thumbnail approximately {example['disc_native']:.0f} / {example['disc_thumbnail']:.0f} pixels. Low-resolution prediction {example['low_prediction']:.3f}, native prediction {example['native_prediction']:.3f}; native pixels retain finer vessel and tissue boundaries.](pixel-example.en.png){{width=99%}}

A full-field request produces exactly the same 320-pixel image as the received thumbnail. Its existing pixels can be read directly, at zero native-packet cost and the same local-call cost. This follows from the known processing operation and retains these cases. Final inputs, caches and actual inference share Pillow 13.0 / JPEG 8.0 decoding and resampling.

\\newpage

**Computing existing pixels and acquiring native detail provide two effective operating points.** Thirty-percent thumbnail reading with no native transmission also reproduces every all-thumbnail classification, at **{l[SCOPES[0]]['errors']:,} / {l[SCOPES[1]]['errors']:,} errors**. Native detail then reduces errors by a further **{l[SCOPES[0]]['errors']-a[SCOPES[0]]['errors']} / {l[SCOPES[1]]['errors']-a[SCOPES[1]]['errors']}**.

![Budget curves use uncertainty of the shared global score; dashed lines mark 30% calls. Both input types share the diagnostic update, and each 30% point preserves its corresponding all-read classifications.](pixel-budget.en.png){{width=99%}}

{detail}

Positive labels follow each source's published glaucoma or referable-glaucoma labels; negatives use the corresponding controls. A miss is a positive classified negative; a false positive is the reverse. The reported error count weights misses and false positives equally. Relative to thumbnail reading, native detail yields {l[SCOPES[0]]['fn']-a[SCOPES[0]]['fn']} / {l[SCOPES[1]]['fn']-a[SCOPES[1]]['fn']} fewer misses and {a[SCOPES[0]]['fp']-l[SCOPES[0]]['fp']:+} / {a[SCOPES[1]]['fp']-l[SCOPES[1]]['fp']:+} false-positive changes.

Each native packet has 320×320×3 eight-bit values, or 307,200 raw RGB bytes. Actual additional native payloads are **{payload[0]:.1f} / {payload[1]:.1f} MiB**; common thumbnails are counted separately. Equivalence means per-photo binary classification at the fixed 0.5 threshold. Unread cases retain global probabilities, so probability metrics need not match all-read processing.

\\newpage

**Every disease-training source supports the shared update.** The pool contains 15,480 actual source photographs from 15 sources, with 2,046 validation photographs. KEH and its identical GFID/Harvard copy are counted once.

{count_table}

The global EfficientNet-B0 uses the previously selected robust representation. The local ResNet-50 receives 4,000 updates with update 2,500 selected, then 2,000 updates at the finer crop extent with update 2,000 selected. Both encoders are frozen for the canonical conditional-head training. Sampling uses 50% global-only, 25% native-local and 25% thumbnail-local states. The head's final update is **{training['final_updates']:,}**; mean validation Brier over the three states selects **update {training['selected_updates']:,}**.

![Complete conditional-head validation curve; the dashed line marks the selected update and the final update is retained separately. Brier is the mean squared probability error against binary labels; lower is better.](training.en.png){{width=99%}}

FIQS continuous-quality, EyeQ ordered grades and FunPiQ pixel annotations on 100 EyeQ images provide supervision distilled into available global descriptors and thumbnail statistics. Online selection uses lightweight quality predictions. Chákṣu contours from 414 training and 103 validation photographs support disc localization. The existing 78 Real Fundus and HRF capture pairs provide quality and image-selection context.

\\newpage

**Source results show how native information depends on image supply.** The table gives errors when every case receives a local read. Native and thumbnail conditions share the physical extent, local encoder and conditional update.

{source_table}

Expansion evaluation includes RIM-ONE DL and an explicitly identified third-party mirror. Disease evaluation also covers development and original reserved images; the scopes share 4,728 original photographs and describe different coverage. Actual reader-training and validation photos have no overlap with evaluation. These datasets have been explored previously; this is a retrospective multi-source computational experiment.

Actual sparse execution calls R50 only for selected cases and opens original files only for non-equivalent native requests. Per-photo checks confirm zero classification differences from the corresponding all-read modes. Pixel checks cover 1,848 photographs, including all 1,813 source images eligible for full-field reuse. All selection inputs are available from thumbnails and known dimensions.

Foundations for multi-scale fundus interpretation and task-driven zooming include [Fu et al., DE-Net, 2018](https://doi.org/10.1109/TMI.2018.2837012), [Recasens et al., Learning to Zoom, 2018](https://doi.org/10.1007/978-3-030-01240-3_4) and [Wang et al., Glance and Focus, 2020](https://arxiv.org/abs/2010.05300). This contribution prices computation on existing pixels separately from original-detail acquisition, trains their shared global-context update, and demonstrates resource efficiency through actual per-photo execution.

See the [runbook](../../../operations/native-roi-runbook.en.md) and [run records](../../../../runs/native_roi_20261202/canonical_conditioned/) for training, budgets, per-photo decisions and numerical checks.
'''
        (OUT/f'native-resolution.{lang}.md').write_text(text,encoding='utf-8')


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    summary=json.loads((RUN/'evaluation-summary.json').read_text())
    training=json.loads((RUN/'training-summary.json').read_text())
    actual=json.loads((RUN/'actual-sparse-summary.json').read_text())
    low=json.loads((RUN/'actual-sparse-low-summary.json').read_text())
    sparse=json.loads((RUN/'sparse-equivalence-summary.json').read_text())
    figures(summary,training);write(summary,training,actual,low,sparse)
    renderer.OUT=OUT;renderer.BUILD=ROOT/'.build/native_roi_20261202/report'
    renderer.render()


if __name__=='__main__':main()
