# Active acquisition for glaucoma screening: learning the task value of the next capture

December 1, 2026 · [中文](task-acquisition.zh.md) · [English PDF](task-acquisition.en.pdf)

**We train a model to predict which adjustment to the current fundus photograph will most effectively improve screening.** In local-degradation replay on 770 previously reserved AIROGS test images, at the same 462 additional captures, single-action task value reduced detail-value errors from 152 to 136; sequential task value reduced them from 144 to 108. The corresponding single-action development increment was 37 fewer errors. This round completed 54 action regression heads across six input/target combinations and three random seeds, then extended single adjustments to sequential acquisition and cost-based stopping.

## Put limited capture capacity into actions that improve decisions

Camera access, operator time and participant cooperation are acquisition resources in community screening. The system localizes the optic disc, examines superior and inferior rim neighborhoods and the central region, predicts the value of refocusing, exposure adjustment and eye-opening or framing adjustment, and allocates captures to the most promising actions. A new image triggers reassessment of the remaining actions. The budget sets how many captures are available; cost determines whether to continue.

This forms a coherent research story: **a screening system that actively seeks diagnostic information from the next photograph.** The preceding model already predicted local detail recovery. This round advances supervision to improvements in disease prediction and measures classification changes at equal acquisition capacity.

$$V_a(I)=E[L(y,p(I))-L(y,p(I_{next}))\mid I,a].$$

Here, $I$ is the current image, $a$ a capture adjustment, $p$ the disease score, $y$ the training referral label, and $L$ a classification loss. Brier loss, $(p-y)^2$, measures both prediction direction and confidence. A second target directly measures whether a thresholded error is corrected. At execution, the inputs are current-image features and scores.

The contribution spans three measurable components: screening-relevant regions support the action; paired changes supervise action value; repeated observation converts value into acquisition decisions under limited resources. Existing localization, real same-eye image selection and the automatic workbench provide the surrounding workflow.

\newpage

## Training action value with a fixed disease model

The data are AIROGS-light-v2. **767 images** from the original disease-validation partition now train the acquisition policy. Defocus, exposure, obstruction and a three-component mixture generate four scenarios per image: **3,068 scenarios and 24,544 cumulative action states**. Up to three distinct adjustments produce eight possible combinations. Each action removes only its corresponding local degradation; the original photograph supplies the paired reference.

Known image-association groups divide these images into 536 candidate-training and 231 internal-evaluation images. Internal evaluation permits at most one adjustment per scenario at 60% capacity. Total errors, then Brier score, select **Local + score + embedding, predicting Brier improvement**. Models are then refitted on all 767 policy-training images. Development outcomes do not enter this selection.

| Current-image inputs | Value target | Internal evaluation errors |
|---|---|---:|
| Local features | Brier improvement | 165 |
| Local features | Error reduction | 172 |
| Local + disease score | Brier improvement | 155 |
| Local + disease score | Error reduction | 154 |
| Local + score + embedding | Brier improvement | 150 |
| Local + score + embedding | Error reduction | 150 |

Local inputs comprise 28 brightness, sharpness and pixel-distribution features from four regions. The score input is the disease probability's log odds. The embedding is the disease network's 1,280-dimensional pooled current-image representation. Principal component analysis is fitted within each applicable training partition and reduces it to 32 dimensions. Each of six combinations trains three actions and three seeds, with a fixed **150 gradient boosting iterations per head**. Each seed fits an 85% sample of state rows, and the final value prediction averages the three seeds.

The disease network is the fixed EfficientNet-B0 checkpoint at **update 2,400**, seed 20261115. This round trains the acquisition policy; the disease network supplies fixed predictions and representations. The referral threshold remains 0.599103, the original validation-negative score's 95th percentile.

\newpage

## Screening outcomes at equal capture capacity

Evaluation uses **773 AIROGS development images: 380 referable, 393 nonreferable, and 772 known association groups**. Each retains the preceding experiment's fixed degradation scenario and optic-disc location. First-capture and single-action scores are recomputed and checked for continuity, supporting direct comparison. These are controlled acquisition replays on an existing development cohort.

| Policy | Captures | Misses | False positives | Errors | Brier score |
|---|---:|---:|---:|---:|---:|
| Degraded first capture | 0 | 208 | 14 | 222 | 0.1773 |
| Quality priority + refocus | 464 | 190 | 15 | 205 | 0.1707 |
| Defect type | 464 | 147 | 19 | 166 | 0.1229 |
| Uncertainty + defect type | 464 | 139 | 19 | 158 | 0.1188 |
| Local detail value | 464 | 147 | 17 | 164 | 0.1245 |
| Screening value | 464 | 112 | 15 | 127 | 0.1014 |

Screening value minus detail value changes total errors by **-37**, with a paired association-group bootstrap 95% interval of **[-51.0, -23.0]**. Individual seed fits make **128 / 127 / 129** errors at 464 captures; the main table uses mean action values across the three seeds.

![Left: capture budget and classification errors with at most one adjustment per image. Right: reassessment after each adjustment, allowing several distinct actions on the same image. Both panels use the same 773 AIROGS development photographs; dashed lines show the complete reference after shared local resizing.](acquisition-results.en.png){width=98%}

The experiment connects local information to screening: the same capture count can yield different outcomes through the images selected, actions chosen and execution sequence. The existing detail model supports structural recovery, while the new model predicts classification value.

\newpage

## Reserved test: reproducing action value on new images

The policy, three-seed models, referral threshold and capture budgets were recorded before evaluating **770 previously reserved AIROGS test images: 385 referable, 385 nonreferable and 770 association groups** from the original frozen data. Known groups do not overlap policy-training or development images. Testing evaluates the internally selected policy and existing controls; it does not fit models or change the selection.

| Policy | Captures | Images adjusted | Misses | False positives | Errors |
|---|---:|---:|---:|---:|---:|
| Degraded first capture | 0 | 0 | 199 | 17 | 216 |
| Single: detail value | 462 | 462 | 133 | 19 | 152 |
| Single: screening value | 462 | 462 | 115 | 21 | 136 |
| Sequential: detail value | 462 | 404 | 127 | 17 | 144 |
| Sequential: screening value | 462 | 354 | 83 | 25 | 108 |

Single-action task value makes **16 fewer errors** than detail value, with a paired association-group 95% interval of **[-29, -2]** for the error difference. Sequential task value makes **36 fewer errors**, interval **[-53, -20]**. Misses decrease from 127 to 83, while false positives change from 17 to 25. Both policies use 462 opportunities; sequential task value directs some opportunities to additional adjustments of the same image.

![Capture budget and errors on 770 reserved AIROGS test images. Left: at most one adjustment per image. Right: reassess after every adjustment. Dashed lines show the complete reference after shared local resizing; policies have equal capture counts at each budget.](reserved-test.en.png){width=98%}

The reserved test reproduces the research mechanism: current-image task information helps predict useful adjustments, and repeated observation improves budget allocation. These actions remain controlled corrections of local degradation; real-action supervision is the next training direction. The [test summary](../../../../runs/task_capture_test_20261201/evaluation-summary.json) and [image decisions](../../../../runs/task_capture_test_20261201/selected-decisions.csv) retain the full records.

\newpage

## Sequential acquisition, research position and next training

The sequential policy selects the currently highest-value image/action, executes it, and recomputes that image's remaining values. Each distinct action can occur at most once per image. The table compares exactly matched additional-capture counts on the same cohort.

| Extra captures | Detail-value errors | Screening-value errors | Screening misses / false positives |
|---:|---:|---:|---:|
| 464 | 163 | 107 | 87 / 20 |
| 696 | 131 | 83 | 66 / 17 |
| 928 | 102 | 72 | 55 / 17 |
| 1392 | 70 | 70 | 54 / 16 |

At 928 additional captures, task value makes 72 errors and detail value makes 102. Separate stopping replays record capture counts and outcomes at costs 0, 0.01, 0.025, 0.05 and 0.1. Costs are measured in predicted classification-loss reduction. Full values are in the [evaluation summary](../../../../runs/task_capture_20261201/evaluation-summary.json). Action effects currently come from controlled local degradation; real same-eye photographs support image selection, and recorded physical adjustments can next extend action-value supervision.

Related work supplies a clear foundation: Shen et al.'s interpretable quality assessment, Liu et al.'s multidimensional quality and real-time guidance, and Wang et al.'s infant fundus acquisition feedback establish quality diagnosis and acquisition feedback. Our research contribution centers on **learning an action's expected effect on disease prediction and evaluating policies at equal acquisition resources with repeated observation**. The presentation should develop this question through evidence linking actions, predicted value and screening changes.

Three training extensions follow: jointly train local representations, disease classification and action value so spatial features directly support acquisition; include partial improvement, exposure overshoot and new obstruction to learn uncertain physical outcomes; extend immediate value to two-step planning for diagnostic information that requires successive adjustments. A real-capture study can record actions, device settings and before/after images as direct supervision.

**Presentation statement: We study glaucoma screening that actively acquires information, predicting how the next capture changes the decision and directing limited capture opportunities to the most valuable adjustments.**

Related work: [Shen et al., 2020](https://doi.org/10.1016/j.media.2020.101654); [Liu et al., 2023](https://doi.org/10.1016/j.xpro.2023.102565); [Wang et al., 2025](https://doi.org/10.1038/s41598-025-10859-5). [Protocol](../../../../configs/task_capture_20261201/protocol.json) · [Runbook](../../../operations/task-capture-runbook.en.md) · [Previous active acquisition](../active-capture.en.md).
