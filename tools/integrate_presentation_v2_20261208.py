"""Integrate the v2 pitch with four Q&A slides; preserve demo and click cues."""
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import re
import shutil
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.append_presentation_appendix_20261207 import (
    text, rect, table, GREEN, INK, MUTED, PALE, LINE, sha,
)
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from lxml import etree
from PIL import Image, ImageDraw
import pymupdf

BUILD = ROOT / '.build/presentation-integration-20261208'
REPORT = ROOT / 'docs/progress/2026-12-08/presentation-integration'
ARCHIVE = ROOT / 'archive/presentation_versions/2026-12-08/pre-v2-integration'
FINAL = ROOT / 'docs/presentation/Group11_eye_finalpresentation.pptx'
V2 = ROOT / 'archive/presentation_versions/2026-12-08/pre-v2-integration/Group11_eye_revised_v2.pptx'
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'


def snapshot():
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    for src, name in [(FINAL, FINAL.name), (FINAL.with_suffix('.pdf'), FINAL.with_suffix('.pdf').name),
                      (V2, V2.name)]:
        dst = ARCHIVE / name
        if not dst.exists():
            shutil.copy2(src, dst)
    (ARCHIVE / 'integration-inputs.json').write_text(json.dumps({
        'reason': 'Preserve the nine-slide original pitch plus four Q&A slides and the supplied v2 before integration.',
        'files': [{'path': p.name, 'sha256': sha(p)} for p in ARCHIVE.glob('*.pptx')]
                 + [{'path': p.name, 'sha256': sha(p)} for p in ARCHIVE.glob('*.pdf')],
    }, indent=2) + '\n', encoding='utf-8')


def shape(slide, sid):
    return next(s for s in slide.shapes if s.shape_id == sid)


def edit(slide, sid, value=None, size=None, x=None, y=None, w=None, h=None):
    sh = shape(slide, sid)
    if value is not None:
        # Retain first-run formatting, including shape fills and animation target IDs.
        tf = sh.text_frame
        first = deepcopy(tf.paragraphs[0].runs[0]._r.rPr) if tf.paragraphs[0].runs else None
        tf.clear()
        for i, line in enumerate(value.split('\n')):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_after = Pt(2)
            p.line_spacing = 1.04
            run = p.add_run()
            run.text = line
            if first is not None:
                run._r.insert(0, deepcopy(first))
    if size is not None:
        for para in sh.text_frame.paragraphs:
            for run in para.runs:
                run.font.size = Pt(size)
    for key, value in [('left', x), ('top', y), ('width', w), ('height', h)]:
        if value is not None:
            setattr(sh, key, Inches(value))
    return sh


def notes_replace(slide, replacements):
    frame = slide.notes_slide.notes_text_frame
    value = frame.text
    for old, new in replacements:
        assert old in value, old
        value = value.replace(old, new)
    frame.text = value


def main_slides(prs):
    # Enlarge inherited text frames without changing their visible text.
    for sh in prs.slides[0].shapes:
        if sh.has_text_frame and sh.text == 'photo':
            sh.height += Inches(.2)
    s = prs.slides[1]
    edit(s, 3, h=1.51)
    edit(s, 4, h=.96)
    edit(s, 38, h=.56)
    for sh in s.shapes:
        if sh.has_table:
            sh.table.cell(0, 0).text = 'Usual approach'
            for para in sh.table.cell(0, 0).text_frame.paragraphs:
                for run in para.runs:
                    run.font.name = 'Arial'; run.font.size = Pt(17)
                    run.font.bold = True; run.font.color.rgb = RGBColor(255, 255, 255)
    s.notes_slide.notes_text_frame.text += (
        '\n\nEvidence clarification / 证据说明\n'
        'The table contrasts decision rules, rather than making an exhaustive claim about all commercial products. '
        '7.7 million refers to glaucoma-attributable distance vision impairment or blindness, not all glaucoma cases.\n'
        '表格比较决策规则；770 万指因青光眼导致远距离视力损害或失明的人数，并非青光眼总患者数。')

    s = prs.slides[2]
    edit(s, 2, 'Three decisions, offline on a clinic PC', 32)
    edit(s, 30, 'Use limited retakes and specialist time to reduce missed cases', 19)
    edit(s, 34, 'Which retake helps screening?', 16, h=.37)
    edit(s, 35, 'Input: first retinal photo', 17)
    edit(s, 37, 'Gradient-boosted trees\n28 optic-disc image features', 16)
    edit(s, 39, 'Refocus, exposure or framing', 16)
    edit(s, 40, 'Research: rank actions by expected screening benefit', 15, h=.6)
    edit(s, 45, 'Does the image need referral?', 16, h=.37)
    edit(s, 46, 'Input: selected photo, 320 px', 17)
    edit(s, 48, 'EfficientNet-B0 + ResNet-50\nBaseline + bounded correction', 16)
    edit(s, 50, 'Output: screening score\nUse a frozen cutoff', 16)
    edit(s, 51, 'Why: runs locally; correction has a fixed maximum size', 15, h=.6)
    edit(s, 56, 'Which images need review?', 16, h=.37)
    edit(s, 57, 'Input: screening scores\n+ unreadable flags', 16)
    edit(s, 59, 'Borderline negatives first\nClosest to the screening cutoff', 16)
    edit(s, 61, 'Review queue\n10% budget', 15)
    edit(s, 62, 'Other images\nLocal result', 15)
    edit(s, 63, 'Why: target likely misses; unreadable images also need review', 15, h=.6)
    edit(s, 64, x=.67, y=6.23, w=12, h=.88)
    edit(s, 65, 'TRAINING', 13, x=.85, y=6.40, w=1.2, h=.3)
    edit(s, 66, '767 action-policy images / 24,544 simulated states  ·  15,480 screening images / 14 datasets',
         14, x=2.08, y=6.34, w=10.37, h=.3)
    edit(s, 67, 'Workbench predicts detail gain; the screening-benefit policy was evaluated in replay.',
         14, x=2.08, y=6.74, w=10.37, h=.3)
    edit(s, 68, 'Screening evaluation: 6,965 clean images; 6,217 degraded images. Full architecture and cohorts: A01–A02.',
         11, x=.67, y=7.17, w=12, h=.23)
    notes_replace(s, [('Third, send only the 10 percent most borderline or unreadable cases to an eye doctor.',
                       'Third, prioritize borderline negatives for specialist review within a ten percent image budget.')])
    # Stage 3's original script uses an approximate shorthand. Put the precise scope in Q&A notes.
    s.notes_slide.notes_text_frame.text += (
        '\n\nIntegrated deck clarification / 整合版补充\n'
        'The simulated 10% review budget counts images. Persistently unreadable images need review in practice '
        'and are not included as an extra free allowance in the reported clean-image experiment. '
        'The fixed correction bound preserves binary calls only outside the stated logit margin. '
        'The app routes full-field images to ResGlobal; locator fallback to ResDisc using the full image.\n'
        '10% 模拟复核名额按图像计数；实际流程需复核持续不可读图像，报告的干净图实验没有额外免费名额。'
        '有界残差仅在满足分数间隔条件时保证判定不翻转。')

    s = prs.slides[4]
    edit(s, 2, '25% fewer errors at the same retake budget', 32)
    edit(s, 30, 'Total screening errors on 770 reserved AIROGS images; equal simulated retake budgets', 17)
    edit(s, 52, 'Undegraded reference: 72 errors', 13, w=4.4)
    edit(s, 75, 'Nearly tied at 1.8 retakes: 74 vs 73', 13, x=5.72, w=3.74)
    # Preserve the prominent 38-point miss count and its paragraph hierarchy.
    miss = shape(s, 77)
    for para in miss.text_frame.paragraphs:
        for run in para.runs:
            run.text = run.text.replace('of 385 glaucoma eyes', 'of 385 referable images')
    edit(s, 78, 'At 462 retakes: 36 fewer errors; paired 95% confidence interval: 20–53 fewer.', 14, h=.3)
    edit(s, 79, '770 reserved AIROGS images: 385 referable / 385 nonreferable. Replay removes added degradation; frozen cutoff 0.599103.',
         11, h=.3)
    notes_replace(s, [('770 eyes', '770 images'), ('770只眼', '770张图像'),
                      ('385 glaucoma + 385 healthy AIROGS eyes', '385 referable + 385 nonreferable AIROGS images')])

    s = prs.slides[5]
    edit(s, 2, 'Screen offline and focus specialist time', 32)
    edit(s, 34, 'per image on the tested 4-thread CPU', 17, h=.4)
    edit(s, 36, 'AUROC: B0 → final model; higher is better', 16, h=.42)
    edit(s, 37, 'Fewer misses than B0 under simulated degradation', 16, y=4.94, h=.45)
    edit(s, 38, 'Optical degradation', 15, y=5.47, w=2.22, h=.37)
    edit(s, 39, y=5.52)
    edit(s, 40, '+161', 17, y=5.47, w=.85, h=.37)
    edit(s, 41, 'Persistent haze', 15, y=5.96, w=2.08, h=.37)
    edit(s, 42, y=6.01)
    edit(s, 43, '+276', 17, y=5.96, w=.85, h=.37)
    edit(s, 47, 'Simulated review: 10% of images', 18, w=5.0)
    edit(s, 49, 'Sensitivity: proportion of referable images detected', 15, h=.43)
    edit(s, 50, 'Review selection', 14, w=2.5, h=.4)
    edit(s, 51, 'Missed per 100\nreferable images', 13, y=3.61, w=2.17, h=.47)
    edit(s, 52, 'Specificity', 13, x=11.73, w=.85, h=.4)
    for sid in [55, 59, 63, 67]:
        edit(s, sid, size=15, x=10.92, w=.64)
    for sid in [56, 60, 64, 68]:
        edit(s, sid, size=15, x=11.73, w=.84)
    for sid in [54, 58, 62, 66]:
        sh = shape(s, sid)
        sh.width = int(sh.width * 1.43 / 1.86)
    for sid in [53, 57, 61, 65]:
        edit(s, sid, size=15, w=2.52, h=.38)
    edit(s, 69, 'Expected misses roughly halved. Specificity: 93.3% → 92.8%; false alarms are not corrected.',
         14, y=5.92, w=5.59, h=.6)
    edit(s, 70, 'Clean: 6,965 images / 17 sources, pooling development + test roles. Degraded: 6,217 images. Review: 697; reader 85% sensitivity / 95% specificity; cutoff 0.735.',
         11, y=6.86, w=12, h=.48)
    notes_replace(s, [('on cataract photos', 'under simulated persistent haze'),
                      ('碰到白内障照片', '在模拟持续雾化条件下'),
                      ('Model details: backup slide 10.', 'Model details: appendix A02 (slide 11).')])

    s = prs.slides[6]
    edit(s, 2, 'From a clinic pilot to wider use', 32)
    edit(s, 6, 'Start in southern India', 22, h=.44)
    edit(s, 7, 'Proposed partners: Aravind Eye Care System and CURE Glaucoma Foundation.\nBuild local referral pathways and train clinic staff.',
         18, y=3.42, h=1.57)
    edit(s, 10, 'Municipal health systems', 21, h=.48)
    edit(s, 11, 'Work with health departments to identify clinics, coordinate distribution and purchase across sites.',
         18, y=3.42, h=1.57)
    edit(s, 13, 'East Africa and other sites', 21, y=2.86, h=.48)
    edit(s, 14, 'Validate on new populations and cameras before wider rollout.\nRetrain using local data.',
         18, y=3.42, h=1.48)
    edit(s, 17, 'Runs with an existing fundus camera and an ordinary PC; inference is offline.',
         18, x=3.6, w=5.05, h=.7)
    notes_replace(s, [('so the model is retrained and less biased', 'so we can test and improve performance across sites')])

    s = prs.slides[7]
    # The original budget showed $200k while the script said $150k. Keep the spoken
    # amount and make the full $500k two-year planning allocation reviewable.
    for sh in list(s.shapes):
        if sh.shape_id != 2:
            sh._element.getparent().remove(sh._element)
    edit(s, 2, 'A two-year plan with $500,000', 32)
    rect(s, .67, 1.65, 5.8, 1.86, PALE, True)
    text(s, .91, 1.89, 5.32, .39, 'Year 1 · Set up a 3–4-clinic study', 21, GREEN, True)
    text(s, .91, 2.48, 5.32, .98, 'Approvals, staff training and cameras where needed. Run beside routine care; record referrals.', 18, MUTED)
    rect(s, .67, 3.82, 5.8, 1.94, PALE, True)
    text(s, .91, 4.06, 5.32, .39, 'Year 2 · Retrain and validate', 21, GREEN, True)
    text(s, .91, 4.65, 5.32, .98, 'Compare with routine retakes and specialist readers. Measure cost per completed exam and plan expansion.', 18, MUTED)
    text(s, 6.91, 1.59, 5.76, .34, 'Two-year planning estimates', 19, GREEN, True)
    rows = [
        ['Allocation', 'USD'], ['Two part-time engineers', '$150k'],
        ['Study operations + specialist readers', '$140k'], ['Cameras where needed (4 × $12k)', '$48k'],
        ['Regulatory advice + submissions', '$40k'], ['Travel', '$30k'],
        ['Registration + compliance', '$22k'], ['Technician training (4 × $5k)', '$20k'],
        ['Reserve', '$50k'], ['Total', '$500k'],
    ]
    table(s, 6.91, 2.1, [4.54, 1.22], rows, [.43]*10, 16, (10-1,))
    text(s, .67, 6.79, 12, .39, 'Long-term: annual clinic subscription, coordinated through health systems.', 19, GREEN, True)
    notes_replace(s, [('the FDA 510(k) and registration', 'regulatory planning and compliance'),
                      ('They do not need to add to the full 500 thousand.',
                       'The full 500 thousand also covers study and reader time, with a reserve.'),
                      ('file for FDA clearance', 'assess the appropriate regulatory pathway'),
                      ('FDA small-business 510(k) fee is about 7 thousand; the rest of that line is a consultant estimate.',
                       'Regulatory advice, submissions and compliance are planning allowances; the applicable pathway and fees require confirmation during study setup.')])
    s.notes_slide.notes_text_frame.text += ('\n\nIntegrated budget / 整合版预算\n'
        'Planning allocation over two years: engineers 150k; study and readers 140k; cameras 48k; '
        'regulatory advice and submissions 40k; travel 30k; registration and compliance 22k; '
        'training 20k; reserve 50k; total USD 500k. Regulatory lines are planning allowances, not verified fees.\n'
        '两年合计 50 万美元；监管项目是预算额度，并非已核实的官方收费。')

    s = prs.slides[8]
    edit(s, 2, 'Conclusion', 32)
    edit(s, 10, 'Research question\n\nCan AI-guided screening reduce misses with limited retakes and specialist review?', 18)
    edit(s, 11, 'Innovation\n\nPredict which retake helps screening, then prioritize likely misses for review.', 18)
    edit(s, 12, 'Key results\n25% fewer errors\nAt 462 simulated retakes\n84.8% → 92.5%\nSensitivity with 10% simulated review', 18)
    for idx in [1, 3]:
        for run in shape(s, 12).text_frame.paragraphs[idx].runs:
            run.font.size = Pt(26); run.font.bold = True
    edit(s, 5, 'Thank you!', 38, x=3.06, y=5.9, h=.73)
    text(s, .67, 6.96, 12, .24, 'Separate experiments: 770 reserved AIROGS images (retakes); 6,965 pooled clean images (simulated review).', 11, MUTED)
    s.notes_slide.notes_text_frame.text = ('Optional closing | Barzin | about 10 seconds\n'
        'GlauCoDoc uses limited retakes and specialist time to reduce missed cases. '
        'These retrospective results support a prospective clinic study. Thank you.\n'
        'GlauCoDoc 用有限的重拍和专家时间减少漏判。现有回顾性结果支持下一步开展前瞻性诊所研究。谢谢。')


def appendix(prs, source):
    # Replace v2's single dense backup with the latest four-slide Q&A structure.
    last = prs.slides._sldIdLst[-1]
    prs.part.drop_rel(last.rId)
    prs.slides._sldIdLst.remove(last)
    for old in list(source.slides)[9:]:
        new = prs.slides.add_slide(prs.slides[2].slide_layout)
        for sh in list(new.shapes):
            sh._element.getparent().remove(sh._element)
        for sh in old.shapes:
            assert not sh.shape_type == 13, 'Appendix copying expects editable shapes without pictures'
            new.shapes._spTree.insert_element_before(deepcopy(sh._element), 'p:extLst')
        new.background.fill.solid()
        new.background.fill.fore_color.rgb = RGBColor(255, 255, 255)
        new.notes_slide.notes_text_frame.text = old.notes_slide.notes_text_frame.text
    s = prs.slides[10]
    old_notes = s.notes_slide.notes_text_frame.text
    backup = Presentation(ARCHIVE / V2.name).slides[9]
    technical = '\n'.join(sh.text for sh in backup.shapes if sh.has_text_frame and sh.text)
    technical = technical.replace('overlaps the clear set, not independent', 'separately constructed; shares some source images with the clean set')
    for sh in list(s.shapes):
        sh._element.getparent().remove(sh._element)
    text(s, .67, .32, 11.3, .25, 'APPENDIX A02', 11, GREEN, True)
    text(s, .67, .77, 12, .6, 'Model architecture and training choices', 31, INK, True)
    text(s, .67, 1.48, 12, .5, 'Action-value prediction, a bounded screening update, then a simple review rule.', 17, MUTED)
    rect(s, .67, 2.22, 5.84, 2.89, PALE, True)
    text(s, .9, 2.42, 5.38, .36, '01 · Retake research policy', 22, GREEN, True)
    text(s, .9, 3.02, 5.38, 1.47,
         '28 local features + B0 score + image embedding\n1,280 embedding features → 32 with training PCA\n3 actions × 3 seeds; 150 iterations per head\nPredict lower squared screening-score error', 17, MUTED)
    text(s, .9, 4.57, 5.38, .33, '54 candidate heads; 9 in the selected policy', 17, GREEN, True)
    rect(s, 6.82, 2.22, 5.84, 2.89, PALE, True)
    text(s, 7.05, 2.42, 5.38, .36, '02 · Offline screening architecture', 22, GREEN, True)
    text(s, 7.05, 3.02, 5.38, 1.12,
         'EfficientNet-B0: baseline + 1,280 image features\nResNet-50: 2,048 features; 5 metadata inputs\nGlobal and residual features fused for correction', 17, MUTED)
    text(s, 7.05, 4.17, 5.38, .43, 'z = z₀ + 2.5 × tanh(raw / 2.5)', 22, GREEN, True)
    text(s, 7.05, 4.7, 5.38, .29, 'Correction stays within ±2.5 logit units.', 16, MUTED)
    table(s, .67, 5.39, [4.58, 2.28, 5.14], [
        ['Training choice', 'Selected / final', 'Evidence'],
        ['Robust B0 fine-tuning', '+600 / +1,200', '15,480 train / 2,046 validation images'],
        ['Residual fine-tuning', '1,000 / 1,000', 'Paired blur, light, glare and haze'],
    ], [.4, .44, .44], 15)
    text(s, .67, 6.77, 12, .25, '03 · Review ranks borderline negatives. Workbench retakes use predicted detail gain; research retakes use screening benefit.', 13, MUTED)
    rect(s, .67, 7.08, 12, .012, LINE)
    text(s, .67, 7.19, 11.2, .18, 'Sources: frozen model configurations and training summaries. Detailed routing, guarantees and all v2 backup material remain in notes.', 9, MUTED)
    text(s, 12.05, 7.16, .62, .23, '11', 11, GREEN, True)
    s.notes_slide.notes_text_frame.text = old_notes + '\n\nV2 backup material, retained for Q&A\n' + technical + (
        '\n\nRouting clarification: ResGlobal for valid localization; ResDisc with full-image input on fallback. '
        'The bound preserves calls outside the margin; it does not guarantee correctness. '
        'The 10% experiment is an image budget without extra unreadable-image allowance. '
        'Robust B0 selected +600 / final +1,200; residual selected/final 1,000 / 1,000.')


def build():
    prs = Presentation(ARCHIVE / V2.name)
    source = Presentation(ARCHIVE / FINAL.name)
    main_slides(prs)
    appendix(prs, source)
    assert len(prs.slides) == 13
    out = BUILD / 'integrated-editable.pptx'
    prs.save(out)
    # Restore all untouched input parts. python-pptx must not rewrite GIF, media,
    # slide 4 timing, or the untouched author notes.
    merged = BUILD / 'integrated-source.pptx'
    with ZipFile(ARCHIVE / V2.name) as old, ZipFile(out) as new, ZipFile(merged, 'w', ZIP_DEFLATED) as target:
        for name in new.namelist():
            data = new.read(name)
            if name in old.namelist():
                if name.startswith('ppt/media/') or name in {
                    'ppt/slides/slide4.xml',
                    'ppt/slides/_rels/slide1.xml.rels', 'ppt/slides/_rels/slide4.xml.rels',
                    'ppt/notesSlides/notesSlide1.xml', 'ppt/notesSlides/notesSlide4.xml',
                }:
                    data = old.read(name)
            target.writestr(name, data)
    return merged


def export(path):
    import win32com.client
    app = win32com.client.Dispatch('PowerPoint.Application')
    deck = app.Presentations.Open(str(path), 0, 0, 0)
    overflow = []
    try:
        deck.SlideShowSettings.RangeType = 2
        deck.SlideShowSettings.StartingSlide = 1
        deck.SlideShowSettings.EndingSlide = 9
        deck.SaveAs(str(BUILD / FINAL.name), 24, -1)
        deck.SaveAs(str(BUILD / FINAL.with_suffix('.pdf').name), 32)
        for i in range(1, 14):
            slide = deck.Slides.Item(i)
            slide.Export(str(BUILD / f'slide-{i:02}.png'), 'PNG', 1600, 900)
            for sh in slide.Shapes:
                cells = [sh] if sh.HasTextFrame and sh.TextFrame.HasText else []
                if sh.HasTable:
                    cells += [sh.Table.Cell(r, c).Shape
                              for r in range(1, sh.Table.Rows.Count+1) for c in range(1, sh.Table.Columns.Count+1)]
                for cell in cells:
                    frame = cell.TextFrame2
                    available = float(cell.Height-frame.MarginTop-frame.MarginBottom)
                    if float(frame.TextRange.BoundHeight) > available + 2:
                        overflow.append({'slide': i, 'text': cell.TextFrame.TextRange.Text,
                                         'required': float(frame.TextRange.BoundHeight), 'available': available})
        print('FONT_EMBEDDING_REQUESTED', True)
        print('SHOW_RANGE', deck.SlideShowSettings.StartingSlide, deck.SlideShowSettings.EndingSlide)
    finally:
        deck.Close()
    embed_fonts(BUILD / FINAL.name)
    (BUILD / 'overflow.json').write_text(json.dumps(overflow, indent=2, ensure_ascii=False), encoding='utf-8')
    print('OVERFLOW', json.dumps(overflow, ensure_ascii=False, indent=2))
    return overflow


def embed_fonts(path):
    """Embed Arial using Windows' native font-embedding API."""
    REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
    R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    CT = 'http://schemas.openxmlformats.org/package/2006/content-types'
    parts = {}
    with ZipFile(path) as z:
        parts = {n:z.read(n) for n in z.namelist()}
    pres = etree.fromstring(parts['ppt/presentation.xml'])
    rels = etree.fromstring(parts['ppt/_rels/presentation.xml.rels'])
    types = etree.fromstring(parts['[Content_Types].xml'])
    font_list = etree.Element(f'{{{P}}}embeddedFontLst')
    entry = etree.SubElement(font_list, f'{{{P}}}embeddedFont')
    etree.SubElement(entry, f'{{{P}}}font', typeface='Arial', pitchFamily='34', charset='0')
    for k,(face,file) in enumerate([('regular','arial.ttf'),('bold','arialbd.ttf'),
                                    ('italic','ariali.ttf'),('boldItalic','arialbi.ttf')],1):
        data = native_embedded_font(700 if face in {'bold','boldItalic'} else 400,
                                    face in {'italic','boldItalic'})
        name=f'ppt/fonts/font{k}.fntdata'
        parts[name]=data
        rid=f'rIdEmbeddedArial{k}'
        etree.SubElement(rels,f'{{{REL}}}Relationship',Id=rid,Type=R+'/font',Target=f'fonts/font{k}.fntdata')
        etree.SubElement(entry,f'{{{P}}}{face}',attrib={f'{{{R}}}id':rid})
    before=pres.find(f'{{{P}}}defaultTextStyle')
    pres.insert(list(pres).index(before),font_list)
    pres.set('embedTrueTypeFonts','1')
    pres.set('saveSubsetFonts','0')
    etree.SubElement(types,f'{{{CT}}}Default',Extension='fntdata',ContentType='application/x-fontdata')
    for name,tree in [('ppt/presentation.xml',pres),('ppt/_rels/presentation.xml.rels',rels),('[Content_Types].xml',types)]:
        parts[name]=etree.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
    tmp=path.with_name('font-embedded.pptx')
    with ZipFile(tmp,'w',ZIP_DEFLATED) as z:
        for name,data in parts.items():
            z.writestr(name,data)
    tmp.replace(path)
    # Re-open in the native application and export the actual final package.
    import win32com.client
    app=win32com.client.Dispatch('PowerPoint.Application')
    deck=app.Presentations.Open(str(path),-1,0,0)
    try:
        assert deck.Slides.Count==len(Presentation(path).slides)
        deck.SaveAs(str(path.with_suffix('.pdf')),32)
    finally:
        deck.Close()


def native_embedded_font(weight, italic):
    """Generate Windows EOT data while honoring the source font's permissions."""
    import ctypes as c
    from ctypes import wintypes as w
    gdi, tt = c.WinDLL('gdi32'), c.WinDLL('t2embed')
    gdi.CreateCompatibleDC.argtypes=[w.HDC]; gdi.CreateCompatibleDC.restype=w.HDC
    gdi.CreateFontW.argtypes=[c.c_int]*5+[w.DWORD]*8+[w.LPCWSTR]
    gdi.CreateFontW.restype=w.HFONT
    gdi.SelectObject.argtypes=[w.HDC,w.HANDLE]; gdi.SelectObject.restype=w.HANDLE
    gdi.DeleteObject.argtypes=[w.HANDLE]; gdi.DeleteDC.argtypes=[w.HDC]
    write_type=c.WINFUNCTYPE(w.ULONG,c.c_void_p,c.c_void_p,w.ULONG)
    tt.TTEmbedFont.argtypes=[w.HDC,w.ULONG,w.ULONG,c.POINTER(w.ULONG),c.POINTER(w.ULONG),
        write_type,c.c_void_p,c.POINTER(w.USHORT),w.USHORT,w.USHORT,c.c_void_p]
    tt.TTEmbedFont.restype=w.LONG
    dc=gdi.CreateCompatibleDC(None)
    font=gdi.CreateFontW(-16,0,0,0,weight,int(italic),0,0,1,0,0,0,34,'Arial')
    previous=gdi.SelectObject(dc,font)
    chunks=[]
    @write_type
    def write(stream,buffer,length):
        chunks.append(c.string_at(buffer,length))
        return length
    privilege,status=w.ULONG(),w.ULONG()
    try:
        result=tt.TTEmbedFont(dc,0,1,c.byref(privilege),c.byref(status),write,None,None,0,0,None)
        assert result==0 and privilege.value==2, (result,privilege.value,status.value)
        data=b''.join(chunks)
        assert len(data)>80 and struct.unpack_from('<I',data)[0]==len(data)
        return data
    finally:
        gdi.SelectObject(dc,previous);gdi.DeleteObject(font);gdi.DeleteDC(dc)


def verify():
    p = Presentation(BUILD / FINAL.name)
    old = Presentation(ARCHIVE / V2.name)
    d = pymupdf.open(BUILD / FINAL.with_suffix('.pdf').name)
    assert len(p.slides) == 13 and len(d) == 13
    capture=json.loads((ROOT/'runs/task_capture_test_20261201/evaluation-summary.json').read_text())
    curve=[]
    for method,first_id in [('detail_value',55),('screening_value',65)]:
        values=[(0,capture['first_capture']['errors'])]+[
            (r['budget_per_image'],r['errors']) for r in capture['records']
            if r['method']==method and r['sequential']]
        assert len(values)==6
        for k,(budget,errors) in enumerate(values):
            marker=shape(p.slides[4],first_id+k)
            cx=(marker.left+marker.width/2)/914400
            cy=(marker.top+marker.height/2)/914400
            assert abs(cx-(1.48+7.98*budget/1.8))<.015
            assert abs(cy-(5.8-3.21*errors/200))<.015
            curve.append({'method':method,'retakes_per_image':budget,'errors':errors})
    triage=json.loads((ROOT/'runs/robust_certifiable_20261202/human-review-triage-summary.json').read_text())
    checked_review=[]
    for rule,budget,miss,spec in [('no_review',0,15.2,93.3),('random',.1,15.1,93.5),
                                  ('uncertainty',.1,12.0,95.8),('negative_priority',.1,7.5,92.8)]:
        r=next(r for r in triage['records'] if r['cohort']=='clean_disease_6965' and r['thr_rule']=='thr_95'
               and r['rule']==rule and r['review_budget']==budget)
        assert round(100*(1-r['realistic_sensitivity']),1)==miss
        assert round(100*r['realistic_specificity'],1)==spec
        checked_review.append({'rule':rule,'misses_per_100_referable':miss,'specificity_percent':spec})
    media = {}
    with ZipFile(ARCHIVE / V2.name) as a, ZipFile(BUILD / FINAL.name) as b:
        # PowerPoint can rename parts; compare content hashes, not paths.
        am = {sha_bytes(a.read(n)) for n in a.namelist() if n.startswith('ppt/media/')}
        bm = {sha_bytes(b.read(n)) for n in b.namelist() if n.startswith('ppt/media/')}
        assert am <= bm, 'Input media was changed or lost'
        media = {'all_input_media_hashes_preserved': True, 'unique_input_media': len(am)}
        fonts = [n for n in b.namelist() if n.startswith('ppt/fonts/')]
        assert fonts, 'PowerPoint did not embed fonts'
    animated = {}
    for i in [3, 4, 5, 6]:
        a = old.slides[i-1]._element.find(f'{{{P}}}timing')
        b = p.slides[i-1]._element.find(f'{{{P}}}timing')
        ids = {str(sh.shape_id) for sh in p.slides[i-1].shapes}
        targets = b.xpath('.//p:spTgt/@spid') if b is not None else []
        assert set(targets) <= ids, (i, set(targets)-ids)
        assert b is not None, i
        animated[str(i)] = {'animation_target_ids_valid': True, 'targets': len(targets),
                           'timing_xml_preserved': etree.tostring(a) == etree.tostring(b)}
    unchanged_notes = [i for i in range(1,10) if p.slides[i-1].notes_slide.notes_text_frame.text == old.slides[i-1].notes_slide.notes_text_frame.text]
    notes_changes = {}
    import difflib
    for i in range(1,10):
        left=old.slides[i-1].notes_slide.notes_text_frame.text
        right=p.slides[i-1].notes_slide.notes_text_frame.text
        if left != right:
            notes_changes[str(i)]='\n'.join(difflib.unified_diff(left.splitlines(),right.splitlines(),fromfile='v2',tofile='integrated',lineterm=''))
    (REPORT/'speaker-notes-changes.json').write_text(json.dumps(notes_changes,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    word_count = 0
    for i in range(1,10):
        note=p.slides[i-1].notes_slide.notes_text_frame.text
        if '\nScript\n' in note:
            script=note.split('\nScript\n',1)[1].split('\nClick cues',1)[0].split('\nPlayback',1)[0]
        elif i in [5,6]:
            script=note.split('\nQ&A backup',1)[0]
        elif i==2:
            script=note.split('\n\n',1)[0]
        elif i==9:
            script=note.split('\n',1)[1]
        else:
            continue
        script=re.sub(r'【[^】]*】|\[[^]]*\]','',script)
        word_count += len(re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*",script))
    with pymupdf.open() as pitch:
        pitch.insert_pdf(d, from_page=0, to_page=8)
        pitch.save(BUILD / 'Group11_eye_pitch.pdf')
    for i in range(13):
        d[i].get_pixmap(matrix=pymupdf.Matrix(1600/d[i].rect.width,1600/d[i].rect.width),alpha=False).save(BUILD/f'pdf-slide-{i+1:02}.png')
    for indices, name in [(range(1,7),'main-slides-1'),(range(7,10),'main-slides-2'),(range(10,14),'appendix-slides')]:
        sheet=Image.new('RGB',(1600,((len(indices)+1)//2)*475),'white')
        draw=ImageDraw.Draw(sheet)
        for k,i in enumerate(indices):
            x=k%2*800; y=k//2*475
            sheet.paste(Image.open(BUILD/f'pdf-slide-{i:02}.png').resize((800,450)),(x,y))
            draw.text((x+10,y+453),f'Slide {i}',fill='black')
        sheet.save(REPORT/f'{name}.png')
    result={'slides':13,'pitch_slides':9,'appendix_slides':4,'aspect_ratio':'16:9',
            'pdf_pages':len(d),'embedded_font_parts':len(fonts),**media,
            'animations':animated,'unchanged_v2_note_pages':unchanged_notes,
            'retake_curve_checked_against_records':curve,'review_comparison_checked_against_records':checked_review,
            'text_overflow':json.loads((BUILD/'overflow.json').read_text()),
            'approximate_spoken_english_words':word_count,
            'note_changes':'speaker-notes-changes.json',
            'pptx_sha256':sha(BUILD/FINAL.name),'pdf_sha256':sha(BUILD/FINAL.with_suffix('.pdf').name)}
    (REPORT/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def main():
    BUILD.mkdir(parents=True, exist_ok=True); REPORT.mkdir(parents=True, exist_ok=True)
    snapshot()
    output=build()
    overflow=export(output)
    if overflow:
        raise RuntimeError('Resolve text overflow before delivery')
    verify()


if __name__ == '__main__':
    main()
