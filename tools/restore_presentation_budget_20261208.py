"""Restore the supplied v2 budget while preserving the reviewed deck's other parts."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.append_presentation_appendix_20261207 import table, text, GREEN, MUTED, sha
from tools.refine_presentation_layout_20261208 import appendix_header
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from PIL import Image, ImageDraw
import pymupdf

FINAL = ROOT / 'docs/presentation/Group11_eye_finalpresentation.pptx'
ARCHIVE = ROOT / 'archive/presentation_versions/2026-12-08/pre-budget-restoration'
BUILD = ROOT / '.build/presentation-budget-20261208'
REPORT = ROOT / 'docs/progress/2026-12-08/presentation-budget'
AMOUNTS = [200, 48, 40, 30, 22, 20]


def build():
    for folder in [ARCHIVE, BUILD, REPORT]:
        folder.mkdir(parents=True, exist_ok=True)
    for name in [FINAL.name, FINAL.with_suffix('.pdf').name, 'Group11_eye_pitch.pdf']:
        if (FINAL.parent / name).exists() and not (ARCHIVE / name).exists():
            shutil.copy2(FINAL.parent / name, ARCHIVE / name)
    manifest = {'reason': 'Preserve layout-reviewed deck before restoring supplied v2 budget',
                'files': [{'path': p.name, 'sha256': sha(p)} for p in ARCHIVE.iterdir()
                          if p.suffix in {'.pptx', '.pdf'}]}
    (ARCHIVE / 'archive-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    source = ARCHIVE / FINAL.name
    prs = Presentation(source)
    for number, sid, content in [
        (3, 68, 'Workbench: detail gain. Research retake policy: screening benefit.'),
        (5, 79, '770 reserved AIROGS images (385 referable / 385 nonreferable); simulated retakes.'),
    ]:
        box = next(sh for sh in prs.slides[number - 1].shapes if sh.shape_id == sid)
        runs = [run for para in box.text_frame.paragraphs for run in para.runs]
        runs[0].text = content
        for run in runs[1:]:
            run.text = ''
    equipment = prs.slides[6]
    for sid, x, width, content in [
        (16, .983, 2.42, 'No special device\nneeded'),
        (17, 3.62, 4.72, 'Existing fundus camera + regular PC.\nOffline inference.'),
    ]:
        box = next(sh for sh in equipment.shapes if sh.shape_id == sid)
        box.left, box.top, box.width, box.height = map(Inches, [x, 5.79, width, .80])
        frame = box.text_frame
        frame.text = content
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        for para in frame.paragraphs:
            para.alignment = PP_ALIGN.LEFT
            para.line_spacing = 1.04
            para.space_before = para.space_after = Pt(0)
            for run in para.runs:
                run.font.name = 'Arial'
                run.font.size = Pt(20)
                run.font.bold = sid == 16
                from pptx.dml.color import RGBColor
                run.font.color.rgb = RGBColor.from_string(GREEN if sid == 16 else MUTED)
    slide = prs.slides[7]
    for shape in list(slide.shapes):
        if shape.has_table:
            shape._element.getparent().remove(shape._element)
        elif shape.has_text_frame and shape.text.startswith('Full itemized estimates'):
            shape._element.getparent().remove(shape._element)
    table(slide, 6.91, 2.35, [4.47, 1.29], [
        ['Category', 'Budget'], ['Two part-time engineers', '$200k'],
        ['Fundus cameras', '$48k'], ['FDA 510(k) + consultant', '$40k'],
        ['Travel', '$30k'], ['FDA registration', '$22k'],
        ['Technician training', '$20k'], ['New / unexpected costs', '$140k'],
        ['Total', '$500k'],
    ], [.44] * 9, 18, (7, 8))
    notes = slide.notes_slide.notes_text_frame.text
    notes = notes.split('\n\nIntegrated budget /')[0]
    notes = notes.replace('engineers at about 150 thousand', 'engineers at about 200 thousand')
    notes = notes.replace('the study and reader time, cameras only where a site has none',
                          'cameras only where a site has none')
    notes = notes.replace('The full 500 thousand also covers study and reader time, with a reserve.',
                          'These costs total 360 thousand, leaving 140 thousand for new or unexpected costs.')
    notes += ('\n\nBudget source / 预算来源\n'
              'Amounts restored from supplied v2: engineers 200k; cameras 48k; FDA 510(k) '
              'and consultant 40k; travel 30k; FDA registration 22k; training 20k. '
              'Subtotal 360k; unallocated remainder 140k; total USD 500k. '
              'Regulatory figures remain the original planning estimates, not newly verified fees.\n'
              '恢复用户 v2 的六项金额，合计 36 万美元；剩余 14 万美元用于新增或意外支出。'
              '不再单独新增研究与阅片费用。监管金额沿用原版规划估算。')
    slide.notes_slide.notes_text_frame.text = notes
    slide = prs.slides[13]
    appendix_header(slide, 5, 'Detailed budget for the two-year pilot',
                    'Listed costs total $360,000; $140,000 remains for new or unexpected costs.',
                    'Two-year planning estimates; regulatory amounts are planning allowances.')
    table(slide, .67, 2.2, [3.68, 1.22, 7.10], [
        ['Allocation', 'USD', 'Basis'],
        ['Two part-time engineers', '$200k', 'Engineering and software maintenance'],
        ['Fundus cameras where needed', '$48k', 'Four sites × $12,000'],
        ['FDA 510(k) + consultant', '$40k', 'Submission and consultant planning allowance'],
        ['Travel', '$30k', 'Site visits and implementation support'],
        ['FDA registration', '$22k', 'Planning estimate: $11,000 per year × 2'],
        ['Technician training', '$20k', 'Four sites × $5,000'],
        ['New / unexpected costs', '$140k', '$500,000 total minus $360,000 listed costs'],
        ['Total', '$500k', 'Two-year planning envelope'],
    ], [.48] * 9, 17, (7, 8))
    text(slide, .67, 6.71, 12, .26,
         'Listed costs: $360k; remaining allocation: $140k; total: $500k over two years.',
         14, MUTED)
    slide.notes_slide.notes_text_frame.text = notes
    editable = BUILD / 'budget-editable.pptx'
    prs.save(editable)
    changed = {'ppt/slides/slide3.xml', 'ppt/slides/slide5.xml', 'ppt/slides/slide7.xml',
               'ppt/slides/slide8.xml', 'ppt/slides/slide14.xml',
               'ppt/notesSlides/notesSlide8.xml', 'ppt/notesSlides/notesSlide14.xml'}
    output = BUILD / FINAL.name
    with ZipFile(source) as old, ZipFile(editable) as new, ZipFile(output, 'w', ZIP_DEFLATED) as target:
        for name in old.namelist():
            target.writestr(name, new.read(name) if name in changed else old.read(name))
    return source, output, changed


def export(output):
    import win32com.client
    app = win32com.client.Dispatch('PowerPoint.Application')
    deck = app.Presentations.Open(str(output), -1, 0, 0)
    overflow = []
    try:
        assert deck.Slides.Count == 14
        assert deck.SlideShowSettings.StartingSlide == 1 and deck.SlideShowSettings.EndingSlide == 9
        for i in [3, 5, 7, 8, 14]:
            for sh in deck.Slides.Item(i).Shapes:
                cells = [sh] if sh.HasTextFrame and sh.TextFrame.HasText else []
                if sh.HasTable:
                    cells += [sh.Table.Cell(r, c).Shape for r in range(1, sh.Table.Rows.Count + 1)
                              for c in range(1, sh.Table.Columns.Count + 1)]
                for cell in cells:
                    frame = cell.TextFrame2
                    if (frame.TextRange.BoundHeight > cell.Height - frame.MarginTop - frame.MarginBottom + 2
                            or frame.TextRange.BoundWidth > cell.Width - frame.MarginLeft - frame.MarginRight + 2):
                        overflow.append({'slide': i, 'text': cell.TextFrame.TextRange.Text})
        assert not overflow, overflow
        deck.SaveAs(str(output.with_suffix('.pdf')), 32)
    finally:
        deck.Close()
    return overflow


def verify(source, output, changed, overflow):
    with ZipFile(source) as a, ZipFile(output) as b:
        actual = {name for name in a.namelist() if a.read(name) != b.read(name)}
        assert actual == changed, actual
        assert len([name for name in b.namelist() if name.startswith('ppt/fonts/')]) == 4
    supplied = Presentation(ROOT / 'archive/presentation_versions/2026-12-08/pre-v2-integration/Group11_eye_revised_v2.pptx')
    original_text = '\n'.join(sh.text for sh in supplied.slides[7].shapes if sh.has_text_frame)
    assert all(f'${amount}k' in original_text for amount in AMOUNTS)
    assert sum(AMOUNTS) == 360 and 500 - sum(AMOUNTS) == 140
    for slide in list(Presentation(output).slides)[:9]:
        for shape in slide.shapes:
            if shape.has_text_frame:
                assert not any(tag in shape.text.lower() for tag in ['appendix', 'a01', 'a02', 'a03', 'a04', 'a05'])
    with pymupdf.open(output.with_suffix('.pdf')) as pdf:
        assert len(pdf) == 14
        with pymupdf.open() as pitch:
            pitch.insert_pdf(pdf, from_page=0, to_page=8)
            pitch.save(BUILD / 'Group11_eye_pitch.pdf')
        for i, page in enumerate(pdf, 1):
            page.get_pixmap(matrix=pymupdf.Matrix(1600 / page.rect.width, 1600 / page.rect.width),
                            alpha=False).save(BUILD / f'slide-{i:02}.png')
    for ids, name in [(list(range(1, 7)), 'main-slides-1'), (list(range(7, 10)), 'main-slides-2'),
                      (list(range(10, 15)), 'appendix-slides')]:
        sheet = Image.new('RGB', (1600, ((len(ids) + 1) // 2) * 475), 'white')
        draw = ImageDraw.Draw(sheet)
        for k, i in enumerate(ids):
            x, y = k % 2 * 800, k // 2 * 475
            sheet.paste(Image.open(BUILD / f'slide-{i:02}.png').resize((800, 450)), (x, y))
            draw.text((x + 10, y + 452), f'Slide {i}', fill='black')
        sheet.save(REPORT / f'{name}.png')
    result = {'pitch_slides': 9, 'appendix_slides': 5, 'pdf_pages': 14,
              'original_v2_amounts_usd_k': AMOUNTS, 'original_items_subtotal_usd_k': 360,
              'unallocated_remainder_usd_k': 140, 'budget_total_usd_k': 500,
              'changed_parts': sorted(changed), 'all_other_parts_byte_identical': True,
              'speaker_note_changes': 'Budget slide only: engineer amount, cost list, remainder and budget Q&A.',
              'media_animations_and_fonts_byte_identical': True, 'text_overflow': overflow,
              'slide7_equipment_box_aligned': True, 'slide7_equipment_text': 'Existing fundus camera + regular PC.',
              'main_slide_appendix_prompts_removed': True,
              'files': [{'path': p.name, 'sha256': sha(p)} for p in
                        [output, output.with_suffix('.pdf'), BUILD / 'Group11_eye_pitch.pdf']]}
    (REPORT / 'verification.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    source, output, changed = build()
    verify(source, output, changed, export(output))
