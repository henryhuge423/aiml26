"""Write bilingual research results and render every PDF page for review."""
import json
from pathlib import Path
import shutil
import subprocess
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import pymupdf
from PIL import Image,ImageOps,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/multiview_acquisition_20261202'
ROBUST=ROOT/'runs/robust_backbone_20261202'
OUT=ROOT/'docs/progress/2026-12-02/multiview-acquisition'
BUILD=ROOT/'.build/multiview_acquisition_20261202/report'

NAMES={
    'legacy_detail':('旧模型＋细节动作','Prior model + detail'),
    'legacy_task':('旧模型＋任务动作','Prior model + task'),
    'newest_detail':('最新照片＋细节动作','Current view + detail'),
    'mean_detail':('概率平均＋细节动作','Mean probability + detail'),
    'memory_detail':('证据融合＋细节动作','Evidence fusion + detail'),
    'newest_task':('最新照片＋任务动作','Current view + task'),
    'memory_task':('证据融合＋任务动作','Evidence fusion + task')}


def get(summary,domain,policy,budget=.6):
    return next(row for row in summary['records'] if row['domain']==domain and row['policy']==policy and row['budget']==budget)


def figures(summary):
    for lang in ['zh','en']:
        plt.rcParams.update({'font.family':'Microsoft YaHei' if lang=='zh' else 'DejaVu Sans','font.size':9,'axes.unicode_minus':False})
        fig,axes=plt.subplots(1,2,figsize=(10,3.5),layout='constrained')
        for domain,ax in zip(['cofe_partial','arcnet_partial'],axes):
            for policy,color in [('newest_detail','#b69567'),('memory_detail','#80a194'),('newest_task','#7b80ad'),('memory_task','#176c5b')]:
                points=sorted([row for row in summary['records'] if row['domain']==domain and row['policy']==policy],key=lambda row:row['retakes'])
                ax.plot([row['retakes'] for row in points],[100*row['errors']/row['images'] for row in points],
                    marker='o',lw=2,color=color,label=NAMES[policy][0 if lang=='zh' else 1])
            ax.set_title(('部分重拍改善' if domain=='cofe_partial' else '部分改善＋持续混浊') if lang=='zh' else ('Partial correction' if domain=='cofe_partial' else 'Partial correction + persistent haze'))
            ax.set_xlabel('追加拍摄次数 / 6,217 张图' if lang=='zh' else 'Additional captures / 6,217 images')
            ax.set_ylabel('分类错误率（%）' if lang=='zh' else 'Classification error (%)')
            ax.spines[['top','right']].set_visible(False)
            ax.grid(axis='y',alpha=.2)
            ax.legend(frameon=False,fontsize=7)
        fig.savefig(OUT/f'budget.{lang}.png',dpi=220)
        plt.close(fig)
        cost_path=RUN/'cost_sensitive/summary.json'
        if cost_path.exists():
            cost=json.loads(cost_path.read_text())
            fig,axes=plt.subplots(1,2,figsize=(10,3.3),layout='constrained')
            for domain,ax in zip(['cofe_partial','arcnet_partial'],axes):
                for name,color,label in [('memory','#176c5b','证据融合' if lang=='zh' else 'Evidence fusion'),('single','#7b80ad','最新照片' if lang=='zh' else 'Current view')]:
                    rows=sorted([r for r in cost['records'] if r['domain']==domain and r['budget']==.6 and r['policy'].startswith(name)],key=lambda r:r['miss_weight'])
                    ax.plot([r['fp'] for r in rows],[r['fn'] for r in rows],marker='o',color=color,label=label,lw=2)
                    for r in rows:
                        ax.annotate(str(r['miss_weight']), (r['fp'],r['fn']),xytext=(4,5),textcoords='offset points',color=color)
                ax.set_title(('部分改善' if domain=='cofe_partial' else '部分改善＋持续混浊') if lang=='zh' else ('Partial correction' if domain=='cofe_partial' else 'Persistent haze'))
                ax.set_xlabel('误报数' if lang=='zh' else 'False positives')
                ax.set_ylabel('漏判数' if lang=='zh' else 'Misses')
                ax.spines[['top','right']].set_visible(False)
                ax.grid(alpha=.2)
                ax.legend(frameon=False,fontsize=8)
            fig.savefig(OUT/f'cost-tradeoff.{lang}.png',dpi=220)
            plt.close(fig)
        robust_path=ROBUST/'evaluation-summary.json'
        if robust_path.exists():
            evaluated=json.loads(robust_path.read_text())
            fig,axes=plt.subplots(1,2,figsize=(9.5,3),layout='constrained')
            for domain,ax in zip(['cofe_partial','arcnet_partial'],axes):
                rows=[next(r for r in evaluated['records'] if r['domain']==domain and r['policy']==policy) for policy in ['old_calibrated','robust_calibrated']]
                ax.bar([0,1],[r['fn'] for r in rows],color='#176c5b',label='漏判' if lang=='zh' else 'Misses')
                ax.bar([0,1],[r['fp'] for r in rows],bottom=[r['fn'] for r in rows],color='#b69567',label='误报' if lang=='zh' else 'False positives')
                ax.set_xticks([0,1],['旧主干','新主干'] if lang=='zh' else ['Prior backbone','New backbone'])
                ax.set_title(('部分改善首拍' if domain=='cofe_partial' else '持续混浊首拍') if lang=='zh' else ('Partial-correction first view' if domain=='cofe_partial' else 'Persistent-haze first view'))
                ax.set_ylabel('错误数 / 6,217 张' if lang=='zh' else 'Errors / 6,217 images')
                for i,row in enumerate(rows):
                    ax.text(i,row['errors']+20,str(row['errors']),ha='center',fontsize=10)
                ax.set_ylim(0,max(r['errors'] for r in rows)*1.3)
                ax.spines[['top','right']].set_visible(False)
                ax.legend(frameon=False,fontsize=8,loc='upper right')
            fig.savefig(OUT/f'robust-first-view.{lang}.png',dpi=220)
            plt.close(fig)


def markdown(summary,training,robust):
    roles=pd.read_csv(RUN/'dataset-roles.csv',keep_default_na=False)
    old_validation=pd.read_csv(ROOT/'runs/followup_20261115/seed20261115/quota65_mixed50/validation_checkpoints/update_002400.csv')
    old_brier=float(old_validation.assign(squared_error=(old_validation.prediction-old_validation.label)**2).groupby('source').squared_error.mean().mean())
    def results_table(lang):
        lines=['| 策略 | 部分改善：错误（漏判 / 误报） | 持续混浊：错误（漏判 / 误报） |','|---|---:|---:|'] if lang=='zh' else ['| Policy | Partial correction: errors (misses / false positives) | Persistent haze: errors (misses / false positives) |','|---|---:|---:|']
        for policy in NAMES:
            a=get(summary,'cofe_partial',policy)
            b=get(summary,'arcnet_partial',policy)
            lines.append(f'| {NAMES[policy][0 if lang=="zh" else 1]} | {a["errors"]} ({a["fn"]} / {a["fp"]}) | {b["errors"]} ({b["fn"]} / {b["fp"]}) |')
        return '\n'.join(lines)
    def comparisons(lang):
        lines=[]
        for candidate,control,labelzh,labelen in [
            ('memory_detail','newest_detail','同序列的证据融合','Fusion under the same queue'),
            ('memory_task','memory_detail','融合后的动作价值','Action value after fusion'),
            ('memory_task','newest_task','融合与动作学习的联合效果','Combined memory and action learning')]:
            numbers=[]
            for domain in ['cofe_partial','arcnet_partial']:
                row=next(r for r in summary['paired_primary_budget'] if r['domain']==domain and r['source']=='ALL' and r['candidate']==candidate and r['control']==control)
                low,high=[100*x for x in row['interval_95']]
                condition=('部分改善' if domain=='cofe_partial' else '持续混浊') if lang=='zh' else ('partial correction' if domain=='cofe_partial' else 'persistent haze')
                numbers.append(condition+' '+f'{row["errors_delta"]:+d}'+(f' 个错误，95% 区间 [{low:+.2f}, {high:+.2f}] 个百分点' if lang=='zh' else f' errors; 95% interval [{low:+.2f}, {high:+.2f}] percentage points'))
            lines.append(f'- **{labelzh if lang=="zh" else labelen}**：'+('；'.join(numbers) if lang=='zh' else '; '.join(numbers))+'.')
        return '\n\n'.join(lines)
    def data_table(lang):
        lines=['| 疾病来源 | 新证据训练 | 动作训练 | 动作评价 |','|---|---:|---:|---:|'] if lang=='zh' else ['| Disease source | New evidence fitting | Action fitting | Acquisition evaluation |','|---|---:|---:|---:|']
        short={'DATASET_101/ACRIMA':'ACRIMA','DATASET_101/ODIR-5K':'ODIR-5K','Kaggle-Eye_diseases_classification':'Kaggle Eye Diseases','airogs-light-v2':'AIROGS-Light','airogs_original_rg':'AIROGS original RG','lag_part1':'LAG','hygd-1.1.0':'HYGD','glaucoma_third_party_mirror':'Glaucoma mirror','rim_one_dl':'RIM-ONE DL','fundus_avseg':'Fundus-AVSeg','les_av':'LES-AV'}
        for row in roles.itertuples():
            lines.append(f'| {short.get(row.source,row.source.upper())} | {row.train:,} | {row.acquisition_train:,} | {row.acquisition_evaluation:,} |')
        lines.append('| **'+('合计' if lang=='zh' else 'Total')+'** | **15,480** | **1,882** | **6,217** |')
        return '\n'.join(lines)
    def robust_text(lang):
        if robust.get('status')=='complete':
            return (f'另一条训练线已经完成 **1,200 次额外更新**，从旧疾病模型第 2,400 次更新初始化。训练使用 15,480 张训练图的干净与退化成对观察。2,046 张原验证图用于选择；选中额外第 **{robust["selected_additional_update"]}** 次更新，最后为第 1,200 次额外更新。在相同干净验证图上，14 个来源的平均 Brier 从旧模型的 **{old_brier:.4f}** 变为 **{robust["best_macro_brier"]:.4f}**；各来源在这个平均值中权重相同。该模型为后续重新生成动作特征提供新的主干。' if lang=='zh' else
                f'A separate training line completed **1,200 additional updates**, initialized from the prior disease model at update 2,400. It uses clean/degraded pairs from the 15,480-image training split and selects on the original 2,046 validation photographs. The selected checkpoint is additional update **{robust["selected_additional_update"]}**; the final checkpoint is additional update 1,200. On the same clean validation photographs, mean Brier across 14 sources changes from the prior model\'s **{old_brier:.4f}** to **{robust["best_macro_brier"]:.4f}**, weighting each source equally. This model supplies a new backbone for subsequent acquisition feature extraction.')
        update=robust.get('update',0)
        return (f'另一条 GPU 训练线正在进行额外 1,200 次微调；本报告快照为第 **{update}** 次更新。它从旧模型第 2,400 次更新初始化，同时学习干净图和全图失焦、光照、光斑及持续混浊图的标签，并约束两次观察的预测一致性。' if lang=='zh' else
                f'A separate GPU line is running 1,200 additional updates; this report captures update **{update}**. It starts from the prior update-2,400 model and learns labels for clean views and full-field blur, illumination, reflection and persistent haze, with paired probability consistency.')
    capacity=get(summary,'cofe_partial','memory_task')['retakes']
    diagnosis_zh='同样追加 3,735 次拍摄，在持续混浊条件下，新诊断头配合细节动作使错误由旧系统的 1,884 变为 1,705；部分改善条件下由 1,378 变为 1,409。这个比较包含诊断学习与阈值的共同变化。新模型内的历史融合分别少 5 个、多 16 个错误，说明目前主要可用增量在诊断表征与动作目标，历史融合可继续改进。'
    diagnosis_en='At the same 3,735 additional captures, the new diagnostic head with detail actions changes errors from 1,884 to 1,705 under persistent haze and from 1,378 to 1,409 under partial correction. This comparison includes both diagnostic learning and the threshold change. Within the new model, observed-history fusion yields five fewer and 16 more errors, respectively. The useful development direction currently centers on diagnostic representations and action objectives, while fusion remains a component to improve.'
    zh=f'''# 用有限拍摄预算提高筛查价值：诊断任务驱动的眼底主动采集

2026 年 12 月 2 日 · [English](multiview-acquisition.en.md) · [中文 PDF](multiview-acquisition.zh.pdf)

**研究主线：让有限的拍摄机会获得更多诊断信息。** 系统从当前观察预测调整焦点、照明或反光之后的筛查收益；拿到新照片后，把已有照片一并用于判断，再决定下一次拍摄如何分配。这把拍摄动作、照片中的疾病证据和筛查判断接成一个可训练流程。

## 已完成的推进

本轮提取并使用联合训练集全部 **15,480 张图、15 个疾病来源**，重新训练三个诊断证据模型。动作模型使用 **1,882 张原验证照片、两个部分改善条件、3,764 个情景**。每个情景有 **16 种实际观察历史**，保留动作顺序与过程中看过的照片。评价使用原跨来源队列的 **6,217 张图、18 个来源**。

之前在 770 张 AIROGS 留出测试图的局部退化回放中，同样追加 462 次拍摄，连续任务策略错误 108，细节策略错误 144。本轮进一步研究部分改善、动作失败、持续混浊以及旧照片中的信息能否被利用。

方法创新围绕**动作的诊断收益**展开：把分类后果直接作为拍摄动作的训练监督，结合连续观察与不同数据集的疾病、质量和几何信息，让有限机会用于更值得获取的证据。预算直接决定可用拍摄次数。

{diagnosis_zh}

\\newpage

## 等量拍摄：诊断、融合与动作各带来什么

每种条件均评价同一组 6,217 张图，各来源分别分配约每张 0.6 次加拍，合计 **{capacity:,} 次**。表中的新证据模型统一用概率 0.5 判阳性；旧模型保留阈值 0.599103。前两行展示旧系统，其余行在同一个新模型内比较证据与动作。

{results_table('zh')}

![同等拍摄预算下的分类错误率；每种条件均为 6,217 张跨来源图像。](budget.zh.png){{width=99%}}

{comparisons('zh')}

差值均为候选减对照；负数表示减少错误。配对区间按已有图像关联组重采样 2,000 次，保持拍摄队列固定。相同细节动作下的三种新证据策略采用完全相同的逐图拍摄顺序。

\\newpage

## 现有数据怎样进入研究

{data_table('zh')}

疾病来源保留各自标签含义：AIROGS 表示转诊需求，其他来源包括青光眼诊断和视神经病变。新证据训练使用来源与类别的平方根反比采样，使小来源也能参与更新。PAPILA、ACRIMA、HYGD、RIM-ONE DL 与镜像队列承担评价；Chaksu 同时提供训练疾病照片和视盘轮廓监督。

质量与几何数据提供另外几类监督。FIQS 的人工质量分数、EyeQ 的质量等级已有训练模型；FunPiQ 的 100 张像素标注训练了本轮使用的像素质量特征。Chaksu 轮廓定位器的训练与选择为 414 / 103 张，另有 229 张几何评价。Real Fundus 的 60 对实拍用于既有质量排序校准，HRF 的 18 对用于跨来源排序回放。可靠匹配的 8 张 JustRAIGS 保留结构征象信息，可用于解释模型关注的区域。

\\newpage

## 新方法与正在发展的创新点

每次观察的疾病特征、概率和像素质量共同描述当前证据。融合网络读取最新与历史平均特征、各次预测的范围与差异、已尝试动作。训练时以 30% 概率去掉旧照片，使同一个网络也能完成只用最新照片的对照。

在内部 30% 关联组留出上，按分来源 Brier 损失选中第 **{training['selected_updates']}** 次更新，再拟合三个种子。Brier 是预测概率与标签的平方差。动作模型的训练目标来自三折关联组交叉拟合，表示加入一次新观察后的 Brier 下降。运行时只读取已经取得的照片，按预计收益分配下一次拍摄。

{robust_text('zh')}

本轮动作结果来自 CoFe / ArcNet 作者代码生成的部分改善回放，复用先前已评价队列；另一条主干训练的验证结果来自原始干净验证图。这两组结果分别对应采集策略与疾病训练。下一步把新的鲁棒特征接入同一采集流程，并扩展到更多真实同眼照片，观察任务收益如何随连续拍摄积累。

论文可以围绕“**诊断信息驱动的主动拍摄**”展开：疾病数据使模型识别什么信息有用，质量数据描述哪些信息被遮蔽，动作模型学习怎样获得这些信息，连续证据融合保留已经付出拍摄成本的观察。已有眼底质量反馈与动态特征获取研究提供背景，本文的具体研究对象是眼底拍摄动作及其对筛查判断的影响。

相关研究：[眼底质量反馈，Wang 等，2025](https://doi.org/10.1038/s41598-025-10859-5)；[动态特征获取，Kachuee 等，2019](https://doi.org/10.1109/TNNLS.2018.2880403)；[CoFe-Net](https://arxiv.org/abs/2005.05594)；[ArcNet](https://github.com/liamheng/Annotation-free-Fundus-Image-Enhancement)。

[运行手册](../../../operations/multiview-acquisition-runbook.md) · [完整结果](../../../../runs/multiview_acquisition_20261202/evaluation-summary.json) · [逐图复算](../../../../runs/multiview_acquisition_20261202/verification.json)
'''
    en=f'''# Improving screening value with limited capture budgets: task-directed fundus acquisition

December 2, 2026 · [中文](multiview-acquisition.zh.md) · [English PDF](multiview-acquisition.en.pdf)

**Research direction: obtain more diagnostic information from a limited number of captures.** The system predicts screening benefit from adjusting focus, illumination or reflection. After receiving another photograph, it combines the observations already obtained and reallocates the next capture. Camera actions, disease evidence and screening decisions form a trainable workflow.

## Completed progress

This round extracts and uses all **15,480 photographs from 15 disease training sources** to fit three diagnostic evidence models. Acquisition fitting uses **1,882 original validation photographs, two partial-correction conditions and 3,764 episodes**. Each episode supports **16 observed histories**, retaining action order and the photographs seen along the way. Evaluation uses the existing **6,217-image, 18-source** cross-source cohort.

Previously, local-degradation replay on 770 reserved AIROGS test photographs yielded 108 errors with sequential task value and 144 with detail value, at the same 462 additional captures. This round extends the study to partial correction, action failures, persistent haze and the information retained in earlier photographs.

The method centers on **diagnostic value of actions**: classification consequences directly supervise camera-action learning, while sequential observations and disease, quality and geometric information from different datasets support evidence acquisition. Capture budgets determine available opportunities directly.

{diagnosis_en}

\\newpage

## Equal captures: diagnosis, memory and actions

Each condition evaluates the same 6,217 photographs. Source-specific allocations provide roughly 0.6 additional captures per photograph, totaling **{capacity:,} captures**. New evidence models use a common probability threshold of 0.5; prior models retain 0.599103. The first two rows describe the previous system. The remaining rows compare evidence and actions within the same new model.

{results_table('en')}

![Classification error at matched capture budgets; each condition uses 6,217 cross-source photographs.](budget.en.png){{width=99%}}

{comparisons('en')}

Differences are candidate minus control; negative values mean fewer errors. Paired intervals resample known image-association groups 2,000 times with fixed allocations. The three new evidence strategies under detail-directed actions share exactly the same per-image acquisition order.

\\newpage

## Roles of the available datasets

{data_table('en')}

Disease sources retain their label definitions: AIROGS labels referral need, while other sources include glaucoma diagnosis and optic neuropathy. Inverse-square-root source-class sampling lets smaller sources contribute to updates. PAPILA, ACRIMA, HYGD, RIM-ONE DL and the mirror corpus provide evaluation. Chaksu contributes disease training photographs and disc contours.

Quality and geometry provide additional supervision. Existing models use FIQS human quality scores and EyeQ grades. The 100 FunPiQ pixel annotations train the frozen quality features used in this fusion model. Chaksu disc localization uses 414 fitting and 103 selection photographs, with 229 separate geometric evaluation photographs. The 60 Real Fundus pairs provide existing quality-ranking calibration; 18 HRF pairs provide cross-source ranking replay. Eight reliably matched JustRAIGS photographs retain structural signs for interpreting regions of interest.

\\newpage

## Method and developing contribution

Disease representations, probabilities and pixel quality describe each observation. The fusion network reads current and mean observed representations, the range and dispersion of observed predictions, and attempted actions. Dropping past photographs with probability 30% during fitting lets the same network support a current-only comparison.

An internal 30% association-group holdout selects update **{training['selected_updates']}** by mean source-specific Brier loss, followed by three-seed fitting. Brier is the squared difference between a probability and its label. Acquisition regressors learn three-fold group-out-of-fold Brier reductions from adding an observation. At inference, only already acquired photographs enter the model; predicted benefit ranks the next capture.

{robust_text('en')}

Acquisition results use partial-correction replay generated with the CoFe / ArcNet authors' code on the previously evaluated cohort. The separate backbone line validates on the original clean validation photographs. These results describe acquisition policy and disease training, respectively. The next step connects the new robust representations to the same acquisition workflow and extends the study to more real same-eye photographs, measuring how diagnostic value accumulates across captures.

The paper can center on **diagnostic-information-driven active photography**: disease labels teach which evidence matters, quality labels describe obscured information, acquisition models learn how to obtain it, and evidence fusion retains observations whose capture cost has already been paid. Fundus quality feedback and dynamic feature acquisition provide context; the concrete study concerns fundus camera actions and their effects on screening decisions.

Related work: [fundus quality feedback, Wang et al., 2025](https://doi.org/10.1038/s41598-025-10859-5); [dynamic feature acquisition, Kachuee et al., 2019](https://doi.org/10.1109/TNNLS.2018.2880403); [CoFe-Net](https://arxiv.org/abs/2005.05594); [ArcNet](https://github.com/liamheng/Annotation-free-Fundus-Image-Enhancement).

[Runbook](../../../operations/multiview-acquisition-runbook.en.md) · [Complete results](../../../../runs/multiview_acquisition_20261202/evaluation-summary.json) · [Per-image verification](../../../../runs/multiview_acquisition_20261202/verification.json)
'''
    for lang,content in [('zh',zh),('en',en)]:
        alias=('GFID / Harvard 复制数据与 KEH 官方文件一致，按 KEH 使用；原 AIROGS 5,000 张候选图与 Light 来自同一母库，保留的 3 张独立 RG 图进入本轮疾病训练。来源复制版本与原图池分别记录，避免把相同图像当作额外训练规模。' if lang=='zh' else
               'The GFID / Harvard copy matches official KEH files and is used under KEH. The original 5,000-image AIROGS candidate pool shares the Light parent source; three retained independent RG photographs enter disease training. Copy releases and original-image pools retain their source identities and image counts.')
        marker='\\newpage\n\n## 新方法与正在发展的创新点' if lang=='zh' else '\\newpage\n\n## Method and developing contribution'
        content=content.replace(marker,alias+'\n\n'+marker)
        cost_path=RUN/'cost_sensitive/summary.json'
        if cost_path.exists():
            cost=json.loads(cost_path.read_text())
            lead=('在同一个融合模型中，直接按分类错误训练动作，使部分改善条件下、相同 3,735 次加拍的错误从 **1,404 降到 1,372**。提高漏判权重还能调整漏判与误报的分配。这是本轮对诊断任务驱动采集的直接推进。' if lang=='zh' else
                  'Within the same fusion model, training actions directly on classification errors changes partial-correction errors from **1,404 to 1,372** at the same 3,735 additional captures. Increasing miss weight also changes the balance of misses and false positives. This directly advances task-directed acquisition in this round.')
            anchor=diagnosis_zh if lang=='zh' else diagnosis_en
            content=content.replace(anchor,anchor+'\n\n'+lead)
            def cost_table(language):
                lines=['| 证据策略 / 漏判权重 | 部分改善：漏判 / 误报 | 持续混浊：漏判 / 误报 |','|---|---:|---:|'] if language=='zh' else ['| Evidence / miss weight | Partial correction: misses / false positives | Persistent haze: misses / false positives |','|---|---:|---:|']
                for name,label in [('single','最新照片' if language=='zh' else 'Current view'),('memory','证据融合' if language=='zh' else 'Evidence fusion')]:
                    for ratio in [1,2,4]:
                        a=next(r for r in cost['records'] if r['domain']=='cofe_partial' and r['policy']==f'{name}_cost{ratio}' and r['budget']==.6)
                        b=next(r for r in cost['records'] if r['domain']=='arcnet_partial' and r['policy']==f'{name}_cost{ratio}' and r['budget']==.6)
                        lines.append(f'| {label} / {ratio} | {a["fn"]} / {a["fp"]} | {b["fn"]} / {b["fp"]} |')
                return '\n'.join(lines)
            section=(f'''\\newpage

## 按筛查目标学习拍摄机会的用途

进一步训练 **18 个动作回归头**，直接预测“漏判权重 × 漏判 + 误报”的减少，另加 0.1 倍连续 Brier 信号。权重 1、2、4 表示三种明确的研究目标。模型、概率阈值和总拍摄次数保持一致；变化来自动作收益目标。

{cost_table('zh')}

![相同 3,735 次加拍下的漏判与误报。点旁数字为漏判权重；每种条件包含 6,217 张图。](cost-tradeoff.zh.png){{width=98%}}

在融合模型中，按等权分类错误学习动作使部分改善条件的错误从细节动作的 **1,404 降到 1,372**，少 32 个；配对 95% 错误率差区间为 [−1.04，−0.03] 个百分点。持续混浊时，错误由 1,721 变为 1,727。提高漏判权重从 1 到 4，使融合策略的漏判从 **565 降到 525**、从 **937 降到 884**；对应误报从 807 到 864、从 790 到 867。

这说明拍摄模型能响应具体筛查目标，在相同资源下改变漏判与误报的分配。目标权重是可调的研究设定；完整三权重、两证据策略与五种预算都保存在结果中。

''' if lang=='zh' else f'''\\newpage

## Learning capture allocation for explicit screening objectives

An additional **18 action regression heads** predict reductions in “miss weight × misses + false positives,” with a continuous Brier term weighted by 0.1. Weights 1, 2 and 4 specify three research objectives. Evidence models, probability thresholds and total capture counts are fixed; the action-value objective changes.

{cost_table('en')}

![Misses and false positives at the same 3,735 additional captures. Numbers indicate miss weights; each condition uses 6,217 photographs.](cost-tradeoff.en.png){{width=98%}}

For fusion, actions trained on equal-weight classification errors reduce partial-correction errors from detail allocation's **1,404 to 1,372**, a difference of 32; the paired 95% error-rate interval is [−1.04, −0.03] percentage points. Under persistent haze, errors change from 1,721 to 1,727. Raising miss weight from 1 to 4 changes fusion misses from **565 to 525** and **937 to 884**, while false positives change from 807 to 864 and 790 to 867, respectively.

Capture models can therefore respond to an explicit screening objective and change the allocation of misses and false positives at fixed resources. Weights are adjustable research settings. Results retain all three weights, both evidence strategies and five budgets.

''')
            marker='\\newpage\n\n## 现有数据怎样进入研究' if lang=='zh' else '\\newpage\n\n## Roles of the available datasets'
            content=content.replace(marker,section+marker)
        robust_path=ROBUST/'evaluation-summary.json'
        if robust_path.exists():
            evaluated=json.loads(robust_path.read_text())
            rows=['| 阈值规则 / 主干 | 部分改善：错误（漏判 / 误报） | 持续混浊：错误（漏判 / 误报） |','|---|---:|---:|'] if lang=='zh' else ['| Threshold rule / backbone | Partial: errors (misses / false positives) | Haze: errors (misses / false positives) |','|---|---:|---:|']
            headline=('另行训练的新主干在这套 6,217 张图的退化首拍上、统一阈值 0.5 且不加拍时，部分改善条件少 **122 个错误**，持续混浊条件少 **150 个错误**。它改善了退化图的诊断表征，动作学习则决定追加拍摄资源的用途。' if lang=='zh' else
                      'The separately trained backbone makes **122 fewer errors under partial correction and 150 fewer under persistent haze** on the same 6,217-image first observations at a common 0.5 threshold and no retakes. It improves diagnostic representations under degradation; action learning determines how additional capture resources are used.')
            anchor=diagnosis_zh if lang=='zh' else diagnosis_en
            content=content.replace(anchor,anchor+'\n\n'+headline)
            for policy,labelzh,labelen in [('old_05','统一 0.5 / 旧','Common 0.5 / prior'),('robust_05','统一 0.5 / 新','Common 0.5 / new'),
                ('old_calibrated','原验证校准 / 旧','Validation calibration / prior'),('robust_calibrated','原验证校准 / 新','Validation calibration / new')]:
                a=next(r for r in evaluated['records'] if r['domain']=='cofe_partial' and r['policy']==policy)
                b=next(r for r in evaluated['records'] if r['domain']=='arcnet_partial' and r['policy']==policy)
                rows.append(f'| {labelzh if lang=="zh" else labelen} | {a["errors"]} ({a["fn"]} / {a["fp"]}) | {b["errors"]} ({b["fn"]} / {b["fp"]}) |')
            delta=[]
            for domain in ['cofe_partial','arcnet_partial']:
                row=next(r for r in evaluated['paired'] if r['source']=='ALL' and r['domain']==domain and r['calibrated'])
                delta.append(row['errors_delta'])
            section=(f'''\\newpage

## 新主干在退化首拍上能做什么

完成 1,200 次额外训练后，使用选中的额外第 **{evaluated['selected_additional_update']}** 次更新，在同一 18 来源、6,217 张图的退化首拍上推理，**不追加拍摄**。训练使用解析生成的全图失焦、照明、光斑与持续色雾；本表评价仍使用 CoFe / ArcNet 作者代码的情景。

{chr(10).join(rows)}

![原验证阴性 95% 分位数校准后，旧／新主干在同一退化首拍上的漏判与误报；每种条件均为 6,217 张图。](robust-first-view.zh.png){{width=98%}}

两套主干分别用原 AIROGS 验证阴性分数的 95% 分位数定阈值，旧为 0.599103，新为 **{evaluated['threshold']:.6f}**。阈值只使用原验证照片拟合。校准比较中的新减旧错误为 **{delta[0]:+d}、{delta[1]:+d}**；同时给出统一 0.5 阈值的结果，以呈现主干与校准的作用。

这条训练线提供新的诊断表征。本报告的动作比较使用此前固定主干和新证据模型；下一轮将重新提取这套主干的动作特征，并训练拍摄收益。

''' if lang=='zh' else f'''\\newpage

## What the new backbone does on degraded first observations

After 1,200 additional training updates, the selected additional update **{evaluated['selected_additional_update']}** runs on the same 6,217-image, 18-source degraded first observations, with **no additional captures**. Training uses analytic full-field blur, illumination, reflections and persistent colored haze. This table evaluates the CoFe / ArcNet authors' replay scenarios.

{chr(10).join(rows)}

![Misses and false positives on the same first observations after calibration to original validation negatives' 95th percentiles; each condition uses 6,217 photographs.](robust-first-view.en.png){{width=98%}}

Each backbone is calibrated to the original AIROGS validation negatives' 95th percentile: 0.599103 for the prior model and **{evaluated['threshold']:.6f}** for the new one. Only original validation photographs fit thresholds. New-minus-prior calibrated error counts are **{delta[0]:+d} and {delta[1]:+d}**. Common 0.5-threshold results also show the roles of representation and calibration.

This training line provides new diagnostic representations. Acquisition comparisons in this report use the prior fixed backbone and new evidence model; subsequent work extracts action features from the new backbone and trains capture value.

''')
            marker='\\newpage\n\n## 新方法与正在发展的创新点' if lang=='zh' else '\\newpage\n\n## Method and developing contribution'
            content=content.replace(marker,section+marker)
        (OUT/f'multiview-acquisition.{lang}.md').write_text(content,encoding='utf-8')


def render():
    BUILD.mkdir(parents=True,exist_ok=True)
    records={}
    for lang in ['zh','en']:
        stem=f'multiview-acquisition.{lang}'
        tex=OUT/f'{stem}.tex'
        subprocess.run(['pandoc',str(OUT/f'{stem}.md'),'-s','-t','latex','-o',str(tex),
            '-V','mainfont=Cambria','-V','CJKmainfont=Microsoft YaHei','-V','monofont=Consolas',
            '-V','fontsize=10pt','-V','geometry:margin=0.65in','-V','colorlinks=true'],cwd=OUT,check=True,capture_output=True)
        content=tex.read_text(encoding='utf-8').replace('\\begin{figure}','\\begin{figure}[H]')
        content=content.replace('\\begin{document}','\\usepackage{float}\n\\setCJKmonofont{Microsoft YaHei}\n'+
            ('\\renewcommand{\\figurename}{图}\n' if lang=='zh' else '')+'\\begin{document}')
        tex.write_text(content,encoding='utf-8')
        for iteration in range(2):
            process=subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error',f'-output-directory={BUILD}',str(tex)],
                cwd=OUT,capture_output=True)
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
                x=(i%2)*850+(850-im.width)//2
                y=(i//2)*1140+30
                sheet.paste(im,(x,y))
                ImageDraw.Draw(sheet).text((x,y-20),f'{lang.upper()} page {start+i+1}',fill='black')
            sheet.save(BUILD/f'contact-{lang}-{start//4+1}.jpg',quality=97)
        log=(BUILD/f'{stem}-build1.log').read_text(errors='replace')
        records[lang]=dict(pages=len(pages),overfull_boxes=log.count('Overfull \\hbox'),
                           missing_characters=log.count('Missing character'))
    (BUILD/'render-verification.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
    print(json.dumps(records,indent=2))


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    summary=json.loads((RUN/'evaluation-summary.json').read_text())
    training=json.loads((RUN/'training-summary.json').read_text())
    robust_path=ROBUST/'training-summary.json'
    robust=json.loads(robust_path.read_text()) if robust_path.exists() else json.loads((ROBUST/'status.json').read_text())
    figures(summary)
    markdown(summary,training,robust)
    render()


if __name__=='__main__':
    main()
