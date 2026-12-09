"""Append eight editable slides without rewriting the original deck's OPC parts.

PowerPoint is used only for PDF/PNG export. Original slide XML, speaker notes,
media, and timing parts remain byte-identical in the delivered PPTX.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / '.build/presentation-appendix-20261207'
REPORT = ROOT / 'docs/progress/2026-12-07/presentation-appendix'
DECK = ROOT / 'docs/presentation/Group11_eye_finalpresentation.pptx'
SNAPSHOT = ROOT / 'archive/presentation_versions/2026-12-07/pre-appendix'
INK, GREEN, MUTED, PALE, LINE, RUST, PEACH = (
    '182A23', '285542', '536359', 'E0E9DF', 'B9CDBC', 'A13E28', 'F2E1D5')
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def text(slide, x, y, w, h, value, size=18, color=INK, bold=False,
         align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.name = value.replace('\n', ' ')[:70]
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Pt(0)
    frame.margin_top = frame.margin_bottom = Pt(0)
    for i, line in enumerate(value.split('\n')):
        para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        para.alignment = align
        para.space_after = Pt(4)
        para.line_spacing = 1.06
        run = para.add_run()
        run.text = line
        run.font.name = 'Arial'
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = RGBColor.from_string(color)
    return box


def rect(slide, x, y, w, h, color=PALE, rounded=False):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(color)
    shape.line.fill.background()
    if rounded:
        shape.adjustments[0] = 0.12
    return shape


def header(prs, n, title, subtitle, sources, notes):
    slide = prs.slides.add_slide(prs.slides[2].slide_layout)
    for shape in list(slide.shapes):
        shape._element.getparent().remove(shape._element)
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(255, 255, 255)
    text(slide, .67, .32, 11.3, .25, f'APPENDIX A{n:02}', 11, GREEN, True)
    text(slide, .67, .77, 12, .6, title, 31, INK, True)
    text(slide, .67, 1.48, 12, .55, subtitle, 17, MUTED)
    rect(slide, .67, 7.01, 12, .012, LINE)
    text(slide, .67, 7.13, 11.2, .2, sources, 9, MUTED)
    text(slide, 12.05, 7.1, .62, .23, f'{9+n:02}', 11, GREEN, True, PP_ALIGN.RIGHT)
    slide.notes_slide.notes_text_frame.text = notes
    return slide


def table(slide, x, y, widths, rows, heights=None, size=16, highlights=()):
    if heights is None:
        heights = [.45] * len(rows)
    shape = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y),
                                   Inches(sum(widths)), Inches(sum(heights)))
    for j, width in enumerate(widths):
        shape.table.columns[j].width = Inches(width)
    for i, row in enumerate(rows):
        shape.table.rows[i].height = Inches(heights[i])
        for j, value in enumerate(row):
            cell = shape.table.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(.1)
            cell.margin_top = cell.margin_bottom = Inches(.045)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(
                GREEN if i == 0 else PALE if i in highlights else 'F4F6F3' if i % 2 else 'FFFFFF')
            cell.text = str(value)
            for para in cell.text_frame.paragraphs:
                para.space_after = Pt(0)
                para.line_spacing = 1.0
                for run in para.runs:
                    run.font.name = 'Arial'
                    run.font.size = Pt(size)
                    run.font.bold = i == 0 or i in highlights
                    run.font.color.rgb = RGBColor.from_string('FFFFFF' if i == 0 else INK)
            # Avoid theme borders that distract from the existing deck's simple style.
            for tag in ('lnL', 'lnR', 'lnT', 'lnB'):
                ln = etree.SubElement(cell._tc.get_or_add_tcPr(),
                                      '{http://schemas.openxmlformats.org/drawingml/2006/main}' + tag)
                etree.SubElement(ln, '{http://schemas.openxmlformats.org/drawingml/2006/main}noFill')
    return shape


def build_slides(base):
    release = read('data/prepared/expanded_20261113/release.json')
    audit = read('runs/robust_certifiable_20261202/five-benchmark-audit.json')
    triage = read('runs/robust_certifiable_20261202/human-review-triage-summary.json')
    test = read('runs/task_capture_test_20261201/evaluation-summary.json')
    prs = Presentation(base)
    prs.slide_width, prs.slide_height = Inches(13.3333333333), Inches(7.5)

    s = header(prs, 1, 'Data sources and the frozen disease release',
        '24,491 retinal photographs; source-defined glaucoma / referral labels retained.',
        'Sources: expanded_20261113 release and data-integration audit, November 13, 2026.',
        'EN: This is the frozen disease release, not a patient count. Source labels have different clinical definitions. '
        'KEH consists of optic-disc crops. The 17-source evaluation count is distinct from the training-source count.\n'
        '中文：这是冻结的疾病图像数据版本，计数单位为照片。各来源的青光眼或转诊标签定义保留原样，KEH 为视盘裁剪图。\n'
        'Source: data/prepared/expanded_20261113/release.json; docs/progress/2026-11-13/training-results/data-audit.en.md')
    text(s, .67, 2.16, 6.1, .35, 'Images by role', 21, GREEN, True)
    allocation = release['allocation']
    roles = [('Training', 'train'), ('Model validation', 'val'), ('Rule development', 'boundary'),
             ('Internal / added tests', 'test'), ('ACRIMA external test', 'external_acrima'),
             ('HYGD external test', 'external_hygd')]
    rows = [['Role', 'Images', 'Positive']]
    for label, role in roles:
        count = allocation['counts'][role]
        pos = sum(v for key, v in allocation['origin_role_positives'].items() if key.endswith('/'+role))
        rows.append([label, f'{count:,}', f'{pos:,}'])
    table(s, .67, 2.65, [3.43, 1.23, 1.23], rows, [.44]*7, 16, (1,))
    text(s, 7.05, 2.16, 5.6, .35, 'Training sources', 21, GREEN, True)
    counts = allocation['source_role_counts']
    source_rows = [['Source', 'Training images'], ['AIROGS-light-v2', '7,198'],
                   ['LAG', '2,887'], ['ODIR-5K', '2,185'], ['Kaggle eye diseases', '955'],
                   ['KEH (disc crops)', '918'], ['Chákṣu', '517'], ['GRAPE / BEH / FIVES', '693'],
                   ['Six smaller sources¹', '127']]
    assert sum(v for k, v in counts.items() if k.endswith('/train')) == 15480
    assert sum(int(row[1].replace(',', '')) for row in source_rows[1:]) == 15480
    table(s, 7.05, 2.65, [3.91, 1.71], source_rows, [.38]*9, 15)
    text(s, .67, 6.22, 12, .56,
         '¹ CRFO, MSHF, Fundus-AVSeg, HRF, LES-AV and AIROGS original RG.\n'
         'Positive means the source’s binary disease/referral endpoint; photographs are the unit of analysis.', 13, MUTED)

    s = header(prs, 2, 'Data integrity and evaluation cohorts',
        'Each experiment has its own denominator; repeated or paired images stay linked.',
        'Sources: frozen manifests, reserved-test protocol, robust audit and quality-data guides.',
        'EN: The clean Disease evaluation pools 2,053 rule-development + 3,470 reserved + 705 ACRIMA + 737 HYGD = 6,965 images '
        '(3,042 positive, 3,923 negative), from 17 sources. It is not wholly independent reserved testing. '
        'The CoFe/ArcNet cohort has 6,217 images across 18 sources and is not a subset of the 6,965-image cohort. '
        'The G1020 third-party mirror contributes 1,004 replay images; show the 5,213-image sensitivity analysis.\n'
        '中文：6,965 张干净评价图包含 2,053 张规则开发图、3,470 张留出测试图及 ACRIMA/HYGD 的 1,442 张外部测试图，'
        '共 3,042 张阳性、3,923 张阴性，不应称为完全独立的最终测试。跨来源退化队列单独构建，共 6,217 张图。\n'
        'Source: data/prepared/native_roi_20261202/manifest.csv; data/prepared/publication_acquisition_20261201/manifest.csv; '
        'runs/task_capture_test_20261201/evaluation-summary.json')
    table(s, .67, 2.2, [3.1, 1.36, 7.54], [
        ['Cohort', 'Size', 'Used for'],
        ['AIROGS policy training', '767', '536 candidate-fit + 231 internal-selection images; refit on all 767'],
        ['AIROGS development / test', '773 / 770', 'Action-policy replay; reserved test has 385 positive / 385 negative'],
        ['Clean Disease evaluation', '6,965', '17 sources; rule development + reserved tests + ACRIMA + HYGD'],
        ['CoFe / ArcNet replay', '6,217', '18 sources; optical degradation / additional persistent haze'],
        ['Real same-eye photographs', '138 pairs', '18 HRF defocus pairs + 120 Real Fundus low/high-quality pairs'],
    ], [.43,.55,.55,.55,.55,.55], 15)
    rect(s, .67, 5.73, 5.84, .95, PALE, True)
    text(s, .86, 5.89, 5.45, .64,
         'Identity audit: SHA-256 + RGB hashes + known patients + confirmed image families. Zero cross-role group crossings.', 15, INK)
    rect(s, 6.8, 5.73, 5.87, .95, PALE, True)
    text(s, 6.99, 5.89, 5.48, .76,
         'FIQS / EyeQ support quality training. Disease training has 72 real poor-quality positives; FIVES and MSHF quality definitions differ.', 14, INK)

    s = header(prs, 3, 'Capture design: local regions and action value',
        'Refocus, adjust exposure, or improve framing; reassess after the next photo.',
        'Sources: capture / active-capture training summaries and task-directed acquisition protocol.',
        'EN: Disc localization uses a 224-pixel EfficientNet-B0 multiscale segmentation network, trained on 414 Chákṣu images '
        'and selected at epoch 29 of 30 on 103 held-out images, soft Dice 0.9667. Four regions contribute 28 local features. '
        'The deployed workbench has five Stage-1 artifacts: locator, defect classifier, quality student, detail-gain predictor, '
        'and real-pair ranker. The task-value research policy adds the frozen disease logit and 1,280-dimensional embedding '
        '(PCA to 32 fitted within the training partition). Six input/target combinations × three actions × three seeds = 54 heads; '
        'selected local+score+embedding Brier policy uses nine heads. Each uses 150 gradient-boosting iterations.\n'
        '中文：工作台依据预计细节收益提示重拍，并用真实同眼照片训练的排序器选优。实验策略预测疾病判读损失改善；'
        '54 个回归头用于候选比较，最终方案为三个动作各三个随机种子，共九个头。\n'
        'Source: training/disc_segmenter.py; runs/capture_20261201/segmentation/run_summary.json; '
        'runs/active_capture_20261201/training-summary.json; docs/progress/2026-12-01/task-directed-acquisition/task-acquisition.en.md')
    for x, num, title, detail in [
        (.67, '01', 'Locate the optic disc', 'EfficientNet-B0 segmenter\n224 × 224 retinal input\nFour optic-disc regions\nRim, center and background'),
        (4.82, '02', 'Describe this image', '28 local image features\nDisease logit + embedding\n1,280 → 32 (training PCA)\nCurrent-image inputs only'),
        (8.97, '03', 'Predict the next gain', 'Three action regressors\n150 iterations per head\nMean of three seed models\nRetake, observe, rerank'),
    ]:
        rect(s, x, 2.33, 3.7, 2.67, PALE, True)
        text(s, x+.2, 2.52, 3.3, .3, num, 15, GREEN, True)
        text(s, x+.2, 3.02, 3.3, .4, title, 20, INK, True)
        text(s, x+.2, 3.56, 3.3, 1.36, detail, 16, MUTED)
    text(s, .67, 5.26, 12, .45,
         'Action value = expected reduction in (screening score − training label)²', 22, GREEN, True)
    text(s, .67, 5.97, 12, .61,
         'Workbench: predicts detail gain and ranks same-eye photos. Research policy: predicts screening benefit.\n'
         'Training: 767 AIROGS photos → 3,068 degradation scenarios → 24,544 cumulative action states.', 16, MUTED)

    s = header(prs, 4, 'Offline screening: a bounded residual update',
        'EfficientNet-B0 supplies a global score; ResNet-50 learns a controlled correction.',
        'Sources: certifiable_resdisc.py, robust training summaries and current workbench configuration.',
        'EN: Global embedding 1,280 and local embedding 2,048 are projected to 256 each. Their elementwise product and '
        'five metadata inputs (projected to 32) enter an 800-dimensional fusion head, hidden width 128. '
        'Delta = 2.5 tanh(raw/2.5); final score = sigmoid(z0+Delta). ResGlobal reads the full 320-pixel image. '
        'The deployed routing uses ResGlobal when localization is valid and ResDisc when localization falls back; '
        'in the latter case the disc branch also receives the full image. The correction bound guarantees the same '
        'binary call when |z0-logit(tau)| >= 2.5; it is not a correctness guarantee. '
        'Robust B0 selected +600 of 1,200 updates; residual models selected 1,000 of 1,000. '
        'Training uses paired analytic degradation, consistency weight 0.25 and Delta² penalty 0.015.\n'
        '中文：全局模型的分数加上幅度最多为 2.5 的残差，再转换为筛查分数。满足间隔条件只保证追加分支不会改变二分类结果。'
        'B0 使用验证集选出的 +600 更新，而非最后的 +1,200；两个残差分支均选中第 1,000 更新。\n'
        'Source: training/certifiable_resdisc.py; app/capture_inference.py; configs/robust_workbench_20261203/app-models.json; '
        'runs/robust_backbone_20261202/training-summary.json; runs/robust_certifiable_20261202/resglobal/training-summary.json')
    rect(s, .67, 2.28, 3.46, 1.9, PALE, True)
    text(s, .9, 2.5, 3.0, .37, 'Global encoder', 22, GREEN, True)
    text(s, .9, 3.07, 3.0, .99, 'EfficientNet-B0, 320 px\nz₀ + 1,280 image features\nFrozen global weights', 15, MUTED)
    text(s, 4.3, 2.96, .35, .45, '+', 26, GREEN, True)
    rect(s, 4.83, 2.28, 3.46, 1.9, PALE, True)
    text(s, 5.06, 2.5, 3.0, .37, 'Residual encoder', 22, GREEN, True)
    text(s, 5.06, 3.07, 3.0, .99, 'ResNet-50: 2,048 features\nGlobal–local feature fusion\nFive metadata inputs', 15, MUTED)
    text(s, 8.45, 2.96, .35, .45, '→', 26, GREEN, True)
    rect(s, 8.98, 2.28, 3.69, 1.9, PALE, True)
    text(s, 9.21, 2.5, 3.23, .37, 'Screening score', 22, GREEN, True)
    text(s, 9.21, 3.07, 3.23, .99, 'Δ = 2.5 × tanh(raw / 2.5)\np = sigmoid(z₀ + Δ)\nRefer above τ = 0.735071', 15, MUTED)
    table(s, .67, 4.62, [3.18, 2.7, 6.12], [
        ['Model', 'Selected / final update', 'Training and selection'],
        ['Robust EfficientNet-B0', '+600 / +1,200', '15,480 train; 2,046 validation; source-mean Brier'],
        ['Robust residual branches', '1,000 / 1,000', 'Paired optical degradation; clean + degraded validation Brier'],
    ], [.42,.48,.48], 15)
    text(s, .67, 6.3, 12, .56,
         'Routing: reliable disc location → ResGlobal; fallback → ResDisc with the full-image input.\n'
         'A bounded update preserves calls outside the margin band; it does not establish that those calls are correct.', 13, MUTED)

    s = header(prs, 5, 'Retake results on the reserved AIROGS test',
        '770 images: 385 referable + 385 nonreferable; same frozen classifier and threshold 0.599103.',
        'Source: task_capture_test_20261201/evaluation-summary.json; 2,000 association-group bootstrap repeats.',
        'EN: Selected local+score+embedding Brier policy, refitted on 767 policy-training images; no test fitting. '
        'Single action uses at most one retake per image. Sequential replay permits distinct adjustments on the same image '
        'and re-predicts after each adjustment. At 462 opportunities, sequential task value touches 354 images vs 404 for detail value. '
        'Errors fall 144→108 (25%); misses 127→83, false positives 17→25. Paired 95% error-difference CI [-53,-20]; '
        'single action [-29,-2]. Actions remove their matching local synthetic defect, not a guaranteed physical camera effect.\n'
        '中文：770 张留出 AIROGS 图共用固定模型与 0.599103 阈值。序贯策略允许同图执行不同动作，'
        '因此 462 次拍摄机会仅覆盖 354 张图，细节策略覆盖 404 张。总错误少 36、漏判少 44、误报多 8。\n'
        'Source: runs/task_capture_test_20261201/evaluation-summary.json; configs/task_capture_20261201/protocol.json')
    rows = [['Policy', 'Retakes', 'Adjusted', 'Misses', 'False +', 'Errors']]
    rows.append(['Degraded first photo', '0', '0', '199', '17', '216'])
    for seq, method, label in [(False,'detail_value','Single: detail value'),
                               (False,'screening_value','Single: screening value'),
                               (True,'detail_value','Sequential: detail value'),
                               (True,'screening_value','Sequential: screening value')]:
        row = next(r for r in test['records'] if r['method']==method and r['sequential']==seq and r['retakes']==462)
        rows.append([label, row['retakes'], row['touched_images'], row['fn'], row['fp'], row['errors']])
    table(s, .67, 2.3, [5.05,1.35,1.4,1.25,1.45,1.5], rows, [.47]*6, 17, (3,5))
    rect(s, .67, 5.49, 5.84, 1.19, PALE, True)
    text(s, .89, 5.64, 5.4, .42, '144 → 108 errors  (−25%)', 25, GREEN, True)
    text(s, .89, 6.2, 5.4, .25, 'Sequential difference −36; paired 95% CI [−53, −20]', 14, MUTED)
    rect(s, 6.8, 5.49, 5.87, 1.19, PEACH, True)
    text(s, 7.02, 5.65, 5.4, .4, '127 → 83 missed cases', 25, RUST, True)
    text(s, 7.02, 6.2, 5.4, .25, 'False positives 17 → 25; action effects are simulated.', 14, MUTED)

    s = header(prs, 6, 'Robust screening across clean and degraded images',
        'B0: global reader. S2: global + residual. Error counts use frozen τ = 0.735071.',
        'Source: robust_certifiable_20261202/five-benchmark-audit.json; full inference, no retakes.',
        'EN: AUROC describes ranking of positive versus negative images; higher is better. Brier is mean squared score error; lower is better. '
        'B0 = paired-degradation EfficientNet-B0. Clean S2 and Robust S2 use the same field-adaptive routing. '
        'Clean evaluation comprises 6,965 images across 17 sources and pools rule-development and held-out roles. '
        'CoFe and ArcNet each use 6,217 images across 18 sources with no additional captures. '
        'S@95 is a separate ROC threshold sweep, not the operating sensitivity at fixed tau. '
        'At tau the robust clean operating point is 84.8% sensitivity, 93.3% specificity. '
        'Exclude the G1020 mirror: n=5,213, robust CoFe AUROC 0.9098 and ArcNet AUROC 0.8572. '
        'CoFe S@95 full-cohort raw JSON is 54.9275%, displayed as 54.9%; ArcNet raw is 40.8702%, displayed as 40.9%.\n'
        '中文：AUROC 衡量阳性相对阴性的排序能力，越高越好；Brier 是平均分数平方误差，越低越好。'
        '表中漏判、误报和总错误全部使用固定阈值；S@95 单独扫描 ROC 阈值。'
        '干净队列固定阈值的实际敏感度/特异度为 84.8%/93.3%，不能与扫描得到的 81.0% 混用。\n'
        'Source: runs/robust_certifiable_20261202/five-benchmark-audit.json')
    rows = [['Condition / model', 'AUROC', 'Brier ↓', 'S@95¹', 'Misses', 'False +', 'Errors']]
    for name, key, stratum in [('Clean (6,965)', 'benchmark1_clean','ALL'),
                              ('CoFe (6,217)', 'benchmark2_cofe_6217','ALL_6217'),
                              ('ArcNet (6,217)', 'benchmark3_arcnet_6217','ALL_6217')]:
        for model, label in [('global_b0','B0'),('clean_adaptive','Clean S2'),('robust_adaptive','Robust S2')]:
            r = next(r for r in audit[key]['records'] if r['stratum']==stratum and r['thr_rule']=='thr_95'
                     and r['model']==model and (key!='benchmark1_clean' or r['scope']=='disease_evaluation'))
            rows.append([f'{name} / {label}', f"{r['auc']:.4f}", f"{r['brier']:.4f}",
                         f"{100*r['sens_at_95spec']:.1f}%", r['fn'], r['fp'], r['errors']])
    table(s, .67, 2.18, [4.57,1.3,1.35,1.2,1.18,1.22,1.18], rows, [.38]*10, 15, (3,6,9))
    text(s, .67, 6.24, 12, .53,
         '¹ S@95: sensitivity at ≥95% specificity from a ROC sweep. Fixed-threshold clean performance: 84.8% / 93.3%.\n'
         'G1020-mirror exclusion (5,213 images): robust AUROC is 0.9098 on CoFe and 0.8572 on ArcNet.', 13, MUTED)

    s = header(prs, 7, 'Specialist triage at the same 10% image workload',
        '6,965 clean images; 697 reviewed; simulated reader sensitivity 85%, specificity 95%.',
        'Source: human-review-triage-summary.json; τ = 0.735071; expected outcomes under the stated reader model.',
        'EN: The reader replaces the AI call on reviewed images; fractional counts are expectations. '
        'Negative priority orders negative calls nearest the threshold. Two-sided uncertainty ranks absolute logit distance '
        'to the threshold. Both consume exactly 697 image slots. The 92.5% sensitivity finding also changes specificity '
        'from 93.3% to 92.8%; 10% is an image workload, not a demonstrated patient-level workload or timed clinical trial. '
        'On mirror-excluded 5,213-image CoFe/ArcNet cohorts with 522 reviews, negative priority gives 73.9→83.0% '
        'and 57.5→68.7% sensitivity respectively.\n'
        '中文：假设专家在入选图像上替换 AI 判读，表内小数是期望计数。优先复核临界阴性得到较高敏感度，'
        '同时特异度由 93.3% 降至 92.8%；双侧临界复核的特异度较高。10% 以图像为分母。\n'
        'Source: runs/robust_certifiable_20261202/human-review-triage-summary.json; training/triage.py')
    rows = [['Review rule', 'Reviewed', 'Misses¹', 'False +¹', 'Sensitivity', 'Specificity']]
    for rule, label in [('no_review','AI alone'),('random','Random'),('uncertainty','Two-sided uncertainty'),
                        ('uncertainty_disagreement','Uncertainty + disagreement'),('negative_priority','Borderline negative first')]:
        r = next(r for r in triage['records'] if r['cohort']=='clean_disease_6965' and r['rule']==rule
                 and r['review_budget']==(0 if rule=='no_review' else .1))
        rows.append([label, r['reviewed'], f"{r['realistic_remaining_fn']:.1f}", f"{r['realistic_remaining_fp']:.1f}",
                     f"{100*r['realistic_sensitivity']:.1f}%", f"{100*r['realistic_specificity']:.1f}%"])
    table(s, .67, 2.35, [4.55,1.35,1.5,1.5,1.55,1.55], rows, [.47]*6, 16, (5,))
    text(s, .67, 5.57, 12, .43, '463 → 227.6 expected misses with borderline-negative priority', 25, GREEN, True)
    text(s, .67, 6.23, 12, .48,
         '¹ Fractional counts are expected values from the reader simulation. Specificity changes from 93.3% to 92.8%.\n'
         'Two-sided uncertainty trades some sensitivity for fewer false positives (88.0% sensitivity / 95.8% specificity).', 13, MUTED)

    s = header(prs, 8, 'Real photographs and practical validation',
        'Same-eye pairs test consistency; prospective captures must test real action effects.',
        'Sources: real-pair and latency benchmarks; prospective-study design in the December 3 review.',
        'EN: These pair results compare Robust ResGlobal with B0, rather than the full adaptive routing. '
        'A flip is a change in binary call between low- and high-quality photos of one eye; it is not a diagnostic error. '
        'HRF at threshold 0.5 improves from 4 to 2 flips, but at 0.735 both have 6. Real Fundus changes '
        '10→15 at 0.5 and 2→6 at 0.735. The 102.6 ms CPU benchmark covers B0 plus the residual reader, '
        'not image capture, localization, all quality models, cold start, or the whole visit. '
        'The next study must record physical retake actions, use a masked clinical reference, freeze thresholds '
        'and measure operator time and completed referrals.\n'
        '中文：真实同眼照片的翻转率衡量一致性，不代表判读准确率。HRF 在 0.5 阈值有改善，'
        '在固定 0.735 阈值没有改善；Real Fundus 的翻转数增加。0.10 秒对应 B0 与残差判读，未包含完整拍摄流程。\n'
        'Source: runs/robust_certifiable_20261202/five-benchmark-audit.json; docs/progress/2026-12-03/project-review.en.md')
    rows = [['Real same-eye cohort', 'Pairs', 'Flips @ 0.5\nB0 → robust', 'Flips @ 0.735\nB0 → robust']]
    for cohort, label in [('HRF same-eye (18)', 'HRF defocus'), ('Real Fundus (120)', 'Real Fundus low / high')]:
        b = next(r for r in audit['benchmark4_real_pairs_138'] if r['cohort']==cohort and r['model']=='global_b0')
        r = next(r for r in audit['benchmark4_real_pairs_138'] if r['cohort']==cohort and r['model']=='robust_resglobal')
        rows.append([label,b['pairs'],f"{b['flips_05']} → {r['flips_05']}",f"{b['flips_95']} → {r['flips_95']}"])
    table(s, .67, 2.29, [4.52,1.18,3.15,3.15], rows, [.62,.54,.54], 17)
    text(s, .67, 4.18, 12, .3,
         'Flip = a different call for the same eye; these comparisons are Robust ResGlobal versus B0.', 14, MUTED)
    rect(s, .67, 4.87, 3.65, 1.83, PALE, True)
    text(s, .88, 5.06, 3.23, .55, '0.103 s / eye', 30, GREEN, True)
    text(s, .88, 5.68, 3.23, .9,
         'B0 + residual, four threads\nOne tested CPU; warm run\nCapture workflow excluded', 15, MUTED)
    rect(s, 4.62, 4.87, 8.05, 1.83, PALE, True)
    text(s, 4.86, 5.08, 7.57, .38, 'Next validation', 23, GREEN, True)
    text(s, 4.86, 5.64, 7.57, .95,
         'Record real actions at new sites; freeze model and threshold.\n'
         'Use masked labels; measure misses, referrals and operator time.\n'
         'Track ungradability and referral completion; test real readers.', 15, MUTED)
    out = BUILD / 'generated-deck.pptx'
    prs.save(out)
    return out


def merge_appendix(base, supplement, output):
    with ZipFile(base) as zin, ZipFile(supplement) as addon:
        entries = {info.filename: zin.read(info.filename) for info in zin.infolist()}
        modified = {name:addon.read(name) for name in (
            '[Content_Types].xml', 'ppt/presentation.xml', 'ppt/_rels/presentation.xml.rels')}
        assert set(entries).issubset(addon.namelist()), 'Generated deck dropped an original part'
        with ZipFile(output, 'w', ZIP_DEFLATED) as zout:
            for name, raw in entries.items():
                zout.writestr(name, modified.get(name, raw))
            for name in addon.namelist():
                if name not in entries:
                    zout.writestr(name, addon.read(name))
    with ZipFile(output) as result:
        changed = [name for name, raw in entries.items() if result.read(name)!=raw]
    assert set(changed)==set(modified), changed
    assert len(Presentation(output).slides)==17
    return dict(original_parts=len(entries), modified_package_parts=changed,
                all_original_slides_notes_media_timing_preserved=True)


def export_review(path):
    import win32com.client
    app = win32com.client.Dispatch('PowerPoint.Application')
    deck = app.Presentations.Open(str(path.resolve()), 0, 0, 0)
    review = []
    try:
        deck.SaveAs(str((BUILD/'full-deck.pdf').resolve()), 32)
        for i in range(10, 18):
            slide = deck.Slides.Item(i)
            slide.Export(str((BUILD/f'slide-{i:02}.png').resolve()), 'PNG', 1600, 900)
            for shape in slide.Shapes:
                if shape.HasTextFrame and shape.TextFrame.HasText:
                    frame = shape.TextFrame2
                    required = float(frame.TextRange.BoundHeight)
                    available = float(shape.Height-frame.MarginTop-frame.MarginBottom)
                    if required > available+2:
                        review.append(dict(slide=i, name=shape.Name, required=required, available=available))
                if shape.HasTable:
                    for ri in range(1,shape.Table.Rows.Count+1):
                        for ci in range(1,shape.Table.Columns.Count+1):
                            cell=shape.Table.Cell(ri,ci).Shape
                            frame=cell.TextFrame2
                            available=float(cell.Height-frame.MarginTop-frame.MarginBottom)
                            if float(frame.TextRange.BoundHeight)>available+2:
                                review.append(dict(slide=i,cell=[ri,ci],text=cell.TextFrame.TextRange.Text,
                                                   required=float(frame.TextRange.BoundHeight),available=available))
        assert deck.Slides.Count==17
    finally:
        deck.Close()
    (BUILD/'layout-review.json').write_text(json.dumps(review,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return review


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    SNAPSHOT.mkdir(parents=True, exist_ok=True)
    source = SNAPSHOT / DECK.name
    if not source.exists():
        shutil.copy2(DECK, source)
        shutil.copy2(DECK.with_suffix('.pdf'), source.with_suffix('.pdf'))
    appendix = build_slides(source)
    output = BUILD / DECK.name
    verification = merge_appendix(source, appendix, output)
    verification.update(source_sha256=sha(source), output_sha256=sha(output),
                        original_slides=9, appendix_slides=8, total_slides=17,
                        archive=str(source.relative_to(ROOT)).replace('\\','/'))
    overflow = export_review(output)
    verification['text_overflow']=overflow
    (BUILD/'verification.json').write_text(json.dumps(verification,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(verification, ensure_ascii=False,indent=2))
    if overflow:
        raise RuntimeError('Resolve appendix text overflow before delivery')


if __name__=='__main__':
    main()
