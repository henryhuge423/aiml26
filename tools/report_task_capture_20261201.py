"""Render the new task-directed acquisition report without altering older reports."""
import json
import re
from pathlib import Path
import shutil
import subprocess

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pymupdf
from PIL import Image, ImageOps, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/task_capture_20261201'
OUT=ROOT/'docs/progress/2026-12-01/task-directed-acquisition'
BUILD=ROOT/'.build/task_capture_20261201/report'


def row(summary,method,budget,sequential=False):
    return next(r for r in summary['records'] if r['method']==method and r['budget_per_image']==budget and r['sequential']==sequential)


def figures(summary):
    selected=summary['selected']
    for lang in ['zh','en']:
        plt.rcParams.update({'font.family':'Microsoft YaHei' if lang=='zh' else 'DejaVu Sans','font.size':9,'axes.unicode_minus':False})
        fig,axes=plt.subplots(1,2,figsize=(10,3.4),layout='constrained')
        methods=['defect_type','detail_value',selected]
        labels=['按缺陷类型','按细节收益','按筛查收益'] if lang=='zh' else ['Defect type','Detail value','Screening value']
        colors=['#b69567','#7c9c85','#176c5b']
        for method,label,color in zip(methods,labels,colors):
            records=[r for r in summary['records'] if r['method']==method and not r['sequential']]
            axes[0].plot([0]+[r['retakes'] for r in records],[summary['first_capture']['errors']]+[r['errors'] for r in records],marker='o',label=label,color=color,lw=2)
            records=[r for r in summary['records'] if r['method']==method and r['sequential']]
            axes[1].plot([0]+[r['retakes'] for r in records],[summary['first_capture']['errors']]+[r['errors'] for r in records],marker='o',label=label,color=color,lw=2)
        axes[0].set_title('每张图最多一次调整' if lang=='zh' else 'At most one adjustment per image')
        axes[1].set_title('每次调整后重新评估' if lang=='zh' else 'Reassess after every adjustment')
        for ax in axes:
            ax.axhline(summary['processed_reference']['errors'],color='#b8b8b8',ls='--',lw=1)
            ax.set_xlabel('追加拍摄次数 / 773 张图' if lang=='zh' else 'Additional captures / 773 images')
            ax.set_ylabel('分类总错误' if lang=='zh' else 'Classification errors')
            ax.legend(frameon=False,fontsize=8)
            ax.spines[['top','right']].set_visible(False)
            ax.grid(axis='y',alpha=.2)
        fig.savefig(OUT/f'acquisition-results.{lang}.png',dpi=220)
        plt.close(fig)
    test_path=ROOT/'runs/task_capture_test_20261201/evaluation-summary.json'
    if test_path.exists():
        test=json.loads(test_path.read_text())
        for lang in ['zh','en']:
            plt.rcParams.update({'font.family':'Microsoft YaHei' if lang=='zh' else 'DejaVu Sans','font.size':9})
            fig,axes=plt.subplots(1,2,figsize=(10,3.3),layout='constrained')
            for sequential,ax in zip([False,True],axes):
                for method,label,color in [('defect_type','缺陷类型' if lang=='zh' else 'Defect type','#b69567'),
                    ('detail_value','细节收益' if lang=='zh' else 'Detail value','#7c9c85'),
                    ('screening_value','筛查收益' if lang=='zh' else 'Screening value','#176c5b')]:
                    records=[r for r in test['records'] if r['method']==method and r['sequential']==sequential]
                    ax.plot([0]+[r['retakes'] for r in records],[test['first_capture']['errors']]+[r['errors'] for r in records],
                        marker='o',label=label,color=color,lw=2)
                ax.set_title(('连续调整' if sequential else '最多一次调整') if lang=='zh' else ('Sequential adjustments' if sequential else 'At most one adjustment'))
                ax.axhline(test['processed_reference']['errors'],color='#b8b8b8',ls='--',lw=1)
                ax.set_xlabel('追加拍摄次数 / 770 张留出测试图' if lang=='zh' else 'Additional captures / 770 reserved test images')
                ax.set_ylabel('分类总错误' if lang=='zh' else 'Classification errors')
                ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.2);ax.legend(frameon=False,fontsize=8)
            fig.savefig(OUT/f'reserved-test.{lang}.png',dpi=220);plt.close(fig)


def markdown(training,summary):
    selected=summary['selected']
    base=row(summary,'detail_value',.6)
    chosen=row(summary,selected,.6)
    seq=row(summary,selected,1.2,True)
    seqbase=row(summary,'detail_value',1.2,True)
    delta=base['errors']-chosen['errors']
    interval=summary['selected_minus_baselines']['detail_value']['paired_95pct']
    gain=summary['first_capture']['errors']-chosen['errors']
    nameszh={'quality_refocus':'质量低优先、统一对焦','defect_type':'按缺陷类型','uncertainty_defect':'不确定性结合缺陷类型','detail_value':'按局部细节收益',selected:'按筛查收益（内部选定）'}
    namesen={'quality_refocus':'Quality priority + refocus','defect_type':'Defect type','uncertainty_defect':'Uncertainty + defect type','detail_value':'Local detail value',selected:'Screening value'}
    def table(lang):
        names=nameszh if lang=='zh' else namesen
        header='| 策略 | 拍摄次数 | 漏判 | 误报 | 总错误 | Brier 分数 |\n|---|---:|---:|---:|---:|---:|' if lang=='zh' else '| Policy | Captures | Misses | False positives | Errors | Brier score |\n|---|---:|---:|---:|---:|---:|'
        initial=summary['first_capture']
        lines=[header,f'| {"退化首拍" if lang=="zh" else "Degraded first capture"} | 0 | {initial["fn"]} | {initial["fp"]} | {initial["errors"]} | {initial["brier"]:.4f} |']
        for key in names:
            r=row(summary,key,.6)
            lines.append(f'| {names[key]} | {r["retakes"]} | {r["fn"]} | {r["fp"]} | {r["errors"]} | {r["brier"]:.4f} |')
        return '\n'.join(lines)
    def seqtable(lang):
        lines=['| 追加预算 | 细节收益：错误 | 筛查收益：错误 | 筛查收益：漏判 / 误报 |\n|---:|---:|---:|---:|' if lang=='zh' else '| Extra captures | Detail-value errors | Screening-value errors | Screening misses / false positives |\n|---:|---:|---:|---:|']
        for b in [.6,.9,1.2,1.8]:
            a=row(summary,'detail_value',b,True);c=row(summary,selected,b,True)
            lines.append(f'| {c["retakes"]} | {a["errors"]} | {c["errors"]} | {c["fn"]} / {c["fp"]} |')
        return '\n'.join(lines)
    seeds=' / '.join(str(r['errors']) for r in summary['selected_seed_results'])
    internal_zh=['| 当前图像输入 | 收益目标 | 内部评价错误数 |\n|---|---|---:|']
    internal_en=['| Current-image inputs | Value target | Internal evaluation errors |\n|---|---|---:|']
    fzh={'local':'局部特征','local_score':'局部特征 + 疾病分数','local_embedding':'局部特征 + 分数 + 模型表征'}
    fen={'local':'Local features','local_score':'Local + disease score','local_embedding':'Local + score + embedding'}
    for r in training['internal_comparisons']:
        internal_zh.append(f'| {fzh[r["features"]]} | {"Brier 改善" if r["objective"]=="brier" else "分类错误减少"} | {r["errors"]} |')
        internal_en.append(f'| {fen[r["features"]]} | {"Brier improvement" if r["objective"]=="brier" else "Error reduction"} | {r["errors"]} |')
    claimzh=(f'在相同 464 次追加拍摄下，筛查收益策略比局部细节收益策略少 {delta} 个分类错误，首拍的 {summary["first_capture"]["errors"]} 个错误降至 {chosen["errors"]} 个。' if delta>0 else f'在相同 464 次追加拍摄下，筛查收益策略得到 {chosen["errors"]} 个分类错误，局部细节收益策略得到 {base["errors"]} 个；连续采集进一步呈现收益随预算的变化。')
    claimen=(f'At the same 464 additional captures, screening-value allocation made {delta} fewer errors than detail-value allocation, reducing the first capture\'s {summary["first_capture"]["errors"]} errors to {chosen["errors"]}.' if delta>0 else f'At the same 464 additional captures, screening-value allocation made {chosen["errors"]} errors and detail-value allocation made {base["errors"]}; sequential acquisition additionally maps benefit against capture budget.')
    formula=r'$$V_a(I)=E[L(y,p(I))-L(y,p(I_{next}))\mid I,a].$$'
    zh=f'''# 面向青光眼筛查的主动采集：学习下一次拍摄的任务价值

2026 年 12 月 1 日 · [English](task-acquisition.en.md) · [中文 PDF](task-acquisition.zh.pdf)

**我们让模型学习：当前这张眼底照片，下一步怎样调整，能最有效地改善筛查判断。** {claimzh}本轮完成六种输入与目标组合、三个随机种子的 {training['total_regression_heads']} 个动作回归头，并把一次调整扩展到连续拍摄与按成本停止。

## 主线：把有限拍摄资源用于能够改善判断的动作

社区筛查中的相机、操作者时间和受检者配合都是采集资源。系统定位视盘，观察上下盘缘邻域与中央细节，对重新对焦、调整曝光、调整睁眼与取景三种动作分别估计收益，再把拍摄机会分配给预计最有用的动作。收到新图后，系统重新评估剩余动作；预算决定能拍多少次，成本决定是否值得继续。

这条研究主线可以讲成一个完整故事：**从一张被动输入的照片，走向能主动争取诊断信息的筛查系统。** 前一轮模型已经能预测局部细节恢复；本轮把训练目标推进到疾病判断的改善，并评价相同资源下的实际分类变化。

{formula}

其中 $I$ 是当前图像，$a$ 是拍摄调整，$p$ 是疾病模型分数，$y$ 是训练时的转诊标签，$L$ 是分类损失。Brier 损失为 $(p-y)^2$，同时评价预测方向和置信程度；另一种目标直接学习判阳阈值下错误是否被纠正。执行时输入只有当前图像特征与分数。

贡献落在三个可测量的环节：任务相关区域提供动作依据；动作前后差异提供收益监督；连续重评估把收益转化为有限资源下的采集策略。已有定位、真实同眼选图与自动工作台可以承接这些模型。

\\newpage

## 训练：同一疾病模型上的动作价值学习

数据使用 AIROGS-light-v2。原疾病模型验证分区的 **767 张图**在本轮用于训练采集策略，每张构造失焦、曝光、遮挡和三项混合四种情景，共 **{training['policy_training_scenarios']:,} 个情景、{training['training_states']:,} 个累积动作状态**。一幅图最多依次执行三种不同调整，八个状态覆盖它们的全部组合。每种动作只移除对应的局部退化，其余成分保持；原图提供配对参考。

策略内部按已知图像关联组划分：{training['inner_training_images']} 张用于候选训练，{training['internal_validation_images']} 张用于选择输入与目标。内部评价每个情景最多一次调整，预算为情景数的 60%；按总错误、再按 Brier 分数选定 **{selected}**，随后在全部 767 张策略训练图上重拟合。开发集结果不参与这次选择。

{chr(10).join(internal_zh)}

局部输入为四个区域的 28 项亮度、锐度与像素分布特征。分数输入使用疾病概率的对数几率。模型表征是疾病网络当前图像的 1,280 维池化特征，仅在相应训练组内拟合主成分分析，压缩到 32 维。六种组合各训练三种动作、三个种子，每个回归头完成固定 **150 次梯度提升迭代**；每个种子抽取 85% 状态行拟合，最终平均三个种子。这里没有另选训练轮次。

疾病网络固定为 seed 20261115、第 **2,400 次更新**的 EfficientNet-B0；本轮训练采集策略，疾病网络提供固定表征与预测。转诊阈值沿用 0.599103，来自原验证阴性分数第 95 百分位。

\\newpage

## 相同拍摄次数下的筛查结果

评价使用 **773 张 AIROGS 开发图：380 张应转诊、393 张无需转诊，772 个已知关联组**。每张沿用前一轮固定退化情景和相同视盘位置；首拍与三种单动作分数重新计算并核对，因此前后实验可直接比较。这是已有开发队列上的受控采集回放。

{table('zh')}

本轮筛查收益策略相对局部细节策略的总错误差为 **{chosen['errors']-base['errors']:+d} 个**，按图像关联组配对重采样的 95% 区间为 **[{interval[0]:.1f}, {interval[1]:.1f}]**。三个单独拟合种子在 464 次拍摄下的错误数为 **{seeds}**；主表使用三个种子的平均收益预测。

![左：每张图最多一次调整时的拍摄预算与分类错误。右：每次调整后重新评估，允许同一张图执行多种动作。两图均使用同一 773 张 AIROGS 开发图；虚线为共同缩放处理的完整参考图错误数。](acquisition-results.zh.png){{width=98%}}

这些结果把局部信息与筛查任务连接起来：相同拍摄次数可以因选择对象、动作和执行顺序而产生不同结果。既有细节模型仍提供结构恢复依据，新模型增加对分类收益的预测。

\\newpage

## 连续采集、研究定位与下一轮训练

连续策略每次选择当前预计收益最高的图像和动作，执行后重算该图的剩余收益；同一种动作每张图最多执行一次。下表给出同一队列、完全相同追加次数的结果。

{seqtable('zh')}

在 {seq['retakes']} 次追加拍摄下，任务策略得到 {seq['errors']} 个错误，细节策略得到 {seqbase['errors']} 个。按成本停止的回放另记录成本 0、0.01、0.025、0.05、0.1 下的拍摄量与分类结果；这些成本单位是预计分类损失减少，不是质量准入阈值。完整数值见[评价汇总](../../../../runs/task_capture_20261201/evaluation-summary.json)。动作效果目前来自可控局部退化；真实同眼照片已支持选图，下一步把实际调整记录加入动作价值训练。

已有工作为本项目提供明确背景：Shen 等的可解释质量评价、Liu 等的多维质量与实时指导、Wang 等的婴儿眼底采集反馈，建立了图像质量诊断与现场反馈的方法。我们的研究贡献集中于 **学习动作对疾病判断的预计收益，并在相同采集资源和连续观察下评价策略**。汇报应围绕这个问题展开，展示动作、收益与筛查变化之间的证据。

下一轮优先做三项训练扩展：将局部区域表征、疾病分类与动作收益联合训练，让空间特征直接为动作提供依据；加入部分改善、曝光过调和新遮挡等实际拍摄变化，学习有不确定性的动作结果；把短期收益扩展到两步规划，寻找需要连续调整才能显现的诊断信息。真实拍摄试验记录动作、设备参数和前后图，直接补充动作监督。

**汇报用一句话：我们研究会主动获取信息的青光眼筛查，让模型预测下一次拍摄怎样改变判断，并把有限拍摄机会用在最有价值的调整上。**

相关工作：[Shen et al., 2020](https://doi.org/10.1016/j.media.2020.101654)；[Liu et al., 2023](https://doi.org/10.1016/j.xpro.2023.102565)；[Wang et al., 2025](https://doi.org/10.1038/s41598-025-10859-5)。[协议](../../../../configs/task_capture_20261201/protocol.json) · [运行说明](../../../operations/task-capture-runbook.md) · [前一轮主动采集](../active-capture.zh.md)。
'''
    en=f'''# Active acquisition for glaucoma screening: learning the task value of the next capture

December 1, 2026 · [中文](task-acquisition.zh.md) · [English PDF](task-acquisition.en.pdf)

**We train a model to predict which adjustment to the current fundus photograph will most effectively improve screening.** {claimen} This round completed {training['total_regression_heads']} action regression heads across six input/target combinations and three random seeds, then extended single adjustments to sequential acquisition and cost-based stopping.

## Put limited capture capacity into actions that improve decisions

Camera access, operator time and participant cooperation are acquisition resources in community screening. The system localizes the optic disc, examines superior and inferior rim neighborhoods and the central region, predicts the value of refocusing, exposure adjustment and eye-opening or framing adjustment, and allocates captures to the most promising actions. A new image triggers reassessment of the remaining actions. The budget sets how many captures are available; cost determines whether to continue.

This forms a coherent research story: **a screening system that actively seeks diagnostic information from the next photograph.** The preceding model already predicted local detail recovery. This round advances supervision to improvements in disease prediction and measures classification changes at equal acquisition capacity.

{formula}

Here, $I$ is the current image, $a$ a capture adjustment, $p$ the disease score, $y$ the training referral label, and $L$ a classification loss. Brier loss, $(p-y)^2$, measures both prediction direction and confidence. A second target directly measures whether a thresholded error is corrected. At execution, the inputs are current-image features and scores.

The contribution spans three measurable components: screening-relevant regions support the action; paired changes supervise action value; repeated observation converts value into acquisition decisions under limited resources. Existing localization, real same-eye image selection and the automatic workbench provide the surrounding workflow.

\\newpage

## Training action value with a fixed disease model

The data are AIROGS-light-v2. **767 images** from the original disease-validation partition now train the acquisition policy. Defocus, exposure, obstruction and a three-component mixture generate four scenarios per image: **{training['policy_training_scenarios']:,} scenarios and {training['training_states']:,} cumulative action states**. Up to three distinct adjustments produce eight possible combinations. Each action removes only its corresponding local degradation; the original photograph supplies the paired reference.

Known image-association groups divide these images into {training['inner_training_images']} candidate-training and {training['internal_validation_images']} internal-evaluation images. Internal evaluation permits at most one adjustment per scenario at 60% capacity. Total errors, then Brier score, select **{selected}**. Models are then refitted on all 767 policy-training images. Development outcomes do not enter this selection.

{chr(10).join(internal_en)}

Local inputs comprise 28 brightness, sharpness and pixel-distribution features from four regions. The score input is the disease probability's log odds. The embedding is the disease network's 1,280-dimensional pooled current-image representation. Principal component analysis is fitted within each applicable training partition and reduces it to 32 dimensions. Each of six combinations trains three actions and three seeds, with a fixed **150 gradient boosting iterations per head**. Each seed fits an 85% sample of state rows, and the final value prediction averages the three seeds. There is no separate selected epoch.

The disease network is the fixed EfficientNet-B0 checkpoint at **update 2,400**, seed 20261115. This round trains the acquisition policy; the disease network supplies fixed predictions and representations. The referral threshold remains 0.599103, the original validation-negative score's 95th percentile.

\\newpage

## Screening outcomes at equal capture capacity

Evaluation uses **773 AIROGS development images: 380 referable, 393 nonreferable, and 772 known association groups**. Each retains the preceding experiment's fixed degradation scenario and optic-disc location. First-capture and single-action scores are recomputed and checked for continuity, supporting direct comparison. These are controlled acquisition replays on an existing development cohort.

{table('en')}

Screening value minus detail value changes total errors by **{chosen['errors']-base['errors']:+d}**, with a paired association-group bootstrap 95% interval of **[{interval[0]:.1f}, {interval[1]:.1f}]**. Individual seed fits make **{seeds}** errors at 464 captures; the main table uses mean action values across the three seeds.

![Left: capture budget and classification errors with at most one adjustment per image. Right: reassessment after each adjustment, allowing several distinct actions on the same image. Both panels use the same 773 AIROGS development photographs; dashed lines show the complete reference after shared local resizing.](acquisition-results.en.png){{width=98%}}

The experiment connects local information to screening: the same capture count can yield different outcomes through the images selected, actions chosen and execution sequence. The existing detail model supports structural recovery, while the new model predicts classification value.

\\newpage

## Sequential acquisition, research position and next training

The sequential policy selects the currently highest-value image/action, executes it, and recomputes that image's remaining values. Each distinct action can occur at most once per image. The table compares exactly matched additional-capture counts on the same cohort.

{seqtable('en')}

At {seq['retakes']} additional captures, task value makes {seq['errors']} errors and detail value makes {seqbase['errors']}. Separate stopping replays record capture counts and outcomes at costs 0, 0.01, 0.025, 0.05 and 0.1. Costs are measured in predicted classification-loss reduction. Full values are in the [evaluation summary](../../../../runs/task_capture_20261201/evaluation-summary.json). Action effects currently come from controlled local degradation; real same-eye photographs support image selection, and recorded physical adjustments can next extend action-value supervision.

Related work supplies a clear foundation: Shen et al.'s interpretable quality assessment, Liu et al.'s multidimensional quality and real-time guidance, and Wang et al.'s infant fundus acquisition feedback establish quality diagnosis and acquisition feedback. Our research contribution centers on **learning an action's expected effect on disease prediction and evaluating policies at equal acquisition resources with repeated observation**. The presentation should develop this question through evidence linking actions, predicted value and screening changes.

Three training extensions follow: jointly train local representations, disease classification and action value so spatial features directly support acquisition; include partial improvement, exposure overshoot and new obstruction to learn uncertain physical outcomes; extend immediate value to two-step planning for diagnostic information that requires successive adjustments. A real-capture study can record actions, device settings and before/after images as direct supervision.

**Presentation statement: We study glaucoma screening that actively acquires information, predicting how the next capture changes the decision and directing limited capture opportunities to the most valuable adjustments.**

Related work: [Shen et al., 2020](https://doi.org/10.1016/j.media.2020.101654); [Liu et al., 2023](https://doi.org/10.1016/j.xpro.2023.102565); [Wang et al., 2025](https://doi.org/10.1038/s41598-025-10859-5). [Protocol](../../../../configs/task_capture_20261201/protocol.json) · [Runbook](../../../operations/task-capture-runbook.en.md) · [Previous active acquisition](../active-capture.en.md).
'''
    test_path=ROOT/'runs/task_capture_test_20261201/evaluation-summary.json'
    if test_path.exists():
        test=json.loads(test_path.read_text())
        single=row(test,'screening_value',.6);single_base=row(test,'detail_value',.6)
        repeated=row(test,'screening_value',.6,True);repeated_base=row(test,'detail_value',.6,True)
        ci_single=test['selected_minus_detail']['single']['paired_95pct']
        ci_repeat=test['selected_minus_detail']['sequential']['paired_95pct']
        test_claim_zh=f'在此前留出的 770 张 AIROGS 测试图的局部退化回放中，相同 462 次追加拍摄，单动作任务策略把总错误从细节策略的 {single_base["errors"]} 降至 {single["errors"]}；连续任务策略从 {repeated_base["errors"]} 降至 {repeated["errors"]}。开发集的对应单动作增量为少 {delta} 个错误。'
        test_claim_en=f'In local-degradation replay on 770 previously reserved AIROGS test images, at the same 462 additional captures, single-action task value reduced detail-value errors from {single_base["errors"]} to {single["errors"]}; sequential task value reduced them from {repeated_base["errors"]} to {repeated["errors"]}. The corresponding single-action development increment was {delta} fewer errors.'
        zh=zh.replace(claimzh,test_claim_zh);en=en.replace(claimen,test_claim_en)
        test_zh=['| 策略 | 拍摄次数 | 涉及图像 | 漏判 | 误报 | 总错误 |\n|---|---:|---:|---:|---:|---:|',
            f'| 退化首拍 | 0 | 0 | {test["first_capture"]["fn"]} | {test["first_capture"]["fp"]} | {test["first_capture"]["errors"]} |']
        test_en=['| Policy | Captures | Images adjusted | Misses | False positives | Errors |\n|---|---:|---:|---:|---:|---:|',
            f'| Degraded first capture | 0 | 0 | {test["first_capture"]["fn"]} | {test["first_capture"]["fp"]} | {test["first_capture"]["errors"]} |']
        for r,namezh,nameen in [(single_base,'单动作：细节收益','Single: detail value'),(single,'单动作：筛查收益','Single: screening value'),
            (repeated_base,'连续：细节收益','Sequential: detail value'),(repeated,'连续：筛查收益','Sequential: screening value')]:
            ending=f'| {r["retakes"]} | {r["touched_images"]} | {r["fn"]} | {r["fp"]} | {r["errors"]} |'
            test_zh.append(f'| {namezh} '+ending);test_en.append(f'| {nameen} '+ending)
        newzh=f'''\\newpage

## 留出测试：在新图像上复现动作价值

采集策略、三个种子模型、转诊阈值与拍摄预算先记录到协议，再运行原冻结数据中此前留出的 **770 张 AIROGS 测试图：385 张应转诊、385 张无需转诊，770 个关联组**。它们与策略训练和开发图的已知关联组均不交叉。测试仅运行内部选定的策略与既有对照，未用于拟合或改选模型。

{chr(10).join(test_zh)}

单动作策略相对细节收益少 **{single_base['errors']-single['errors']} 个总错误**，配对关联组 95% 区间为 **[{ci_single[0]:.0f}, {ci_single[1]:.0f}]** 个错误差。连续策略少 **{repeated_base['errors']-repeated['errors']} 个总错误**，区间 **[{ci_repeat[0]:.0f}, {ci_repeat[1]:.0f}]**；漏判由 {repeated_base['fn']} 降至 {repeated['fn']}，误报由 {repeated_base['fp']} 变为 {repeated['fp']}。两策略均使用 462 次机会，连续任务策略将其中部分机会用于同一张图的后续调整。

![770 张留出 AIROGS 测试图上的拍摄预算与错误。左为每张最多一次调整，右为每次调整后重新评估；虚线是共同缩放处理的完整参考图。每一预算下的策略拍摄次数相同。](reserved-test.zh.png){{width=98%}}

测试复现了主线：当前图像中的任务信息可以帮助预测更值得尝试的调整；连续观察进一步改善预算分配。这里的动作仍是局部退化的受控修正，实拍动作监督是下一轮训练方向。[测试汇总](../../../../runs/task_capture_test_20261201/evaluation-summary.json)与[逐图结果](../../../../runs/task_capture_test_20261201/selected-decisions.csv)保存完整记录。

'''
        newen=f'''\\newpage

## Reserved test: reproducing action value on new images

The policy, three-seed models, referral threshold and capture budgets were recorded before evaluating **770 previously reserved AIROGS test images: 385 referable, 385 nonreferable and 770 association groups** from the original frozen data. Known groups do not overlap policy-training or development images. Testing evaluates the internally selected policy and existing controls; it does not fit models or change the selection.

{chr(10).join(test_en)}

Single-action task value makes **{single_base['errors']-single['errors']} fewer errors** than detail value, with a paired association-group 95% interval of **[{ci_single[0]:.0f}, {ci_single[1]:.0f}]** for the error difference. Sequential task value makes **{repeated_base['errors']-repeated['errors']} fewer errors**, interval **[{ci_repeat[0]:.0f}, {ci_repeat[1]:.0f}]**. Misses decrease from {repeated_base['fn']} to {repeated['fn']}, while false positives change from {repeated_base['fp']} to {repeated['fp']}. Both policies use 462 opportunities; sequential task value directs some opportunities to additional adjustments of the same image.

![Capture budget and errors on 770 reserved AIROGS test images. Left: at most one adjustment per image. Right: reassess after every adjustment. Dashed lines show the complete reference after shared local resizing; policies have equal capture counts at each budget.](reserved-test.en.png){{width=98%}}

The reserved test reproduces the research mechanism: current-image task information helps predict useful adjustments, and repeated observation improves budget allocation. These actions remain controlled corrections of local degradation; real-action supervision is the next training direction. The [test summary](../../../../runs/task_capture_test_20261201/evaluation-summary.json) and [image decisions](../../../../runs/task_capture_test_20261201/selected-decisions.csv) retain the full records.

'''
        markerzh='\\newpage\n\n## 连续采集、研究定位与下一轮训练'
        markeren='\\newpage\n\n## Sequential acquisition, research position and next training'
        zh=zh.replace(markerzh,newzh+markerzh);en=en.replace(markeren,newen+markeren)
    zh=zh.replace('这里没有另选训练轮次。','').replace('，不是质量准入阈值','')
    en=en.replace(' There is no separate selected epoch.','')
    selected_inputs,selected_target=selected.rsplit('_',1)
    zh=zh.replace(f'**{selected}**',f'**{fzh[selected_inputs]}，预测'+('Brier 改善' if selected_target=='brier' else '分类错误减少')+'**')
    en=en.replace(f'**{selected}**',f'**{fen[selected_inputs]}, predicting '+('Brier improvement' if selected_target=='brier' else 'error reduction')+'**')
    for lang,content in [('zh',zh),('en',en)]:
        (OUT/f'task-acquisition.{lang}.md').write_text(content,encoding='utf-8')


def build():
    BUILD.mkdir(parents=True,exist_ok=True)
    records={}
    for lang in ['zh','en']:
        stem=f'task-acquisition.{lang}'
        tex=OUT/f'{stem}.tex'
        subprocess.run(['pandoc',str(OUT/f'{stem}.md'),'-s','-t','latex','-o',str(tex),'-V','mainfont=Cambria',
            '-V','CJKmainfont=Microsoft YaHei','-V','monofont=Consolas','-V','fontsize=10pt',
            '-V','geometry:margin=0.65in','-V','colorlinks=true'],cwd=OUT,check=True,capture_output=True)
        content=tex.read_text(encoding='utf-8').replace('\\begin{figure}','\\begin{figure}[H]')
        if lang=='en':
            def table_width(match):
                specification=match.group(2)
                if specification.count('\\real{')==6:
                    weights=iter([.32,.11,.13,.17,.13,.14])
                    specification=re.sub(r'\\real\{[0-9.]+\}',lambda _:r'\real{'+f'{next(weights):.4f}'+'}',specification)
                return match.group(1)+specification+match.group(3)
            content=re.sub(r'(\\begin\{longtable\}\[\]\{@\{\}\s*)(.*?)(@\{\}\})',table_width,content,flags=re.S)
        content=content.replace('\\begin{document}','\\usepackage{float}\n\\setCJKmonofont{Microsoft YaHei}\n'+
            ('\\renewcommand{\\figurename}{图}\n' if lang=='zh' else '')+'\\begin{document}')
        tex.write_text(content,encoding='utf-8')
        for iteration in range(2):
            p=subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error',f'-output-directory={BUILD}',str(tex)],cwd=OUT,capture_output=True)
            (BUILD/f'{stem}-build{iteration}.log').write_bytes(p.stdout+p.stderr)
            p.check_returncode()
        shutil.copyfile(BUILD/f'{stem}.pdf',OUT/f'{stem}.pdf')
        pages=[]
        with pymupdf.open(OUT/f'{stem}.pdf') as doc:
            for i,page in enumerate(doc):
                assert page.get_text().strip()
                path=BUILD/f'page-{lang}-{i+1:02d}.png'
                page.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(path)
                pages.append(path)
        for start in range(0,len(pages),4):
            sheet=Image.new('RGB',(1700,2280),'#ddd')
            for i,path in enumerate(pages[start:start+4]):
                img=ImageOps.contain(Image.open(path).convert('RGB'),(820,1080))
                x=(i%2)*850+(850-img.width)//2;y=(i//2)*1140+30
                sheet.paste(img,(x,y));ImageDraw.Draw(sheet).text((x,y-20),f'{lang.upper()} page {start+i+1}',fill='black')
            sheet.save(BUILD/f'contact-{lang}-{start//4+1}.jpg',quality=97)
        log=(BUILD/f'{stem}-build1.log').read_text(errors='replace')
        records[lang]=dict(pages=len(pages),all_pages_rendered=True,layout_warnings=[l for l in log.splitlines() if 'Overfull' in l or 'Missing character' in l])
    (OUT/'render-verification.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
    print(json.dumps(records,indent=2))


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    training=json.loads((RUN/'training-summary.json').read_text())
    summary=json.loads((RUN/'evaluation-summary.json').read_text())
    figures(summary);markdown(training,summary);build()
