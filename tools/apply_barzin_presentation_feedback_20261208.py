"""Restore Barzin's content, retain the cost table, and remove footer/source clutter."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from copy import deepcopy
import json
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.append_presentation_appendix_20261207 import text, GREEN, MUTED, sha
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
import pymupdf

FINAL = ROOT / 'docs/presentation/Group11_eye_finalpresentation.pptx'
V2 = ROOT / 'archive/presentation_versions/2026-12-08/pre-v2-integration/Group11_eye_revised_v2.pptx'
BUILD = ROOT / '.build/presentation-barzin-20261208'
ARCHIVE = ROOT / 'archive/presentation_versions/2026-12-08/pre-barzin-feedback'


def shape(slide, sid):
    return next(sh for sh in slide.shapes if sh.shape_id == sid)


def style(box, size, bold=False):
    for para in box.text_frame.paragraphs:
        para.space_before = para.space_after = Pt(0)
        para.line_spacing = 1.04
        for run in para.runs:
            run.font.name = 'Arial'
            run.font.size = Pt(size)
            run.font.bold = bold


def clean_notes(notes):
    result = []
    section = False
    for line in notes.splitlines():
        stripped = line.strip()
        if re.match(r'^(?:Sources?|Rebuild|Budget source)(?:\s*[:/]|$)', stripped, re.I):
            section = ':' not in stripped or stripped.lower().startswith(('budget source', 'rebuild'))
            continue
        if section:
            if not stripped:
                section = False
                result.append('')
            continue
        if re.search(r'(?:^|[\s:])(?:runs|docs|data|configs|training|app|tools|\.build)/|https?://|\b\S+\.(?:json|csv|py|md|pptx|pdf)\b', line):
            if re.search(r'\bSource:', line, re.I):
                prefix = re.split(r'\bSource:', line, flags=re.I)[0].strip()
                if prefix:
                    result.append(prefix)
            continue
        result.append(line)
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(result)).strip()


def build():
    BUILD.mkdir(parents=True, exist_ok=True)
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    for name in [FINAL.name, FINAL.with_suffix('.pdf').name, 'Group11_eye_pitch.pdf']:
        if (FINAL.parent / name).exists() and not (ARCHIVE / name).exists():
            shutil.copy2(FINAL.parent / name, ARCHIVE / name)
    (ARCHIVE / 'archive-manifest.json').write_text(json.dumps({
        'reason': 'Preserve the reviewed deck before Barzin feedback',
        'files': [{'path': p.name, 'sha256': sha(p)} for p in ARCHIVE.iterdir()
                  if p.suffix in {'.pptx', '.pdf'}]}, indent=2) + '\n', encoding='utf-8')
    prs = Presentation(ARCHIVE / FINAL.name)
    old = Presentation(V2)
    current_table = next(sh for sh in prs.slides[7].shapes if sh.has_table)
    table_xml = deepcopy(current_table._element)
    for number in [7, 8]:
        target = prs.slides[number - 1]
        for sh in list(target.shapes):
            sh._element.getparent().remove(sh._element)
        for sh in old.slides[number - 1].shapes:
            target.shapes._spTree.insert_element_before(deepcopy(sh._element), 'p:extLst')

    slide = prs.slides[6]
    for sid, x, width, value in [(16, .983, 2.42, 'No special device\nneeded'),
                                (17, 3.62, 4.72, 'Existing non-mydriatic camera\n+ regular PC; no cloud')]:
        box = shape(slide, sid)
        box.left, box.top, box.width, box.height = map(Inches, [x, 5.79, width, .80])
        box.text_frame.text = value
        box.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        for para in box.text_frame.paragraphs:
            para.alignment = PP_ALIGN.LEFT
        style(box, 20, sid == 16)
        for para in box.text_frame.paragraphs:
            for run in para.runs:
                run.font.color.rgb = RGBColor.from_string(GREEN if sid == 16 else MUTED)
    shape(slide, 15).height = Inches(1.1)
    # Preserve every original rollout paragraph, using aligned text boxes.
    for sid in [7, 11, 14]:
        box = shape(slide, sid)
        box.top, box.height = Inches(3.48), Inches(1.65)

    slide = prs.slides[7]
    for sh in list(slide.shapes):
        if sh.left / 914400 >= 7.0:
            sh._element.getparent().remove(sh._element)
    for sid, x, y, w, h in [(4, .67, 1.78, 5.8, 1.83), (6, .92, 2.02, 5.3, .43),
                            (7, .92, 2.64, 5.3, .80), (8, .67, 4.0, 5.8, 2.15),
                            (10, .92, 4.20, 5.3, .65), (11, .92, 4.95, 5.3, 1.09),
                            (42, .67, 6.79, 12, .40)]:
        box = shape(slide, sid)
        box.left, box.top, box.width, box.height = map(Inches, [x, y, w, h])
    shape(slide, 10).text_frame.text = 'Retrain, validate, expand:\n(months 13-24)'
    for sid in [6, 10]:
        style(shape(slide, sid), 20, True)
    for sid in [7, 11]:
        style(shape(slide, sid), 17)
    style(shape(slide, 42), 18, True)
    # Use a fresh ID so the table does not share an ID with a restored shape.
    table_xml.xpath('./p:nvGraphicFramePr/p:cNvPr')[0].set('id', '50')
    slide.shapes._spTree.insert_element_before(table_xml, 'p:extLst')
    text(slide, 6.91, 1.78, 5.76, .40, 'Cost breakdown · USD', 21, GREEN, True)

    slide = prs.slides[8]
    text(slide, 6.43, 2.18, 6.24, .39, 'Key Conclusions', 22, GREEN, True)
    for sid, y, height in [(9, 2.75, 1.60), (10, 3.00, .57), (11, 3.65, .46),
                           (12, 4.58, 1.65), (13, 4.84, .57), (14, 5.49, .46)]:
        box = shape(slide, sid)
        box.top, box.height = Inches(y), Inches(height)
    thank = shape(slide, 16)
    thank.left, thank.top, thank.width, thank.height = map(Inches, [4.67, 6.58, 4, .68])
    for para in thank.text_frame.paragraphs:
        para.alignment = PP_ALIGN.CENTER
    style(thank, 36, True)

    removed = {}
    notes_changes = []
    for i, slide in enumerate(prs.slides, 1):
        for sh in list(slide.shapes):
            keep = (i == 8 and sh.shape_id == 42) or (i == 9 and sh.shape_id == 16)
            footer = sh.top / 914400 >= 6.65 and not keep
            # Thank-you is deliberately large and lower on the page.
            if footer and ((sh.has_text_frame and sh.text.strip()) or sh.height / 914400 < .06):
                removed.setdefault(str(i), []).append(sh.text if sh.has_text_frame else 'footer rule')
                sh._element.getparent().remove(sh._element)
        notes = slide.notes_slide.notes_text_frame.text
        cleaned = clean_notes(notes)
        if cleaned != notes:
            slide.notes_slide.notes_text_frame.text = cleaned
            notes_changes.append(i)
        # Deleted footer targets must also be removed from animation XML.
        timing = slide._element.find('{http://schemas.openxmlformats.org/presentationml/2006/main}timing')
        if timing is not None:
            ids = {str(sh.shape_id) for sh in slide.shapes}
            for effect in list(timing.xpath('.//p:par[p:cTn/@presetClass]')):
                if set(effect.xpath('.//p:spTgt/@spid', namespaces={
                    'p': 'http://schemas.openxmlformats.org/presentationml/2006/main'})) - ids:
                    effect.getparent().remove(effect)
            for build in list(timing.xpath('.//p:bldLst/*')):
                if build.get('spid') not in ids:
                    build.getparent().remove(build)
    editable = BUILD / 'editable.pptx'
    prs.save(editable)
    output = BUILD / FINAL.name
    with ZipFile(ARCHIVE / FINAL.name) as a, ZipFile(editable) as b, ZipFile(output, 'w', ZIP_DEFLATED) as z:
        for name in a.namelist():
            replace = bool((re.fullmatch(r'ppt/slides/slide\d+\.xml', name)
                            and name not in {f'ppt/slides/slide{i}.xml' for i in [1, 2, 4]})
                           or re.fullmatch(r'ppt/notesSlides/notesSlide\d+\.xml', name))
            z.writestr(name, b.read(name) if replace else a.read(name))
    (BUILD / 'edit-log.json').write_text(json.dumps({'removed_footers': removed, 'notes_cleaned': notes_changes},
                                                  ensure_ascii=False, indent=2), encoding='utf-8')
    return output


def render(output):
    import win32com.client
    app = win32com.client.Dispatch('PowerPoint.Application')
    deck = app.Presentations.Open(str(output), -1, 0, 0)
    overflow = []
    try:
        assert deck.Slides.Count == 14
        for i in range(1, 15):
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
    with pymupdf.open(output.with_suffix('.pdf')) as pdf:
        for i, page in enumerate(pdf, 1):
            page.get_pixmap(matrix=pymupdf.Matrix(1600 / page.rect.width, 1600 / page.rect.width),
                            alpha=False).save(BUILD / f'slide-{i:02}.png')
        with pymupdf.open() as pitch:
            pitch.insert_pdf(pdf, from_page=0, to_page=8)
            pitch.save(BUILD / 'Group11_eye_pitch.pdf')
    print('Rendered 14-slide deck; no text overflow. Files in ' + str(BUILD), flush=True)


if __name__ == '__main__':
    render(build())
