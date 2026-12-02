# Active image acquisition for glaucoma screening: from local quality to action value

December 1, 2026 · [中文](active-capture.zh.md) · [English PDF](active-capture.en.pdf)

**The research objective is to let AI identify where optic-disc detail is lost, choose what to adjust for the next photograph, and predict the benefit of that adjustment.** This round trained action-value models, completed equal-capacity and disease-replay experiments, and packaged the workflow as an interactive website. Existing public contours, real same-eye pairs and controlled degradation support automatic training and evaluation by the group.

## A concrete innovation claim

Community fundus acquisition requires actionable guidance about how to obtain a more useful next photograph. The system turns the current image into three outputs: the disc region needing attention, an executable acquisition adjustment, and the expected detail recovered by each adjustment. After another capture, it compares photographs, retains the better input and updates the screening score.

The project connects **local quality around screening-relevant structures, action-specific information gain, and decisions within a chosen capture budget**. Superior and inferior rim neighborhoods and the disc center define the target regions. Refocusing, adjusting exposure and changing eye opening or framing define the actions. The gain model selects promising next adjustments. The website presents the complete sequence, while experiments compare information recovery and classification changes at equal numbers of additional captures.

For action $a$, the model learns

$$G_a(I)=E[Q(I_{next})-Q(I)\mid I,a].$$

Here, $Q$ measures local detail retention and $G_a$ predicts the adjustment's gain. The system can choose the largest expected gain or include acquisition cost in allocation. Quality and guidance are computed automatically. Users can finish the current analysis or take additional photographs; image observations are optional.

**Presentation statement:** We study active acquisition for glaucoma screening, learning the information value of the next capture action from local optic-disc detail and improving acquisition quality and screening inputs under a limited capture budget.

\newpage

## Automatic training and evaluation with existing annotations

Existing Chákṣu majority disc contours provide centers and diameters. These define superior and inferior rim neighborhoods and a central region. The preceding segmenter qualified 221 crops among 229 geometric evaluation images and supplies localization for this experiment.

Action training used 414 Chákṣu images and held out 103 images using the existing image-association groups. Twelve scenarios per photograph cover unchanged images, single defocus, exposure and obstruction, and mixed degradation. This produced 4,968 training and 1,236 held-out scenarios. A simulated adjustment removes only its matching component, retaining other degradation. The original image supplies a spatially matched reference and an automatic before/after target.

Detail retention uses structural similarity, SSIM, which combines luminance, contrast and local structure. Superior and inferior neighborhoods each receive weight 0.4, and the center receives 0.2. Multiplying the 0–1 index by 100 gives a 0–100 score. Twenty-eight brightness, sharpness and pixel-distribution features from four regions predict three regional SSIM values and three action-specific SSIM changes. Six gradient boosting regressors each completed a fixed 150 iterations.

### Which strategy recovers more detail at equal capture capacity?

Each strategy received exactly 742 adjustments among the 1,236 held-out scenarios:

| Strategy | Adjustments | Mean detail gain | Mean detail after adjustment |
|---|---:|---:|---:|
| Low-quality priority, always refocus | 742 | +1.86 points | 59.90 |
| Select action by defect type | 742 | +17.42 points | 75.45 |
| Allocate and select by predicted gain | 742 | **+23.23 points** | **81.27** |
| Ideal reference with known actual gains | 742 | +23.96 points | 81.99 |

Mean first-capture detail was 58.04. Gain-based selection recovered **5.82 more points** than defect-type selection, with paired association-group 95% interval **[5.02, 6.60]**. At capacities of 371 and 1,113 adjustments, increments were 4.91 and 9.91 points. Adjustment counts match exactly at each capacity; differences arise from allocation and action selection.

![Left: mean detail gain at different capacities on 1,236 held-out scenarios. Right: classification errors in local degradation replay on 773 AIROGS development photographs; each adjustment strategy uses 464 capture opportunities.](active-results.en.png){width=96%}

\newpage

## Connecting information gain to disease screening

Disease replay used 773 AIROGS-light-v2 development photographs: 380 referable and 393 nonreferable. Each image received one fixed local degradation scenario. The same region was compared before adjustment and after refocusing, exposure correction or obstruction correction. The disease model retained the seed-20261115 EfficientNet-B0 checkpoint at update 2,400. Threshold 0.599103 is the negative-score 95th percentile on 767 validation images.

Each strategy used exactly 464 adjustments, retaining first-capture predictions for other images:

| Input or acquisition strategy | Misses | False positives | Total errors |
|---|---:|---:|---:|
| Complete reference with shared local resizing | 53 | 16 | 69 |
| Locally degraded first capture | 208 | 14 | 222 |
| Low-quality priority, always refocus | 190 | 15 | 205 |
| Select action by defect type | 147 | 19 | 166 |
| Allocate and select by predicted gain | **147** | **17** | **164** |

Gain-based selection reduced total errors by 58 and misses by 61 relative to degraded first captures. It reduced total errors by 41 versus always refocusing. Compared with defect-type selection, it produced two fewer errors and recovered 6.12 more points of local detail on average. The replay demonstrates that allocating captures to targeted adjustments can recover information used by the existing screening classifier.

### Real same-eye photographs support selection and demonstration

A paired preference calibrator used the existing 60 Real Fundus calibration pairs. Whole-image q, global sharpness and three regional sharpness values fit a positive-weight paired ranking model. Replay on the other 60 Real Fundus pairs and 18 HRF same-eye pairs selected the reference better photograph in **60/60 and 17/18** pairs. These are previously used replay splits.

The website's image-preference score comes from real-pair calibration and compares photographs. Expected detail gain comes from the action model and compares adjustments. Regional bars show standardized local edge variation. Each corresponds to its own training target, and expert confirmations are not required to continue the page.

Current action-gain and disease-improvement measurements come from controlled local degradation experiments. Real pairs support image selection and workflow replay. This provides a complete route for the group to train, compare and demonstrate the system now, then extend the action set and acquisition sequences.

\newpage

## Portable website and automatic acquisition workbench

The homepage explains the study through an interactive example: analyze the first image, compare the three action values, drag the comparison between same-eye photographs, and inspect quality and screening results. An evidence section presents equal-capacity experiments; a methods section explains local regions, action value and the acquisition loop.

![Real same-eye photographs and action values in the interactive website. The pair is from Real Fundus, and the trained model computes the action values on the right.](active-website.png){width=96%}

**Portable website:** [site/index.html](../../../site/index.html) opens directly in a browser. HTML, CSS, JavaScript, image previews and model demonstration data are contained in the directory, suitable for class presentation or static hosting.

**Automatic workbench:** The local homepage is <http://127.0.0.1:8000>, with uploads at <http://127.0.0.1:8000/capture>. Users can analyze the current image or allow one, two or three additional captures. Every photograph automatically produces local quality, action suggestions and a disease score. The workbench compares changes, retains a better image, restores records after refresh and exports JSON. Image observations are optional.

Thirty-five relevant tests passed. Browser verification covers portable and served pages, three real uploads, screening without ratings, retention of a better second photograph, closure, reload, export and mobile layout. See the [active-acquisition runbook](../../operations/active-capture-runbook.en.md). Previous reports, checkpoints and data paths remain available.

The next experiments can extend three directions directly: finer local defect maps with a sharpness baseline; sequential action selection across degradation combinations and costs; and adding action-value targets to a local disease branch to compare structural information with classification benefit. The central measurable question remains: **at equal acquisition resources, how much useful information does the model's next recommended action recover?**
