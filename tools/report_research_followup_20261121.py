"""Build bilingual research synthesis, figures, PDFs, and review renders."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch
import numpy as np
from PIL import Image, ImageDraw, ImageOps
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'docs/progress/2026-11-21'
BUILD = ROOT/'.build/research-followup-20261121'
SEEDS = ('20261115', '20261116', '20261117')
COLORS = ['#205d86', '#b86631', '#318573', '#a74060', '#755e9e', '#748590']
POLICIES = ['e_uncertainty','e_quality','r_uncertainty','stack_uncertainty',
            'e_negative_risk','er_negative_risk','er_shortlist_negative_risk',
            'er_same_quota','er_total_error','er_expected_gain_cost10']
LABELS = {
    'zh': ['E 不确定性','E 加全图质量','R 不确定性','双模型分类＋不确定性',
           'E 仅复核判阴','E＋R 仅复核判阴','20% 候选池后双模型复核',
           '双模型保持原名额','双模型总错误风险','双模型预期收益，漏诊代价 10'],
    'en': ['E uncertainty','E + whole-image quality','R uncertainty','Stacked classifier + uncertainty',
           'E: negative calls only','E + R: negative calls only','20% shortlist, then E + R',
           'E + R, original call quotas','E + R, total-error priority','E + R, expected gain; miss cost 10']}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pretty(x, digits=1):
    return f'{x:.{digits}f}'


def names(lang):
    return dict(zip(POLICIES, LABELS[lang]))


def style(ax):
    ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y', color='#ccd4da', alpha=.5)
    ax.set_axisbelow(True)


def figures(r):
    font = font_manager.FontProperties(fname='C:/Windows/Fonts/msyh.ttc').get_name()
    for lang in ('zh','en'):
        plt.rcParams.update({'font.family':font if lang=='zh' else 'DejaVu Sans',
                             'font.size':10,'axes.unicode_minus':False})
        label = names(lang)
        selected = ['e_uncertainty','e_negative_risk','er_negative_risk','er_shortlist_negative_risk']
        fig, axes = plt.subplots(1,2,figsize=(8.4,3.5),layout='constrained')
        for panel, (stage, ax) in enumerate(zip(('budget_end','validation_selected'),axes)):
            for j, key in enumerate(selected):
                values = [r['by_stage'][stage][seed]['airogs']['scenarios']['observed']['policies'][key]['photo_counts']['fn_remaining'] for seed in SEEDS]
                x = np.arange(3)+(j-1.5)*.14
                ax.scatter(x,values,color=COLORS[j],marker=['o','s','^','D'][j],s=40,label=label[key],zorder=3)
                ax.plot(x,values,color=COLORS[j],alpha=.45,lw=.9)
            ax.set_xticks(np.arange(3),['15','16','17'])
            ax.set_xlabel('随机种子末两位' if lang=='zh' else 'Last two digits of seed')
            ax.set_ylabel('复核名单外漏诊 / 380 张阳性' if lang=='zh' else 'Misses outside review / 380 positives')
            ax.set_title(('第 2,400 次更新','验证集选中权重')[panel] if lang=='zh' else ('Update 2,400','Validation-selected weights')[panel])
            ax.set_ylim(bottom=0)
            style(ax)
        handles,labels=axes[0].get_legend_handles_labels()
        fig.legend(handles,labels,loc='outside lower center',ncol=2,fontsize=8)
        fig.savefig(OUT/f'routing-seeds.{lang}.png',dpi=185)
        plt.close(fig)

        effects = [('e_negative_risk_minus_e_uncertainty','名额分配' if lang=='zh' else 'Call allocation'),
                   ('er_negative_risk_minus_e_negative_risk','第二模型增量' if lang=='zh' else 'Second model'),
                   ('erq_negative_risk_minus_er_negative_risk','全图质量增量' if lang=='zh' else 'Whole-image quality'),
                   ('er_shortlist_negative_risk_minus_er_negative_risk','限制候选池' if lang=='zh' else 'Restrict shortlist')]
        fig,ax=plt.subplots(figsize=(7.5,2.8),layout='constrained')
        summary=r['summary']['budget_end']['airogs']['scenarios']['observed']['contrasts']
        for j,(key,description) in enumerate(effects):
            record=summary[key]['remaining_fn_per1000']
            factor=773/1000
            low,high=np.array(record['paired_95pct_fixed_seeds'])*factor
            mean=record['mean']*factor
            ax.plot([low,high],[j,j],color=COLORS[j],lw=2)
            ax.scatter(mean,j,color=COLORS[j],s=42,zorder=3)
            ax.scatter(np.array(record['per_seed'])*factor,np.full(3,j)+.12,color=COLORS[j],facecolors='none',s=25)
        ax.axvline(0,color='#758693',ls='--',lw=1)
        ax.set_yticks(range(4),[description for _,description in effects])
        ax.invert_yaxis()
        ax.set_xlabel('新增方法减对照：剩余漏诊数差（78 张复核）' if lang=='zh' else 'New method minus control: remaining misses (78 reviews)')
        style(ax)
        fig.savefig(OUT/f'routing-effects.{lang}.png',dpi=185)
        plt.close(fig)

        keys=['e_uncertainty','e_quality','r_uncertainty','stack_uncertainty','er_same_quota',
              'er_negative_risk','er_total_error','er_expected_gain_cost10']
        scenario=r['summary']['budget_end']['airogs']['scenarios']['prevalence_3_2pct']['policies']
        fig,ax=plt.subplots(figsize=(8.4,4.0),layout='constrained')
        offsets=[(6,8),(-12,-3),(-9,9),(5,-12),(6,-10),(6,0),(6,5),(-10,-10)]
        for i,key in enumerate(keys):
            entry=scenario[key]
            x,y=entry['expected_final_fp_per1000'],entry['expected_final_fn_per1000']
            ax.scatter(x,y,s=50,color=COLORS[i%6],label=f'{i+1}. {label[key]}')
            ax.annotate(str(i+1),(x,y),xytext=offsets[i],textcoords='offset points',fontsize=8,
                        color=COLORS[i%6])
        ax.set(xlabel='预期最终误报 / 千张' if lang=='zh' else 'Expected final false positives / 1,000',
               ylabel='预期最终漏诊 / 千张' if lang=='zh' else 'Expected final misses / 1,000')
        ax.set_title('3.2% 转诊阳性，10% 复核；阅片灵敏度 86%，特异度 96.4%' if lang=='zh' else
                     '3.2% referable, 10% review; assumed reader Se 86%, Sp 96.4%',fontsize=10)
        ax.margins(x=.25,y=.25)
        style(ax)
        fig.legend(loc='outside lower center',ncol=2,fontsize=7.5)
        fig.savefig(OUT/f'human-tradeoff.{lang}.png',dpi=185)
        plt.close(fig)

        fig,axes=plt.subplots(1,3,figsize=(8.6,3.0),layout='constrained')
        for j,seed in enumerate(SEEDS):
            d=r['by_stage']['budget_end'][seed]['airogs']['diagnostics']
            vals=[d['e_misses'],d['r_positive_among_e_misses'],d['both_miss']]
            ax=axes[j]
            ax.bar(range(3),vals,color=COLORS[:3],width=.66)
            for x,value in enumerate(vals): ax.text(x,value+.5,str(value),ha='center',fontsize=10)
            ax.set_xticks(range(3),['E 漏诊','R 判阳','共同漏诊'] if lang=='zh' else ['E misses','R flags','Both miss'],fontsize=8)
            ax.set_title(f'{seed}')
            ax.set_ylim(0,max(vals)*1.2+2)
            style(ax)
        axes[0].set_ylabel('照片数' if lang=='zh' else 'Photographs')
        fig.savefig(OUT/f'complementarity.{lang}.png',dpi=185)
        plt.close(fig)

        fig,ax=plt.subplots(figsize=(8.6,3.3),layout='constrained')
        ax.set(xlim=(0,10),ylim=(0,4));ax.axis('off')
        boxes = [(.1,1.55,1.7,.8,'眼底首拍' if lang=='zh' else 'First fundus photo'),
                 (2.2,2.6,2.6,.95,'视盘信息是否可判读？\n尚需人工标注验证' if lang=='zh' else 'Is disc information assessable?\nRequires reader annotation'),
                 (2.2,.4,2.6,.95,'疾病模型＋校准\n先区分判阳／判阴' if lang=='zh' else 'Disease models + calibration\nSeparate positive / negative calls'),
                 (6.0,2.6,3.5,.95,'不可判读：重拍或临床检查\n记录重拍后可判读性与转诊结果' if lang=='zh' else 'Unassessable: retake / clinical exam\nMeasure assessability and referral outcome'),
                 (6.0,.4,3.5,.95,'判阳转诊；判阴按预期纠错收益复核\n工作量分别记录' if lang=='zh' else 'Refer positives; review negatives by gain\nRecord each workload separately')]
        for x,y,w,h,text in boxes:
            ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.06',linewidth=1,
                                       edgecolor='#4f6b7b',facecolor='#edf4f7'))
            ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=8.4)
        for begin,end in [((1.8,2),(2.2,3.05)),((1.8,2),(2.2,.85)),((4.8,3.05),(6,3.05)),((4.8,.85),(6,.85))]:
            ax.annotate('',xy=end,xytext=begin,arrowprops=dict(arrowstyle='->',color='#4f6b7b',lw=1.4))
        fig.savefig(OUT/f'proposed-workflow.{lang}.png',dpi=185)
        plt.close(fig)


def table(r, lang, stage='budget_end', weighted=False):
    labels=names(lang)
    scenario='prevalence_3_2pct' if weighted else 'observed'
    summary=r['summary'][stage]['airogs']['scenarios'][scenario]['policies']
    if weighted:
        header='| 方案 | 名单外漏诊 | 名单外误报 | 预期最终漏诊 | 预期最终误报 |' if lang=='zh' else '| Policy | Misses outside | FP outside | Expected misses | Expected FP |'
        keys=['e_uncertainty','e_quality','r_uncertainty','stack_uncertainty','er_same_quota','er_negative_risk','er_total_error','er_expected_gain_cost10']
        rows=[]
        for key in keys:
            p=summary[key]
            rows.append(f"| {labels[key]} | {p['remaining_fn_per1000']:.2f} | {p['remaining_fp_per1000']:.2f} | {p['expected_final_fn_per1000']:.2f} | {p['expected_final_fp_per1000']:.2f} |")
    else:
        header='| 方案 | 剩余漏诊，三种子 | 平均漏诊 | 平均误报 |' if lang=='zh' else '| Policy | Remaining misses, three seeds | Mean misses | Mean FP |'
        keys=['e_uncertainty','e_quality','r_uncertainty','stack_uncertainty','e_negative_risk','er_negative_risk','er_shortlist_negative_risk','er_same_quota']
        rows=[]
        for key in keys:
            counts=[r['by_stage'][stage][seed]['airogs']['scenarios']['observed']['policies'][key]['photo_counts'] for seed in SEEDS]
            misses=' / '.join(str(x['fn_remaining']) for x in counts)
            rows.append(f"| {labels[key]} | {misses} | {np.mean([x['fn_remaining'] for x in counts]):.1f} | {np.mean([x['fp_remaining'] for x in counts]):.1f} |")
    return '\n'.join([header,'|---|---:|---:|---:|'+('---:|' if weighted else ''),*rows])


def effect_text(r, key, metric='remaining_fn_per1000', weighted=False):
    scenario='prevalence_3_2pct' if weighted else 'observed'
    record=r['summary']['budget_end']['airogs']['scenarios'][scenario]['contrasts'][key][metric]
    factor=1 if weighted else 773/1000
    low,high=np.array(record['paired_95pct_fixed_seeds'])*factor
    return f"{record['mean']*factor:+.2f} [{low:+.2f}, {high:+.2f}]"


def reports(r, inventory):
    s=r['summary']['budget_end']['airogs']
    original=s['scenarios']['observed']['policies']
    factor=773/1000
    efn=original['e_uncertainty']['remaining_fn_per1000']*factor
    enfn=original['e_negative_risk']['remaining_fn_per1000']*factor
    erfn=original['er_negative_risk']['remaining_fn_per1000']*factor
    allocation=effect_text(r,'e_negative_risk_minus_e_uncertainty')
    incremental=effect_text(r,'er_negative_risk_minus_e_negative_risk')
    quality=effect_text(r,'erq_negative_risk_minus_er_negative_risk')
    stack_miss=effect_text(r,'stack_uncertainty_minus_e_uncertainty')
    stack_fp=effect_text(r,'stack_uncertainty_minus_e_uncertainty',metric='remaining_fp_per1000')
    shortlist=effect_text(r,'er_shortlist_negative_risk_minus_er_negative_risk')
    hybrid=effect_text(r,'er_same_quota_minus_e_quality',weighted=True)
    auc=' / '.join(f'{s["auc"][m]:.4f}' for m in ('e','r','stack'))
    seed_updates='；'.join(f'{seed}: E {r["by_stage"]["validation_selected"][seed]["updates"]["e"]}, R {r["by_stage"]["validation_selected"][seed]["updates"]["r"]}' for seed in SEEDS)
    roles=inventory['roles']
    allocation_values=r['summary']['budget_end']['airogs']['scenarios']['observed']['contrasts']['e_negative_risk_minus_e_uncertainty']['remaining_fn_per1000']['per_seed']
    second_values=r['summary']['budget_end']['airogs']['scenarios']['observed']['contrasts']['er_negative_risk_minus_e_negative_risk']['remaining_fn_per1000']['per_seed']
    allocation_direction='三个种子均减少漏诊' if all(x<0 for x in allocation_values) else '不同种子的方向或幅度存在差异'
    second_direction='三个种子均减少漏诊' if all(x<0 for x in second_values) else '增益随种子变化'
    duration=sum(r['provenance'][seed]['training_summary']['elapsed_seconds'] for seed in SEEDS[:2])/60
    weighted=r['summary']['budget_end']['airogs']['scenarios']['prevalence_3_2pct']['policies']
    miss_reduction=weighted['e_uncertainty']['expected_final_fn_per1000']-weighted['er_negative_risk']['expected_final_fn_per1000']
    fp_increment=weighted['er_negative_risk']['expected_final_fp_per1000']-weighted['e_uncertainty']['expected_final_fp_per1000']
    tradeoff=(f'在当前阅片假设下，双模型全判阴复核相对 E 不确定性，每千张减少 {miss_reduction:.2f} 个最终漏诊、增加 {fp_increment:.2f} 个最终误报；每减少一个漏诊对应约 {fp_increment/miss_reduction:.1f} 个额外误报。这个比例可用于和站点讨论转诊能力。' if miss_reduction>0 and fp_increment>0 else
              '表中漏诊与误报的联合变化用于讨论目标站点的转诊能力，不能只根据单一漏诊值选择方案。')
    tradeoff_en=(f'Under the reader assumption, two-model all-negative review prevents {miss_reduction:.2f} final misses and adds {fp_increment:.2f} final false positives per 1,000 relative to E uncertainty: about {fp_increment/miss_reduction:.1f} additional false positives per prevented miss. This ratio informs discussion of referral capacity.' if miss_reduction>0 and fp_increment>0 else
                 'Joint changes in misses and false positives should inform site referral capacity; remaining misses alone do not select the policy.')
    zh=rf'''# Eye Sentinel：从实验结果推导有效的筛查改进

2026 年 11 月 21 日 · [English](research-synthesis.en.md) · [中文 PDF](research-synthesis.zh.pdf)

## 核心判断与目前进度

**下一步最值得研究的是：在有限复核名额下，区分原判方向，把名额用于能够被纠正的漏诊；同时将视盘信息缺失交给重拍或临床检查。** 疾病模型、人工复核和采集质量分别解决不同问题。将三者接成可评价的流程，比继续扩大全图质量灰区更有依据。

本轮补齐两个 ResNet-50 随机种子，各完成 2,400 次参数更新，与已有的第三种子及三个 EfficientNet-B0 对照共同评价。在相同 773 张 AIROGS 开发照片、78 个复核名额下，主模型按不确定性复核后平均仍漏诊 **{efn:.1f} 张**；将名额全部用于主模型判阴、分数较高的照片后为 **{enfn:.1f} 张**；双模型在判阴照片中排序后为 **{erfn:.1f} 张**。前一改动{allocation_direction}，第二模型{second_direction}。这些数值描述名单外错误，还需要核算误报与阅片后的最终结果。

| 已完成工作 | 当前证据与用途 |
|---|---|
| 原模型及质量模型训练 | 历史两套疾病模型、两套质量模型已完成；11 月 15 日六方案、三个种子的 18 组实验已完成。 |
| 退化机制验证 | 匹配失焦剂量及同眼照片标定各完成三个种子；标定轻失焦 AUROC 变化差为 +0.0151，但真实重拍后转诊收益尚未测得。 |
| 同协议架构复现 | 本轮补训后，两套架构各有三个相同种子的 2,400 次更新；采样及退化记录逐项一致。 |
| 本轮复核实验 | 直接换模型、双模型分类、判阴专门复核、保持原名额、质量增量、20% 候选池和阅片收益计算。 |
| 视盘信息检查 | 已准备 {inventory['images']} 张开发图的盲法标注材料；阅片者标注尚未取得。 |

数据版本为 **expanded_20261113**：训练 15,480 张，模型验证 2,046 张，规则开发 2,053 张。主要筛查分析使用 AIROGS 的 767 张模型验证图及 **773 张开发图：380 张转诊阳性、393 张阴性、772 个关联组**。阳性表示达到青光眼转诊标准。合并队列含其他诊断定义，仅作来源与稳健性分析。预留测试图尚未推理。

\newpage

## 一、实验证明哪一部分改动有用

下表统一使用第 2,400 次更新的权重，各规则复核 78 张。E 指 EfficientNet-B0，R 指 ResNet-50；每个模型在 AIROGS 验证阴性分数的第 95 百分位设置转诊阈值，高于阈值判阳。按不确定性复核指优先选择对数几率分数最接近转诊阈值的照片。三种子按 20261115、20261116、20261117 顺序列出，漏诊以 380 张阳性为分母，误报以 393 张阴性为分母。

{table(r,'zh')}

“E 仅复核判阴”在全部判阴照片中按 E 分数从高到低取 78 张。双模型方法在模型验证集上用两个分数的对数几率拟合逻辑回归，再在开发图上排序；加入质量只增加一个全图质量分数，拟合不接触开发标签。20% 候选池先用 E 在判阴照片中取 156 张，再由双模型取 78 张。保持原名额的方案沿用质量灰区的判阳名单及判阴名额，只重排判阴名单。

候选池比较使用已计算的 R 分数模拟选择，检验减少第二模型调用的代价；实际运行时应只对候选图推理，端到端速度仍需测量。

![每个点表示一个训练种子。左图固定更新数；右图使用各模型按既定验证标准选中的权重。](routing-seeds.zh.png){{width=98%}}

\newpage

## 二、拆开名额分配、模型互补与质量信息

![实心点为三个种子的均值，空心点为各个种子，横线为按关联组配对重抽样的 95% 区间。负值表示新增方法留下的漏诊较少。](routing-effects.zh.png){{width=96%}}

在 78 个复核名额下，**名额分配的漏诊差为 {allocation} 张**；在同样全部复核判阴的条件下，第二模型增量为 **{incremental} 张**；再加入全图质量分为 **{quality} 张**。将第二模型限定在 156 张候选图中，相对扫描全部判阴的差值为 **{shortlist} 张**。这些区间固定三个已训练种子，按同一批关联组配对重抽样 2,000 次，并在每次抽样匹配复核名额；它们不覆盖重新训练或重新拟合规则的全部变异。

这组对照区分了三个解释。改变名额分配即可改善漏诊时，应先采用无需增加模型的方案。第二模型是否值得增加，要看它相对同名额、同原判方向的主模型排序还能多纠正多少错误。全图质量是否有效，则看它在疾病分数已经进入排序后是否再提供信息。比较新疾病模型加质量与旧疾病模型，无法单独回答最后一个问题。

![在 E 漏诊照片中，R 判阳与两者共同判阴的数量。R 判阳表示参照阈值下能够提供另一种判断，不表示人工复核一定纠正。](complementarity.zh.png){{width=98%}}

本轮三个模型的 AIROGS 开发 AUROC 均值依次为 **E / R / 双模型分类 = {auc}**。AUROC 评价全体阳性与阴性的排序；复核后的漏诊数评价固定阈值和工作量下的流程，两者应分别阅读。两个架构也同时使用不同的 ImageNet 初始化，故这一比较估计的是架构及初始化共同改变的效果。

**联合两个模型的分数进行分类，再按不确定性复核，是下一轮独立验证的优先候选。** 在相同 78 个名额下，它相对 E 不确定性的漏诊差为 **{stack_miss} 张**，误报差为 **{stack_fp} 张**，三个固定预算种子两项都减少。这一方法同时改变了分类分数和复核顺序，需作为完整流程评价；同模型、同原判名额的对照继续用于分解收益来自哪里。

选中权重的结果也影响结论。按既定五来源 AUROC 均值选模时，第二模型全判阴排序相对 E 全判阴排序的漏诊变化为 −5、−8、+1 张。因此，第二模型增量与选中权重有关，后续应独立检验选模规则。联合分类在三个选中种子上都减少了相对 E 不确定性的漏诊，误报分别减少 5 张、保持相同、减少 4 张。

\newpage

## 三、为什么阈值灰区与最优复核不是同一件事

令 $a$ 为原判，判阳为 1；$\eta(x)$ 为根据可用信息估计的转诊阳性概率。理想复核能纠正名单内全部错误时，单张照片的复核价值是

$$G(x)=C_{{FN}}\,\eta(x)\,\mathbf{{1}}[a=0]+C_{{FP}}\,(1-\eta(x))\,\mathbf{{1}}[a=1].$$

$C_{{FN}}$ 与 $C_{{FP}}$ 分别表示漏诊和误报的代价。在固定复核名额下，按 $G$ 从高到低选择即使预期剩余代价最小：总预期代价等于原代价减去所有选中照片的价值之和。这是可加损失下的直接推导，前提是概率校准与代价设置适合目标场景。

95% 验证特异度阈值是根据验证阴性设置的工作点，网络原分数也不是自然筛查人群的校准概率。因此，围绕该阈值做对称灰区，不能直接代表最可能漏诊的病例。判阴照片中仍有分数较高的转诊病例；当主要任务是减少漏诊时，将部分判阳复核名额转给这些照片，可以先产生收益。本轮名额分配对照检验了这一步。

如果阅片者的灵敏度为 $s_e$、特异度为 $s_p$，并接替名单内原判，复核价值应扣除阅片者可能引入的错误：

$$G_{{human}}(x)=G(x)-C_{{FN}}\eta(x)(1-s_e)-C_{{FP}}(1-\eta(x))(1-s_p).$$

对原判阳、实际阳性的病例，直接替换原判可能新产生漏诊；对原判阴的阳性，阅片才有纠正漏诊的机会。灵敏度及特异度应最终按所选病例的难度估计。只有常数阅片性能时，上式可用于敏感性演练。

质量模型学的是全图清晰度等属性，疾病模型需要的是视盘与视杯等信息。两者可以相关，但全图质量分不等于疾病错误概率，也不等于复核价值。现有灰区 $s=-|\operatorname{{logit}}p-\operatorname{{logit}}t|+1-q$ 的质量项最多增加一个对数几率单位；当疾病分数远离阈值时，即使 $q=0$ 也可能无法进入灰区。11 月 18 日合并开发集的 124 个原始漏诊中有 46 个具有这一几何限制。

该推导与[选择性分类](https://arxiv.org/abs/1705.08500)的风险—覆盖率问题相接；[学习何时交给专家](https://arxiv.org/abs/2006.01862)进一步把专家的实际判断纳入损失。本轮尚无本地专家逐例判断，因此实现的是透明的预期收益计算及敏感性分析。

\newpage

## 四、把结果放回自然筛查比例

AIROGS 开发集约一半照片为转诊阳性。下表只调整类别权重，模拟 AIROGS 公开训练集 **3.2% 转诊阳性**、每千张复核 100 张；保留各类别的照片和分数分布。表中均为三个固定种子的平均值，每千张照片为分母。阅片演练沿用先前 86% 灵敏度、96.4% 特异度假设，接替名单内全部原判。

{table(r,'zh',weighted=True)}

![两轴越小表示该假设下的最终结果越好。优化总错误、优先减少漏诊及平衡代价得到不同工作点。](human-tradeoff.zh.png){{width=96%}}

只复核判阴可保留更多转诊阳性，却放弃了通过复核减少原判误报的机会。反过来，仅优化总错误可能将许多原判阳、实际阳性的图交给阅片者，从而在减少误报的同时新引入漏诊。“预期收益，漏诊代价 10”展示如何把两类代价和阅片性能写进同一个排序；**10 是敏感性分析参数，尚未由临床资源或结局数据确定**。

保持原名额的双模型方案在这一情景中，相对质量灰区的名单外漏诊差为 **{hybrid} / 千张**，并保持原有判阳复核名单。它提供了一个能够较清楚隔离第二模型作用的候选。类别重加权只能解释工作量与患病比例的关系；这些数值仍是开发照片上的模拟，不是目标站点的临床效果。

{tradeoff}

\newpage

## 五、从架构层面处理共同漏诊

![拟议流程。疾病复核分支已有开发实验；视盘可判读性、重拍及临床处置需要补充标注和患者随访。](proposed-workflow.zh.png){{width=98%}}

两个疾病模型使用同一批图像、相同 320 × 320 输入以及全图二分类目标。它们存在部分互补，也共享原始图像信息缺失和标签定义的限制。图像先补边为正方形再缩小；若视盘直径占补边后图宽的 $d$，320 像素输入只保留约 $320d$ 像素直径。这个量应从定位标注测出，才能判断高分辨率或局部视盘分支是否有合理依据。

下一步先做病因检查：在全图质量相近时，共同漏诊是否更常出现视盘取景不全、视杯难判读或局部细节不足？本轮已抽取 **{roles.get('shared_miss',0)} 张共同漏诊、{roles.get('quality_matched_positive',0)} 张质量匹配的正确阳性对照、{roles.get('negative_control',0)} 张阴性对照**。共同漏诊定义为使用验证选中权重时，至少两个种子中两架构均判阴。原图与盲法表存于本地研究运行目录，参照标签和模型结果置于独立对照文件。尚未取得阅片者判断，病例抽取也不能估计人群发生率。

若局部信息问题得到支持，采用全图与视盘区域对照：全图 320、全图更高分辨率、定位后的视盘裁剪 320、尺寸匹配的中心或随机裁剪控制；最后才评价全图与视盘的联合分支。保持训练病例、有效批量及更新数一致，并分别报告算力和时间。定位模型只能用训练病例或通过关联审计的公开标注训练，定位失败也必须计入流程结果。

全图质量 $q$ 可以作为曝光、取景或重拍提示的输入。视盘区域的“可判读性”应由阅片者单独标注后建模；目标是诊断信息是否可用，而不是视觉上是否漂亮。对不可判读照片，重拍的价值来自是否获得新的诊断信息。只有同眼首拍、重拍和独立参考检查，才能验证这条路径。本轮不将图像恢复或合成退化的分数改善替代该验证。

这也解释了退化实验的边界。若退化图只由原图及独立噪声生成，疾病—原图—退化图构成条件独立链，数据处理不等式说明退化不能增加原有疾病信息。增强能帮助模型忽略无关成像变化，却无法保证找回已丢失的结构。现有强模拟失焦使 348/380 张阳性分数下降；Real Fundus 真实较差照片则有 45/120 对下降、75/120 对上升，且缺少青光眼参考标签。模拟表现与实拍分数变化应分别检验。

\newpage

## 六、后续实验顺序与明确的成功标准

**第一步：锁定筛查问题与工作量口径。** 主要终点设为每千名患者最终漏诊转诊病例数，同时报告最终误报、直接转诊、人工复核、重拍及无法判读的人数。判阳直接转诊所需资源与人工复核名额分开记录。当前图片结果支持方法选择；双眼和重拍应在正式临床评价中以患者为单位归并。

**第二步：先检验名额分配，再决定是否增加第二模型。** 在独立评价中预先指定三个方案：单模型不确定性、同模型判阴优先、第二模型保持相同原判名额。双模型全判阴与 20% 候选池作为补充。对照使用相同主模型、疾病阈值和复核量，分别报告漏诊及误报。第二模型的价值需超过更强单模型或同名额调整，并有可接受的计算与转诊成本。

**第三步：完成盲法阅片与视盘定位小样本验证。** 两名阅片者分别评定视盘是否完整、视杯和神经视网膜缘是否可判读、视盘区域失焦等级，分歧单独讨论。分析质量匹配病例中的可判读性差异，以及共同漏诊中的可定位比例。如果视盘问题未见差异，降低局部分支优先级，转向参考标签核查、疾病特征及阈值校准。

**第四步：使训练目标匹配筛查目标。** 当前五来源 AUROC 均值选模会同时奖励标签定义和成像范围不同的来源。下一轮将 AIROGS 验证工作点下的灵敏度作为主要选模依据，使用分组交叉验证设置 95% 特异度阈值，并保留五来源均值作辅助；两种选模规则独立列为对照，不根据开发结果逐次挑选权重。单一训练来源外的 ACRIMA、HYGD 仍用于后续外部评价。

**第五步：有参考诊断的同眼采集实验。** 在目标场景连续纳入首拍病例，记录质量、取景、诊断信息可见性、原判、复核及重拍后的转诊。低质量阴性是当前明确缺口：训练人工低质图为 72 阳性、3 阴性，开发图为 12 阳性、0 阴性。补样需在同一采集条件下分别覆盖阳性和陰性，并避免把质量与来源、疾病标签再次绑定。

成功应以临床可用的收益及其区间定义，例如在相同资源下减少最终漏诊，且误报或转诊数不超过预设可接受上限。上限和两类错误代价需由目标站点资源确定。若在不增加转诊负担的比较中第二模型增量不稳定，则采用简单单模型流程。若重拍未改善可判读性及最终转诊，应停止扩大该退化或采集改进方案。

样本规划也应按终点进行。理想的零错误条件下，59 个独立阳性及另 59 个独立阴性可使各自单侧 95% 错误率上界低于 5%；这不等于能检出两规则的小差异。在 3.2% 比例下，每千人只有约 32 个转诊阳性，要有 300 个阳性需约 9,300 人。配对方案比较所需样本量应进一步按两方案结果不一致的频率设计。

\newpage

## 七、可以讲出的研究故事与交付材料

项目已从“增加数据和质量分能否改善模型”走到一个更明确的问题：**有限资源应该交给哪些病例，原判和复核如何共同决定最终转诊？** 扩展数据让模型覆盖更多成像来源；退化对照解释了某些图像变化如何影响分数；完整复核对照显示，原判方向与名额分配必须进入设计。第二模型的互补作用和质量的采集用途因此可以分开检验。

这个故事的实际意义在于，基层筛查需要降低漏诊，同时承受真实的阅片和转诊成本。把全图质量改成诊断区域可判读性，把“送人工”改成“预期能够纠正什么”，能够产生明确终点和可失败的假设。当前支持的是开发集上的方法与机制证据；下一阶段用冻结规则、独立病例和实际阅片来验证其可迁移性。

已有结果也限定了故事的范围：扩展数据使选中权重的 LAG AUROC 从 0.9498 到 0.9916、KEH 从 0.6249 到 0.9363，支持的是已覆盖来源的提升。恢复原来源采样比例改善 AIROGS，但牺牲了一部分 LAG 表现。KEH 本身是视盘裁剪域，不能将其全图质量与完整眼底视野混为同一尺度。这些事实支持按目标人群和成像条件设计模型，而不是把合并 AUROC 当作通用临床收益。

主表固定第 2,400 次更新，验证选中权重作为敏感性分析。各种子选中步数为 **{seed_updates}**。选中规则沿用五来源验证 AUROC 均值，不以开发结果选择。完整选中结果如下。

{table(r,'zh',stage='validation_selected')}

本轮代码提供配对训练、限定数据用途的推理、分类概率拟合、原判条件下的预期复核收益及盲法材料生成。九项针对性测试验证了预期代价排序、阅片可能新引入漏诊、先验校正、复核容量和关联组处理。

首个补训种子因验证数据加载的内存压力从已保存检查点恢复；训练数据加载方式保持原协议，验证改用顺序加载。32 张真实验证图的两种加载方式产生完全相同的输入张量、标签及顺序；恢复后重算的 99 次更新与中断前的损失、梯度及退化记录逐项一致。执行设置和校验哈希已记录在结果中。

[完整结果及输入哈希](research-results.json) · [盲法病例清单](disc-review-inventory.json) · [后续实验协议](experiment-protocol.json) · [训练脚本](../../../tools/run_research_followup_20261121.py) · [分析脚本](../../../tools/analyze_research_followup_20261121.py) · [复核收益实现](../../../training/review_policy.py) · [盲法材料生成](../../../tools/prepare_disc_review_20261121.py)

本报告与所有图表均提供中英文版本，PDF 所用 LaTeX 原稿同目录保留。历史结果未修改。数据与训练管线的路径保持原有版本。
'''
    en=rf'''# Eye Sentinel: deriving useful screening improvements from the experiments

November 21, 2026 · [中文](research-synthesis.zh.md) · [English PDF](research-synthesis.en.pdf)

## Main finding and current progress

**The strongest next question is how to use limited review capacity to correct missed referrals, while routing missing diagnostic information to retakes or clinical examination.** Disease classification, human review, and acquisition quality address different problems. Connecting them through measurable decisions has stronger support than simply widening the whole-image quality gray zone.

We completed the two missing ResNet-50 seeds, each with 2,400 optimizer updates. Together with the archived third seed and three EfficientNet-B0 controls, they support a matched comparison. On the same 773 AIROGS development photos, with 78 reviews, the main model leaves **{efn:.1f} misses on average** when review prioritizes uncertainty. Assigning all reviews to its highest-scoring negative calls leaves **{enfn:.1f}**, and using both models to rank negative calls leaves **{erfn:.1f}**. These are errors outside review; false positives and final outcomes after reader decisions must also be counted.

| Completed work | Evidence and purpose |
|---|---|
| Disease and quality training | Historical disease and quality models are complete; the six-condition, three-seed November 15 study completed all 18 runs. |
| Degradation mechanisms | Matched blur exposure and calibration from same-eye photographs each have three seeds. Calibrated mild blur improved the AUROC change by +0.0151; referral benefit from real retakes has not been measured. |
| Matched architecture replication | Both architectures now have three matched seeds at 2,400 updates, with identical image draws and degradation exposure. |
| New review experiments | Switching classifiers, stacked classification, negative-call review, unchanged call quotas, quality increments, a 20% shortlist, and expected reader benefit. |
| Diagnostic-information assessment | A blinded review packet contains {inventory['images']} development photographs; reader annotations are pending. |

The data release is **expanded_20261113**: 15,480 training, 2,046 model-validation, and 2,053 rule-development photographs. The main screening analysis uses 767 AIROGS validation photos and **773 development photos: 380 referable, 393 nonreferable, and 772 linked groups**. A positive AIROGS label means meeting the glaucoma referral standard. Other sources retain their diagnostic definitions and support secondary source and robustness analyses. Reserved test images have not been scored.

\newpage

## 1. Which part of the intervention helps?

This table uses update-2,400 weights and 78 reviews for every policy. E denotes EfficientNet-B0 and R denotes ResNet-50. Each classifier uses the 95th percentile of AIROGS validation-negative scores as its referral threshold; a score above it is positive. Uncertainty review ranks log-odds distance from that threshold. Seeds appear in the order 20261115, 20261116, and 20261117. Misses are out of 380 reference positives and false positives out of 393 reference negatives.

{table(r,'en')}

“E: negative calls only” takes the 78 highest E scores among all E-negative photos. The two-model policies fit logistic regression to the two log-odds scores on model validation, then rank development photos. Quality adds one whole-image quality score; fitting never uses development labels. The 20% shortlist first takes 156 E-negative photos using E, then lets the two-model score choose 78. The unchanged-quota policy preserves the quality policy's positive-call review list and negative-call capacity, changing only the negative-call order.

Shortlisting uses already computed R scores to simulate selection and assess the cost of fewer second-model calls. A deployed cascade would score only candidates; end-to-end speed still needs measurement.

![Each point is a trained seed. The left panel fixes update count; the right uses each classifier's weights selected by the established validation criterion.](routing-seeds.en.png){{width=98%}}

\newpage

## 2. Separate capacity allocation, model complementarity, and quality

![Filled points show three-seed means, hollow points show individual seeds, and lines show paired 95% linked-group bootstrap intervals. Negative differences mean fewer remaining misses.](routing-effects.en.png){{width=96%}}

With 78 reviews, the **call-allocation effect is {allocation} misses**. Holding all reviews within negative calls, the second model adds **{incremental} misses**, and whole-image quality then adds **{quality} misses**. Restricting the second model to a 156-photo shortlist changes misses by **{shortlist}** relative to scoring all negative calls. Intervals use 2,000 paired resamples of linked groups and match capacity within each resample. The three trained seeds and fitted policies remain fixed; the intervals do not include all retraining or refitting variation.

These controls separate three explanations. If changing allocation helps, begin with a policy that does not require another model. A second model must add value beyond main-model ranking at the same call allocation and capacity. Quality must add information after disease scores have entered the ranking. Comparing a new disease model plus quality against an older disease model cannot identify that last effect.

![Among E misses, counts flagged by R and missed by both. A positive R call provides another judgment under its threshold; it does not establish that a reader will correct the case.](complementarity.en.png){{width=98%}}

Mean AIROGS development AUROC is **E / R / stacked classifier = {auc}**. AUROC measures overall positive-negative ordering; remaining misses measure the workflow at a specified threshold and capacity. Architecture and ImageNet initialization both change here, so their combined effect is estimated.

**Stacking the two disease scores, followed by uncertainty review, is the priority candidate for independent evaluation.** At 78 reviews it changes misses by **{stack_miss}** and false positives by **{stack_fp}** relative to E uncertainty; both decrease in all three fixed-budget seeds. It changes classification scores and review ordering together, so evaluate it as a complete workflow. Matched-classifier and unchanged-call-quota controls still identify where gains arise.

Selected weights qualify the result. Under the established five-source AUROC selection rule, second-model all-negative ranking changes misses by −5, −8, and +1 versus main-model all-negative ranking. Its incremental gain therefore depends on selected weights, supporting an independent comparison of selection criteria. Stacked classification reduces misses versus E uncertainty in all three selected seeds, with no increase in false positives.

\newpage

## 3. Why a threshold gray zone is not optimal review

Let $a$ be the automatic call, with 1 positive, and $\eta(x)$ the estimated probability of a referable case given available information. If ideal review corrects every selected error, its value for one photo is

$$G(x)=C_{{FN}}\,\eta(x)\,\mathbf{{1}}[a=0]+C_{{FP}}\,(1-\eta(x))\,\mathbf{{1}}[a=1].$$

$C_{{FN}}$ and $C_{{FP}}$ represent the costs of a miss and a false positive. With fixed review capacity, selecting the largest $G$ minimizes expected remaining cost: total expected cost is the original cost minus the sum of selected gains. This follows directly for additive losses, assuming suitable probability calibration and costs.

A threshold chosen for 95% validation specificity is an operating point from reference-negative validation photos. Network scores also need not be calibrated probabilities in the screening population. A symmetric gray zone around that threshold therefore does not directly identify the cases most likely to be missed. High-scoring negative calls still contain referable cases. When reducing misses is the priority, moving some capacity from positive calls to those negatives can help before any additional model is introduced.

If a reader with sensitivity $s_e$ and specificity $s_p$ replaces every reviewed call, review value must subtract possible new reader errors:

$$G_{{human}}(x)=G(x)-C_{{FN}}\eta(x)(1-s_e)-C_{{FP}}(1-\eta(x))(1-s_p).$$

Replacing a correct positive call may introduce a miss; reviewing a missed positive can correct one. Reader performance should eventually be measured within selected case strata. Constant sensitivity and specificity support transparent sensitivity experiments until such observations exist.

The quality model estimates whole-image properties; disease classification needs information about the disc and cup. Quality can correlate with error, but it is neither disease-error probability nor review value. In the current score $s=-|\operatorname{{logit}}p-\operatorname{{logit}}t|+1-q$, quality can add at most one log-odds unit. Scores far from the referral threshold may remain outside review even at $q=0$. The November 18 pooled analysis found this geometric limitation for 46 of 124 original misses.

This reasoning connects to risk and coverage in [selective classification](https://arxiv.org/abs/1705.08500). [Learning to defer to an expert](https://arxiv.org/abs/2006.01862) also includes the expert's decisions in the loss. Without local reader decisions, this study implements expected gains and sensitivity analyses rather than fitting expert performance.

\newpage

## 4. Return to a screening-like prevalence

About half of AIROGS development photos are referable. The table changes class weights only, retaining within-class photos and score distributions, to represent the public AIROGS training prevalence of **3.2%**, with 100 reviews per 1,000. Values are means across three fixed seeds, per 1,000 photographs. The reader scenario retains the earlier assumptions of 86% sensitivity and 96.4% specificity, replacing every reviewed automatic call.

{table(r,'en',weighted=True)}

![Lower values on both axes are better under the stated assumptions. Total-error priority, miss priority, and explicit error costs yield different operating points.](human-tradeoff.en.png){{width=96%}}

Reviewing only negative calls can preserve more referable cases while giving up review-based correction of automatic false positives. Total-error priority can instead send many correctly classified positives to a reader, reducing false positives while introducing new misses. The expected-gain policy with miss cost 10 incorporates both error costs and reader performance. **Ten is a sensitivity-analysis parameter, not a cost derived from clinical resources or outcomes.**

The unchanged-quota two-model policy changes remaining misses by **{hybrid} per 1,000** relative to quality review while retaining its positive-call review list. It is a candidate that isolates the additional model's effect more clearly. Class reweighting illustrates workload and prevalence; these are simulations on development photos, not measured clinical effects at a target site.

{tradeoff_en}

\newpage

## 5. Address shared misses through diagnostic information

![Proposed workflow. The disease-review branch has development evidence; disc assessability, retakes, and clinical disposition require annotations and patient outcomes.](proposed-workflow.en.png){{width=98%}}

Both models use the same photos, 320 × 320 inputs, and whole-image binary labels. They have some complementary predictions but share limitations of missing image information and reference definitions. Images are padded to a square before resizing. If disc diameter is a fraction $d$ of that square's width, resizing to 320 leaves approximately $320d$ pixels across the disc. Localization annotations should measure this quantity before selecting a higher-resolution or local-disc architecture.

First test the mechanism: among photos with similar whole-image quality, do shared misses more often have an incomplete disc field, an unassessable cup, or insufficient local detail? The prepared packet contains **{roles.get('shared_miss',0)} shared misses, {roles.get('quality_matched_positive',0)} quality-matched correctly classified positive controls, and {roles.get('negative_control',0)} negative controls**. A shared miss is negative under both architectures in at least two seeds using validation-selected weights. Original photos and the blinded worksheet are in the local run directory, with reference labels and model outcomes in a separate key. Reader judgments are pending, and this sampling design cannot estimate population prevalence.

If local-information deficits are supported, compare whole-image 320, higher-resolution whole images, localized disc crops at 320, and size-matched center or random-crop controls. Then test a combined whole-image and disc branch. Match training cases, effective batch size, and update count, while reporting compute and time separately. Train localization only on training cases or audited public annotations, and include localization failures in workflow evaluation.

Whole-image quality can inform exposure, framing, or retake prompts. Disc assessability needs separate reader annotations: the target is usable diagnostic information. Retakes have value when they add that information. Only same-eye first photos, retakes, and an independent clinical reference can verify this branch; image restoration or synthetic-degradation score improvements do not supply that evidence.

This also explains the boundary of degradation experiments. If a degraded photo is generated only from the original and independent noise, disease, original image, and degraded image form a Markov chain; the data-processing inequality says degradation cannot add disease information. Augmentation can help a model ignore nuisance changes, without guaranteeing recovery of lost structure. Strong simulated blur lowered scores in 348/380 positives. Real Fundus poorer photos lowered scores in 45/120 pairs and raised them in 75/120, without glaucoma references. Simulated performance and real-photo score changes need separate evaluation.

\newpage

## 6. Experiment order and success criteria

**First, fix the screening question and workload definitions.** Make final missed referrals per 1,000 patients the primary endpoint; also report final false positives, direct referrals, reviews, retakes, and unassessable patients. Record referral resources separately from review capacity. Current photo-based results inform method choice; formal clinical evaluation should combine paired eyes and retakes by patient.

**Second, test allocation before adding another model.** Prespecify three independent-evaluation policies: single-model uncertainty, the same model prioritizing negative calls, and a second model with unchanged original call quotas. All-negative two-model review and a 20% shortlist are secondary. Keep the main classifier, disease threshold, and review volume matched. A second model must add beyond a stronger single classifier or capacity allocation, with acceptable compute and referral costs.

**Third, complete blinded assessment and a localization pilot.** Two readers independently assess full disc visibility, cup and neuroretinal-rim assessability, and disc-region focus, with separate adjudication. Compare assessability in quality-matched cases and localization feasibility among shared misses. If local deficits do not differ, lower the priority of a disc branch and investigate reference labels, disease features, and threshold calibration.

**Fourth, align model selection with screening.** The current five-source AUROC mean rewards sources with different labels and image fields. Compare it against AIROGS sensitivity at a 95%-specificity validation operating point, using group cross-validation to set thresholds. Prespecify the two selection rules as separate controls and keep the five-source mean secondary. Avoid selecting successive weights from development outcomes. ACRIMA and HYGD remain for later external evaluation.

**Fifth, collect same-eye acquisition data with clinical references.** Enroll consecutive first-photo cases at the intended site and record framing, quality, diagnostic visibility, original calls, review, retakes, and final referrals. Real poor-quality negatives remain a specific gap: training has 72 poor-quality positives and three negatives; rule development has 12 positives and no negatives. Acquire both classes under the same conditions without binding quality to source or disease label again.

Define success as a clinically useful effect with its interval, such as fewer final misses under matched resources without exceeding a prespecified false-positive or referral limit. The site must determine that limit and error costs. If another model adds unstable benefit at comparable referral burden, use the simpler workflow. If retakes fail to improve assessability and referral outcomes, stop expanding that acquisition intervention.

Plan sample size for the endpoint. With zero errors, 59 independent positives and a separate 59 negatives place each one-sided 95% error-rate bound below 5%; this does not establish power for small policy differences. At 3.2% prevalence, 300 referable patients require roughly 9,300 participants. Power for paired policy comparisons also depends on the frequency of discordant outcomes.

\newpage

## 7. A defensible research story and deliverables

The project has moved toward a specific question: **which cases should receive scarce resources, and how do automatic and review decisions jointly determine referral?** Data expansion improves source coverage. Degradation controls explain particular score changes. Matched review controls show why call direction and capacity allocation belong in the decision. Complementary disease predictions and acquisition-quality information can then be tested separately.

The practical issue is reducing missed referrals while accounting for reader and referral costs. Replacing whole-image quality with diagnostic-region assessability as the acquisition target, and measuring what review is expected to correct, produces clear endpoints and hypotheses that can fail. Current evidence supports development methods and mechanisms; frozen policies, independent cases, and actual reader decisions must establish transferability.

Earlier results bound this story. Data expansion improved selected-weight LAG AUROC from 0.9498 to 0.9916 and KEH from 0.6249 to 0.9363, supporting improvement in covered sources. Restoring original-source sampling helped AIROGS while reducing some LAG performance. KEH consists of disc crops, whose whole-image quality is not directly comparable to full fundus fields. These findings support matching models to population and imaging conditions rather than interpreting pooled AUROC as a general clinical benefit.

Main tables fix update 2,400. Validation-selected weights provide sensitivity analysis, with selected updates **{seed_updates}**. Selection retains the five-source validation AUROC mean and never uses development outcomes. Complete selected-weight review counts follow.

{table(r,'en',stage='validation_selected')}

Code provides supervised matched training, validation/development-only inference, posterior fitting, call-conditional expected review gain, and blinded packet generation. Nine targeted tests verify expected-cost ranking, new reader misses, prior correction, review capacity, and linked-group handling.

The first new seed resumed from a saved checkpoint after validation-loader memory pressure. Training loading retained the original protocol; validation now loads serially. Both loading modes produced identical tensors, labels, and ordering for 32 real validation photos. The 99 replayed updates exactly reproduce the original losses, gradients, and degradation records. Execution settings and verification hashes are retained in the results.

[Results and input hashes](research-results.json) · [Blinded packet inventory](disc-review-inventory.json) · [Next experiment protocol](experiment-protocol.json) · [Training](../../../tools/run_research_followup_20261121.py) · [Analysis](../../../tools/analyze_research_followup_20261121.py) · [Review gain](../../../training/review_policy.py) · [Packet preparation](../../../tools/prepare_disc_review_20261121.py)

Both report languages and all figures have Markdown and PDF versions, with the PDF's LaTeX source retained alongside them. Historical results and data-pipeline paths are preserved.
'''
    for lang,text in [('zh',zh),('en',en)]:
        if lang=='zh':
            text=text.replace('“E 仅复核判阴”在全部判阴照片中',
                '全图质量分来自 EyeQ 与 FTHNet 联合训练模型，截断到 0–1，越高表示估计质量越好。\n\n“E 仅复核判阴”在全部判阴照片中',1)
            text=text.replace('现有强模拟失焦使 348/380 张阳性分数下降；Real Fundus 真实较差照片则有 45/120 对下降、75/120 对上升，且缺少青光眼参考标签。',
                '11 月 18 日用种子 20261117、第 2,400 次更新的 E 模型分析时，AIROGS 强模拟失焦使 348/380 张阳性分数下降；同一模型在 Real Fundus 真实较差照片上有 45/120 对下降、75/120 对上升，后者缺少青光眼参考标签。')
        else:
            text=text.replace('“E: negative calls only” takes',
                'Whole-image quality comes from the joint EyeQ/FTHNet model, clipped to 0–1 with larger scores indicating better estimated quality.\n\n“E: negative calls only” takes',1)
            text=text.replace('Strong simulated blur lowered scores in 348/380 positives. Real Fundus poorer photos lowered scores in 45/120 pairs and raised them in 75/120, without glaucoma references.',
                'The November 18 analysis used E seed 20261117 at update 2,400: strong simulated blur lowered scores in 348/380 AIROGS positives. The same model lowered scores in 45/120 Real Fundus pairs and raised them in 75/120; these pairs lack glaucoma references.')
        text=text.replace('[后续实验协议](experiment-protocol.json)',
                          '[后续实验协议](experiment-protocol.json) · [固定候选规则](frozen-development-candidates.json)')
        text=text.replace('[Next experiment protocol](experiment-protocol.json)',
                          '[Next experiment protocol](experiment-protocol.json) · [Fixed candidate rules](frozen-development-candidates.json)')
        paragraphs=text.split('\n\n')
        candidate_start='**联合两个模型的分数进行分类' if lang=='zh' else '**Stacking the two disease scores'
        sensitivity_start='选中权重的结果也影响结论。' if lang=='zh' else 'Selected weights qualify the result.'
        candidate=next(p for p in paragraphs if p.startswith(candidate_start))
        sensitivity=next(p for p in paragraphs if p.startswith(sensitivity_start))
        text=text.replace(candidate+'\n\n','',1).replace(sensitivity+'\n\n','',1)
        intro='## 核心判断与目前进度\n\n' if lang=='zh' else '## Main finding and current progress\n\n'
        text=text.replace(intro,intro+candidate+'\n\n',1)
        anchor='主表固定第 2,400 次更新' if lang=='zh' else 'Main tables fix update 2,400'
        text=text.replace(anchor,sensitivity+'\n\n'+anchor,1)
        if lang=='zh':
            replacement='**第二步：独立验证联合分类，同时分解名额分配与模型增量。** 将联合分类加不确定性作为候选，与 E、R 各自按不确定性复核比较完整流程；用同模型判阴优先及第二模型保持原判名额作为机制对照。双模型全判阴与 20% 候选池列为补充。机制对照保持相同主模型、疾病阈值及复核量，分别报告漏诊与误报，并记录新增计算和转诊成本。'
            text='\n'.join(replacement if line.startswith('**第二步：') else line for line in text.split('\n'))
        else:
            replacement='**Second, validate stacked classification and separate allocation from model increments.** Compare the stacked classifier with E and R uncertainty as complete workflows. Use the same classifier prioritizing negative calls and unchanged call quotas with a second model as mechanism controls. All-negative two-model review and a 20% shortlist are secondary. Match the classifier, disease threshold, and review volume for mechanism comparisons; report both error types and additional compute and referral costs.'
            text='\n'.join(replacement if line.startswith('**Second, test allocation') else line for line in text.split('\n'))
        (OUT/f'research-synthesis.{lang}.md').write_text(text.replace('陰性','阴性'),encoding='utf-8')


def protocol(r):
    frozen={}
    for stage,seeds in r['by_stage'].items():
        frozen[stage]={}
        for seed,entry in seeds.items():
            models={}
            for name,update in entry['updates'].items():
                if name=='e':
                    path=ROOT/f'runs/followup_20261115/seed{seed}/quota65_mixed50/validation_checkpoints/update_{update:06d}.pt'
                else:
                    path=ROOT/r['provenance'][seed]['checkpoints'][str(update)]['checkpoint']
                models[name]=dict(path=path.relative_to(ROOT).as_posix(),sha256=digest(path),update=update)
            cohort=entry['airogs']
            frozen[stage][seed]=dict(models=models,posterior_fit=cohort['posterior_fits']['er'],
                                    classification_threshold=cohort['stack_threshold'],
                                    threshold_fit_population='767 AIROGS validation photos',
                                    review_score='negative absolute logit distance of stacked probability from threshold',
                                    review_budget='ceil(0.10 * cohort images)',
                                    tie_break='sample_id ascending',
                                    image_preprocessing='archived training ImageRows: square padding and 320-pixel normalization')
    (OUT/'frozen-development-candidates.json').write_text(json.dumps(dict(
        purpose='reproducible candidates for independent research evaluation',
        primary_stage='budget_end',sensitivity_stage='validation_selected',
        protected_test_inference=False,cohort='AIROGS referral-defined photographs',
        candidates=frozen,source_results_sha256=digest(OUT/'research-results.json')),indent=2),encoding='utf-8')
    record=dict(status='next_stage_protocol; clinical resource limits and reader annotations pending',
        primary_population='AIROGS referral-defined screening; patient-level outcomes for prospective work',
        protected_test_inference=False,
        primary_endpoint='final missed referable patients per 1000 screened after actual review decisions',
        secondary_endpoints=['final false positives','direct referrals','manual reviews','retakes','unassessable patients','compute'],
        development_capacity=.1, seeds=[int(x) for x in SEEDS],
        primary_candidate='stacked classification with uncertainty review',
        primary_controls=['E classifier uncertainty','R classifier uncertainty','same classifier negative-call priority','same quotas with second-model negative ranking'],
        secondary_controls=['negative-only second-model priority','20% shortlist'],
        test_policy_requirements=['weight hashes','disease thresholds','review cutoff or site capacity rule',
                                  'tie order','primary population','referral limit','human action definition'],
        next_experiments=[
            dict(name='blinded disc visibility',inputs='prepared development packet',
                 measurements=['disc fully visible','cup assessable','rim assessable','local focus','disc pixel size'],
                 design='two independent readers; quality-matched positive controls; adjudicate disagreements'),
            dict(name='information and resolution',arms=['global320','higher-resolution global','disc320','matched center/random crop','global+disc'],
                 controls=['same training cases','same effective batch','same optimizer updates','report compute separately'],
                 dependency='localization annotations and supported information-deficit mechanism'),
            dict(name='screening model selection',arms=['five-source AUROC selection','AIROGS sensitivity at 95% specificity'],
                 calibration='group cross-validation on model-validation photos only'),
            dict(name='real acquisition',design='consecutive patients; first and repeat photos; independent clinical reference',
                 dependency='target-site acquisition and clinical reference')],
        stopping_rules=['do not add a model without incremental benefit over matched single-model allocation',
                        'do not prioritize disc branch without assessability or resolution evidence',
                        'do not expand retakes without improved assessability and referral outcomes'],
        source_results_sha256=digest(OUT/'research-results.json'))
    (OUT/'experiment-protocol.json').write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding='utf-8')


def compile_render():
    BUILD.mkdir(parents=True,exist_ok=True)
    verification={}
    for lang in ('zh','en'):
        stem=f'research-synthesis.{lang}'
        tex=OUT/f'{stem}.tex'
        subprocess.run(['pandoc',str(OUT/f'{stem}.md'),'-s','-t','latex','-o',str(tex),
                        '-V','mainfont=Cambria','-V','CJKmainfont=Microsoft YaHei',
                        '-V','monofont=Consolas','-V','fontsize=10pt','-V','geometry:margin=0.70in',
                        '-V','colorlinks=true','-V','urlcolor=blue'],cwd=OUT,capture_output=True,check=True)
        text=tex.read_text(encoding='utf-8').replace('\\begin{figure}','\\begin{figure}[H]')
        prefix='\\usepackage{float}\n\\usepackage{needspace}\n\\setCJKmonofont{Microsoft YaHei}\n'+('\\renewcommand{\\figurename}{图}\n' if lang=='zh' else '')
        text=text.replace('\\begin{document}',prefix+'\\begin{document}')
        tex.write_text(text,encoding='utf-8')
        for iteration in range(2):
            p=subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error',f'-output-directory={BUILD}',str(tex)],
                             cwd=OUT,capture_output=True)
            (BUILD/f'{stem}-build{iteration}.log').write_bytes(p.stdout+p.stderr)
            p.check_returncode()
        shutil.copyfile(BUILD/f'{stem}.pdf',OUT/f'{stem}.pdf')
        doc=pymupdf.open(OUT/f'{stem}.pdf')
        pages=[]
        for i,page in enumerate(doc):
            path=BUILD/f'page-{lang}-{i+1:02d}.png'
            page.get_pixmap(matrix=pymupdf.Matrix(1.7,1.7)).save(path)
            pages.append(path)
        for start in range(0,len(pages),4):
            sheet=Image.new('RGB',(1800,2470),'#dedede')
            draw=ImageDraw.Draw(sheet)
            for offset,path in enumerate(pages[start:start+4]):
                with Image.open(path) as original:
                    thumbnail=ImageOps.contain(original.convert('RGB'),(880,1180))
                x=(offset%2)*900+(900-thumbnail.width)//2
                y=(offset//2)*1235+30
                sheet.paste(thumbnail,(x,y))
                draw.text((x,y-22),f'{lang.upper()} page {start+offset+1}',fill='black')
            sheet.save(BUILD/f'contact-{lang}-{start//4+1}.jpg',quality=96)
        log=(BUILD/f'{stem}-build1.log').read_text(errors='replace')
        verification[lang]=dict(pages=len(doc),pdf_sha256=digest(OUT/f'{stem}.pdf'),
                                md_sha256=digest(OUT/f'{stem}.md'),tex_sha256=digest(tex),
                                all_pages_rendered=True,
                                layout_warnings=[line for line in log.splitlines() if 'Overfull' in line or 'Missing character' in line])
    (OUT/'render-verification.json').write_text(json.dumps(verification,indent=2),encoding='utf-8')
    print(json.dumps(verification,indent=2))


def indexes(r, inventory):
    values=r['summary']['budget_end']['airogs']['scenarios']['observed']['policies']
    fn=[values[k]['remaining_fn_per1000']*773/1000 for k in ('e_uncertainty','e_negative_risk','er_negative_risk')]
    stack_fn=values['stack_uncertainty']['remaining_fn_per1000']*773/1000
    e_fp=values['e_uncertainty']['remaining_fp_per1000']*773/1000
    stack_fp=values['stack_uncertainty']['remaining_fp_per1000']*773/1000
    for lang in ('zh','en'):
        suffix='' if lang=='zh' else '.en'
        index=ROOT/f'docs/progress/README{suffix}.md'
        text=index.read_text(encoding='utf-8')
        row=(f'| 2026-11-21 | [实验进度与研究推导](2026-11-21/research-synthesis.zh.md) · [PDF](2026-11-21/research-synthesis.zh.pdf)。补齐两架构三种子，拆分复核名额、模型互补、质量信息及实际阅片；包含下一轮协议和盲法视盘检查材料。 |\n' if lang=='zh' else
             '| 2026-11-21 | [Research synthesis and follow-up](2026-11-21/research-synthesis.en.md) · [PDF](2026-11-21/research-synthesis.en.pdf). Three matched seeds per architecture; review allocation, complementarity, quality, reader outcomes, next protocol, and blinded disc assessment. |\n')
        if '| 2026-11-21 |' not in text:
            marker='|---|---|\n'
            text=text.replace(marker,marker+row,1)
        index.write_text(text,encoding='utf-8')
        root=ROOT/f'README{suffix}.md'
        text=root.read_text(encoding='utf-8')
        heading='## 当前进度 · 2026 年 11 月 21 日' if lang=='zh' else '## Current progress · November 21, 2026'
        paragraph=(f'''{heading}

已补齐两个 ResNet-50 种子，两架构各完成三个同协议种子。在 773 张 AIROGS 开发图、每组 78 张复核下，E 不确定性、E 判阴优先、双模型判阴优先的平均剩余漏诊为 {fn[0]:.1f}、{fn[1]:.1f}、{fn[2]:.1f} 张。报告区分名额分配与第二模型增量，并呈现误报和阅片替换后的结果。[研究分析](docs/progress/2026-11-21/research-synthesis.zh.md) · [中文 PDF](docs/progress/2026-11-21/research-synthesis.zh.pdf) · [English PDF](docs/progress/2026-11-21/research-synthesis.en.pdf)。已准备 {inventory['images']} 张盲法视盘检查图；预留测试尚未推理。

联合分类加不确定性使平均漏诊从 {fn[0]:.1f} 降至 {stack_fn:.1f}，误报从 {e_fp:.1f} 降至 {stack_fp:.1f}，为下一轮独立评价的优先候选。

''' if lang=='zh' else f'''{heading}

The two missing ResNet-50 seeds are complete, giving three matched seeds per architecture. With 78 reviews on 773 AIROGS development photos, mean remaining misses are {fn[0]:.1f} for E uncertainty, {fn[1]:.1f} for E negative-call priority, and {fn[2]:.1f} for two-model negative-call priority. The report separates allocation from model increments and includes false positives and reader replacement. [Research synthesis](docs/progress/2026-11-21/research-synthesis.en.md) · [English PDF](docs/progress/2026-11-21/research-synthesis.en.pdf) · [中文 PDF](docs/progress/2026-11-21/research-synthesis.zh.pdf). A blinded disc packet contains {inventory['images']} development photos; reserved tests remain unscored.

Stacked classification plus uncertainty reduces mean misses from {fn[0]:.1f} to {stack_fn:.1f} and false positives from {e_fp:.1f} to {stack_fp:.1f}, making it the priority for independent evaluation.

''')
        previous='## 当前进度 · 2026 年 11 月 18 日' if lang=='zh' else '## Current progress · November 18, 2026'
        if heading not in text:
            text=text.replace(previous,paragraph+previous,1)
        else:
            start=text.index(heading)
            end=text.index(previous,start)
            text=text[:start]+paragraph+text[end:]
        root.write_text(text,encoding='utf-8')
        guide=ROOT/f'docs/README{suffix}.md'
        text=guide.read_text(encoding='utf-8')
        intro=('先阅读[11 月 21 日实验与研究分析](progress/2026-11-21/research-synthesis.zh.md)，了解复核名额分配、三种子架构对照、理论推导及下一轮实验。\n\n' if lang=='zh' else
               'Start with the [November 21 research synthesis](progress/2026-11-21/research-synthesis.en.md), covering review allocation, three-seed architecture controls, decision theory, and the next experiments.\n\n')
        if '2026-11-21/research-synthesis' not in text:
            marker='先阅读[三种子' if lang=='zh' else 'Start with the [completed'
            text=text.replace(marker,intro+marker,1)
        guide.write_text(text,encoding='utf-8')
    zh='''# 下一步实验与评价

2026 年 11 月 21 日更新 · [English](next-steps.en.md)

两套疾病架构各有三个相同种子、2,400 次更新的对照；本轮已完成复核名额分配、第二模型增量、全图质量增量、候选池限制和阅片收益演练。结果与理论见[研究分析](../progress/2026-11-21/research-synthesis.zh.md)，具体阶段见[实验协议](../progress/2026-11-21/experiment-protocol.json)。

优先独立验证联合分类加不确定性，它在三个固定预算种子上同时减少了相对 E 不确定性的漏诊和误报。E、R 各自的完整流程是主要对照，以下机制实验解释收益来源。

1. 确定目标场景的转诊资源和复核后处置，以最终漏诊、误报和各项工作量为评价终点。保持主模型、疾病阈值及复核量相同，独立比较不确定性、判阴优先和第二模型保持原名额。
2. 完成已准备的盲法视盘材料，两名阅片者独立评定视盘完整性、视杯及神经视网膜缘可判读性和局部失焦。材料位于 `runs/research_followup_20261121/disc_visibility_review/`；仅给阅片者 images 和 blinded-worksheet，另存的 analysis-key 应在盲法标注后用于分析。
3. 若局部诊断信息不足得到支持，依次比较分辨率、视盘裁剪与尺寸匹配裁剪对照，再评价联合分支。使用训练病例或通过关联审计的标注训练定位器，计入定位失败与计算成本。
4. 下一轮选模比较五来源验证 AUROC 均值与 AIROGS 在 95% 验证特异度下的灵敏度。先固定规则，在模型验证数据内设置阈值，避免按开发结果挑权重。
5. 采集连续患者的同眼首拍、重拍及独立参考检查，补充同条件真实低质量阳性和阴性。用实际阅片判断计算净纠错与最终转诊；当前常数阅片准确率只用于敏感性分析。
6. 在权重、阈值、复核规则、主队列、并列顺序及处置全部写定后，开展预留测试与外部评价。本轮预留测试没有推理。

原始数据、冻结清单及训练管线路径保持不变；历史实验参见[11 月 15 日完整分析](../progress/2026-11-15/completed-experiments/completed-results.zh.md)与[11 月 18 日同眼标定](../progress/2026-11-18/calibrated-defocus.zh.md)。
'''
    en='''# Next experiments and evaluation

Updated November 21, 2026 · [中文](next-steps.md)

Both disease architectures now have three matched seeds at 2,400 updates. Review allocation, second-model and quality increments, shortlisting, and reader-gain experiments are complete. See the [research synthesis](../progress/2026-11-21/research-synthesis.en.md) and [experiment protocol](../progress/2026-11-21/experiment-protocol.json).

Prioritize independent validation of stacked classification plus uncertainty, which reduces misses and false positives versus E uncertainty in all three fixed-budget seeds. E and R complete workflows are the primary controls; the mechanism experiments below explain the gains.

1. Define site referral resources and actions after review. Evaluate final misses, false positives, and each workload. Match the main model, disease threshold, and capacity when independently comparing uncertainty, negative-call priority, and second-model ranking with unchanged call quotas.
2. Complete the blinded disc packet with two independent readers, grading full disc visibility, cup and neuroretinal-rim assessability, and local focus. Materials are in `runs/research_followup_20261121/disc_visibility_review/`. Give readers only images and blinded-worksheet; keep analysis-key separate until annotation is complete.
3. If local diagnostic deficits are supported, compare resolution, disc crops, and size-matched crop controls before adding a combined branch. Train localization using training cases or audited annotations; include localization failures and compute costs.
4. Compare five-source validation AUROC selection against AIROGS sensitivity at 95% validation specificity. Prespecify selection and calibrate within model validation, without selecting weights from development outcomes.
5. Collect consecutive patients' same-eye first photos, retakes, and independent references, covering poor-quality positives and negatives under the same conditions. Use observed reader decisions for net corrections and referral outcomes; constant reader accuracy remains a sensitivity assumption.
6. Freeze weights, thresholds, review rules, cohort, tie order, and disposition before reserved and external evaluation. Reserved tests were not scored in this round.

Dataset payloads, frozen manifests, and training-pipeline paths remain unchanged. See the [November 15 analysis](../progress/2026-11-15/completed-experiments/completed-results.en.md) and [November 18 calibration study](../progress/2026-11-18/calibrated-defocus.en.md) for earlier evidence.
'''
    (ROOT/'docs/operations/next-steps.md').write_text(zh,encoding='utf-8')
    (ROOT/'docs/operations/next-steps.en.md').write_text(en,encoding='utf-8')


def main():
    r=read(OUT/'research-results.json')
    inventory=read(OUT/'disc-review-inventory.json')
    protocol(r)
    figures(r)
    reports(r,inventory)
    compile_render()
    indexes(r,inventory)


if __name__=='__main__':
    main()
