"""Reduce pitch density while retaining the script, evidence and demo."""
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.integrate_presentation_v2_20261208 import edit, shape, embed_fonts, sha_bytes
from tools.append_presentation_appendix_20261207 import text, rect, table, GREEN, INK, MUTED, PALE, LINE, sha
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from lxml import etree
from PIL import Image, ImageDraw
import pymupdf

BUILD = ROOT / '.build/presentation-layout-20261208'
REPORT = ROOT / 'docs/progress/2026-12-08/presentation-layout'
ARCHIVE = ROOT / 'archive/presentation_versions/2026-12-08/pre-layout-review'
FINAL = ROOT / 'docs/presentation/Group11_eye_finalpresentation.pptx'
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'


def remove(slide, *ids):
    for sid in ids:
        sh=shape(slide,sid)
        sh._element.getparent().remove(sh._element)
    timing=slide._element.find(f'{{{P}}}timing')
    if timing is None:
        return
    # Keep the existing click groups, removing only effects for discarded shapes.
    for effect in list(timing.xpath('.//p:par[p:cTn/@presetClass]')):
        if set(effect.xpath('.//p:spTgt/@spid',namespaces={'p':P})) & {str(i) for i in ids}:
            effect.getparent().remove(effect)


def style(sh, bold_first=True, size=19, second=18):
    for i,p in enumerate(sh.text_frame.paragraphs):
        p.space_after=Pt(5)
        for r in p.runs:
            r.font.size=Pt(size if i==0 else second)
            r.font.bold=bold_first and i==0


def clear(slide):
    for sh in list(slide.shapes):
        sh._element.getparent().remove(sh._element)


def appendix_header(slide, number, title, subtitle, source):
    clear(slide)
    text(slide,.67,.32,11.3,.25,f'APPENDIX A{number:02}',11,GREEN,True)
    text(slide,.67,.77,12,.63,title,31,INK,True)
    text(slide,.67,1.48,12,.52,subtitle,17,MUTED)
    rect(slide,.67,7.01,12,.012,LINE)
    text(slide,.67,7.13,11.3,.24,source,10,MUTED)
    text(slide,12.08,7.12,.58,.25,str(9+number),11,GREEN,True)


def main_pages(prs):
    for sh in prs.slides[1].shapes:
        if sh.has_table:
            for row,value in [(1,'Retakes by screening benefit'),(2,'Review likely missed cases first')]:
                cell=sh.table.cell(row,1)
                cell.text=value
                for para in cell.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.name='Arial';run.font.size=Pt(18);run.font.bold=True
                        run.font.color.rgb=RGBColor.from_string(GREEN)
    s=prs.slides[2]
    remove(s,34,40,45,51,56,62,63)
    for x,number,name,input_id,model_id,output_id,arrows in [
        (.67,32,33,35,37,39,(36,38)),(4.85,43,44,46,48,50,(47,49)),
        (9.04,54,55,57,59,61,(58,60)),
    ]:
        edit(s,name,size=22)
        edit(s,input_id,x=x,y=2.68,w=3.72,h=.59,size=19)
        edit(s,model_id,x=x,y=3.58,w=3.72,h=.97)
        edit(s,output_id,x=x,y=4.87,w=3.72,h=.86)
        edit(s,arrows[0],x=x+1.75,y=3.32)
        edit(s,arrows[1],x=x+1.75,y=4.61)
    edit(s,35,'Current retinal photo',19)
    style(edit(s,37,'Gradient-boosted trees\nLocal optic-disc features'),True,20,18)
    style(edit(s,39,'Refocus, exposure\nor framing'),False,20,20)
    edit(s,46,'Selected photo · 320 px',19)
    style(edit(s,48,'EfficientNet-B0 + ResNet-50\nBaseline + bounded correction'),True,18,18)
    style(edit(s,50,'Screening score\n+ fixed referral cutoff'),False,20,20)
    edit(s,57,'Screening scores',19)
    style(edit(s,59,'Borderline negatives first\nClosest to the referral cutoff'),True,19,18)
    style(edit(s,61,'Ranked review queue\n10% image budget'),True,20,20)
    for sid in [37,39,48,50,59,61]:
        sh=shape(s,sid)
        sh.text_frame.margin_left=sh.text_frame.margin_right=Pt(8)
        for para in sh.text_frame.paragraphs:para.alignment=PP_ALIGN.CENTER
    edit(s,41,x=3.76,w=.92)
    edit(s,52,x=8.05,w=.80)
    edit(s,64,x=.67,y=6.12,w=12,h=.76)
    edit(s,65,'TRAINING',14,x=.86,y=6.34,w=1.45,h=.3)
    edit(s,66,'15,480 photos · 14 datasets',20,x=2.4,y=6.31,w=5.4,h=.4)
    edit(s,67,'767 action-policy images',18,x=8.12,y=6.33,w=4.3,h=.38)
    edit(s,68,'Workbench: detail gain. Research retake policy: screening benefit. Architecture and training details: A02.',
         14,x=.67,y=7.05,w=12,h=.33)

    s=prs.slides[4]
    remove(s,75,78)
    edit(s,30,'770 reserved AIROGS images · Equal simulated retake budgets',19)
    for sid in [32,34,36,38,40,42,43,44,45,46,47]:
        edit(s,sid,size=16,h=.35)
    edit(s,41,'Total errors',16,w=1.5,h=.35)
    edit(s,48,'Average simulated retakes per image',17,y=6.22,h=.36)
    edit(s,50,'462 retakes',17,x=3.43,w=1.6,h=.37)
    edit(s,52,'Undegraded reference: 72',14,w=4.0)
    edit(s,53,'216 with no retake',16,w=2.6,h=.38)
    edit(s,61,'144',28,h=.46)
    edit(s,71,'108',28,h=.46)
    edit(s,63,size=17,w=2.95,h=.36)
    edit(s,74,size=17,w=2.95,h=.36)
    edit(s,72,size=20,w=1.07,h=.44)
    edit(s,77,'Missed cases\n127 → 83\n385 referable images\nFalse alarms: 17 → 25',17,h=2.25)
    for r in shape(s,77).text_frame.paragraphs[1].runs:
        r.font.size=Pt(36);r.font.bold=True
    for para in list(shape(s,77).text_frame.paragraphs)[2:]:
        for r in para.runs:r.font.size=Pt(16);r.font.bold=False
    edit(s,79,'770 reserved AIROGS images (385 referable / 385 nonreferable); simulated retakes. Full statistics: A03.',
         14,y=6.95,h=.35)

    s=prs.slides[5]
    remove(s,38,39,40,41,42,52,56,60,61,62,63,64,68)
    edit(s,32,'Screening offline',22)
    edit(s,33,'0.10 s',54,y=2.24,h=.94)
    edit(s,34,'per image on the tested CPU',20,y=3.13,h=.46)
    edit(s,35,'0.949 → 0.961',38,y=3.88,h=.78)
    edit(s,36,'AUROC · B0 → final model',20,y=4.67,h=.45)
    edit(s,37,'Fewer misses with simulated haze',19,y=5.43,h=.42)
    edit(s,43,'276',30,x=.67,y=5.97,w=1.0,h=.54)
    text(s,1.89,6.06,4.2,.4,'fewer than B0 · 6,217 images',17,MUTED)
    edit(s,44,y=1.59,h=4.99)
    edit(s,47,'Review 10% of images',22,x=7.4,w=5.0)
    edit(s,48,'84.8% → 92.5%',40,y=2.54,h=.77)
    edit(s,49,'Sensitivity with simulated specialist review',18,y=3.32,h=.47,w=5.58)
    edit(s,50,'Review rule',17,y=3.98,h=.4,w=2.47)
    edit(s,51,'Misses per 100\nreferable images',16,x=9.44,y=3.88,w=2.93,h=.60)
    shape(s,51).text_frame.word_wrap=True
    for label,bar,value,y,n in [(53,54,55,4.52,15.2),(57,58,59,5.08,15.1),(65,66,67,5.64,7.5)]:
        edit(s,label,size=18,y=y,w=2.48,h=.45)
        edit(s,bar,x=9.44,y=y+.09,w=1.82*n/15.2,h=.27)
        edit(s,value,size=20,x=11.45,y=y,w=.86,h=.45)
    edit(s,65,'Borderline negatives',17,w=2.56)
    edit(s,69,'About half as many misses; specificity 93.3% → 92.8%.',
         15,x=6.79,y=6.18,w=5.57,h=.33)
    edit(s,70,'Clean evaluation: 6,965 images / 17 sources; development + test pooled. 697 simulated reviews; reader sensitivity 85%, specificity 95%.',
         14,x=.67,y=6.93,w=12,h=.48)

    s=prs.slides[6]
    edit(s,7,'Proposed clinical partners:\nAravind Eye Care System\nCURE Glaucoma Foundation',20,y=3.43,h=1.52)
    style(shape(s,7),False,20,20)
    edit(s,11,'Coordinate clinics,\npurchasing and distribution\nthrough health departments.',20,y=3.43,h=1.52)
    style(shape(s,11),False,20,20)
    edit(s,14,'Validate new populations\nand cameras; retrain locally\nbefore wider rollout.',20,y=3.43,h=1.52)
    style(shape(s,14),False,20,20)
    edit(s,15,h=1.10)
    edit(s,17,'Existing fundus camera + PC.\nOffline inference.',20,x=3.6,y=5.81,w=5.05,h=.9)
    style(shape(s,17),False,20,20)

    s=prs.slides[7]
    clear(s)
    text(s,.67,.51,12,.69,'A two-year plan with $500,000',32,INK,True)
    for y,title,body in [(1.78,'Year 1 · Set up a 3–4-clinic study','Approvals, training and cameras.\nRun alongside routine care.'),
                         (4.0,'Year 2 · Retrain and validate','Compare retakes and specialist review.\nMeasure completed exams and costs.')]:
        rect(s,.67,y,5.8,1.83,PALE,True)
        text(s,.92,y+.24,5.3,.43,title,21,GREEN,True)
        text(s,.92,y+.87,5.3,.8,body,20,MUTED)
    text(s,6.91,1.78,5.76,.38,'Planning allocation · USD',21,GREEN,True)
    table(s,6.91,2.45,[4.47,1.29],[
        ['Category','Budget'],['Engineering + clinical study','$290k'],
        ['Cameras + staff training','$68k'],['Regulatory planning','$62k'],
        ['Travel + reserve','$80k'],['Total','$500k'],
    ],[.57]*6,19,(5,))
    text(s,6.91,6.1,5.76,.38,'Full itemized estimates: appendix A05',16,MUTED)
    text(s,.67,6.92,12,.36,'Long-term: annual clinic subscription through health systems.',20,GREEN,True)

    s=prs.slides[8]
    clear(s)
    text(s,.67,.51,12,.69,'Conclusion',32,INK,True)
    text(s,.67,1.39,12,.66,'Fewer misses with limited retakes and specialist time',25,GREEN,True)
    rect(s,.67,2.37,5.38,3.86,PALE,True)
    text(s,.92,2.66,4.88,.35,'RESEARCH QUESTION',15,GREEN,True)
    text(s,.92,3.18,4.88,1.2,'Can we reduce misses with limited retakes and specialist review?',22,INK,True)
    text(s,.92,4.58,4.88,.35,'INNOVATION',15,GREEN,True)
    text(s,.92,5.05,4.88,1.0,'Choose retakes for screening benefit.\nPrioritize likely misses for review.',20,INK)
    for y,metric,caption in [(2.37,'25% fewer errors','At the same 462 simulated retakes'),
                             (4.41,'84.8% → 92.5%','Sensitivity with 10% simulated review')]:
        rect(s,6.43,y,6.24,1.82,PALE,True)
        text(s,6.69,y+.28,5.71,.57,metric,32,GREEN,True)
        text(s,6.69,y+1.01,5.71,.46,caption,20,MUTED)
    text(s,.67,6.93,9.7,.35,'Separate experiments: 770 AIROGS images; 6,965 pooled clean images.',14,MUTED)
    text(s,10.55,6.86,2.12,.5,'Thank you!',23,GREEN,True)


def appendix_pages(prs):
    s=prs.slides[10]
    sh=next(sh for sh in s.shapes if sh.has_text_frame and sh.text.startswith('28 local features'))
    sh.text_frame.text='28 local features + B0 score + image embedding\n1,280 embedding features → 32 with training PCA\n3 actions × 3 seeds; 9 selected heads\nPredict lower squared screening-score error'
    style(sh,False,17,17)
    for para in sh.text_frame.paragraphs:
        for run in para.runs:run.font.name='Arial';run.font.color.rgb=RGBColor.from_string(MUTED)
    sh=next(sh for sh in s.shapes if sh.has_text_frame and sh.text.startswith('54 candidate heads'))
    sh.text_frame.text='767 images · 24,544 states · 54 candidate heads'
    style(sh,True,16,16)
    for para in sh.text_frame.paragraphs:
        for run in para.runs:run.font.name='Arial';run.font.color.rgb=RGBColor.from_string(GREEN)

    s=prs.slides[11]
    appendix_header(s,3,'Results and review-rule comparisons',
        'Complete statistics behind the two main results; experiments are separate.',
        'Sources: reserved AIROGS replay; robust screening human-review-triage-summary.json.')
    text(s,.67,2.24,5.8,.4,'462 simulated retakes per policy',21,GREEN,True)
    text(s,.67,2.79,5.8,.33,'770 reserved AIROGS images',17,MUTED)
    table(s,.67,3.32,[3.16,1.34,1.34],[['Policy','Errors','Misses'],
        ['Image detail first','144','127'],['Screening benefit first','108','83']], [.48]*3,17,(2,))
    text(s,.67,5.09,5.8,.51,'36 fewer errors · 25% reduction',24,GREEN,True)
    text(s,.67,5.82,5.8,.96,'Paired 95% CI: 20–53 fewer errors.\nFalse positives: 17 → 25.\nOne-retake limit: 152 → 136 errors.',16,MUTED)
    text(s,6.82,2.24,5.84,.4,'697 simulated reviews (10%)',21,GREEN,True)
    text(s,6.82,2.79,5.84,.33,'6,965 pooled clean images; reader 85% / 95%',16,MUTED)
    table(s,6.82,3.32,[2.74,1.55,1.55],[['Review rule','Sensitivity','Specificity'],
        ['AI only','84.8%','93.3%'],['Random','84.9%','93.5%'],
        ['Two-sided uncertainty','88.0%','95.8%'],['Borderline negatives','92.5%','92.8%']], [.48]*5,16,(4,))
    text(s,6.82,6.05,5.84,.64,'Expected misses: 463 → 227.6.\nRetake cutoff 0.599103; review cutoff 0.735071.',15,MUTED)

    s=prs.slides[12]
    for sh in list(s.shapes):
        if sh.has_table:
            sh._element.getparent().remove(sh._element)
    table(s,.67,2.3,[4.10,1.19,1.50,2.96,2.25],[
        ['Evaluation condition','Images','AUROC¹','Errors: B0 → ours','Fewer misses'],
        ['Clean pooled set','6,965','0.9614','874 → 725','59'],
        ['CoFe optical degradation','6,217','0.8675','1,412 → 1,260','161'],
        ['ArcNet added haze','6,217','0.8208','1,848 → 1,634','276'],
    ],[.51]*4,16,(1,))

    budget=prs.slides.add_slide(prs.slides[2].slide_layout)
    appendix_header(budget,5,'Detailed budget for the two-year pilot',
        'Itemized planning estimates; grouped into four spending categories on slide 8.',
        'Source: team planning allocation; regulatory lines are allowances, rather than verified official fees.')
    table(budget,.67,2.25,[3.52,1.22,7.26],[
        ['Allocation','USD','Basis'],['Two part-time engineers','$150k','Engineering and software maintenance'],
        ['Study operations + readers','$140k','Study coordination, data management and specialist reading'],
        ['Cameras where needed','$48k','Four sites × $12,000; use existing cameras where available'],
        ['Regulatory advice + submissions','$40k','Advice and preparation for the applicable regulatory pathway'],
        ['Travel','$30k','Site visits and implementation support'],
        ['Registration + compliance','$22k','Two-year planning allowance'],
        ['Technician training','$20k','Four sites × $5,000'],['Reserve','$50k','Additional study and implementation costs'],
        ['Total','$500k','Two years'],
    ],[.43]*10,16,(9,))
    text(budget,.67,6.73,12,.25,'Slide 8 groups: $290k people + study; $68k cameras + training; $62k regulatory planning; $80k travel + reserve.',13,MUTED)
    budget.notes_slide.notes_text_frame.text=prs.slides[7].notes_slide.notes_text_frame.text


def build():
    prs=Presentation(ARCHIVE/FINAL.name)
    main_pages(prs);appendix_pages(prs)
    for i in [3,5,6]:
        slide=prs.slides[i-1]
        for tag in ['timing','bldLst']:
            element=slide._element.find(f'{{{P}}}{tag}')
            if element is not None:slide._element.remove(element)
    out=BUILD/'layout-editable.pptx';prs.save(out)
    merged=BUILD/'layout-source.pptx'
    with ZipFile(ARCHIVE/FINAL.name) as old,ZipFile(out) as new,ZipFile(merged,'w',ZIP_DEFLATED) as target:
        for name in new.namelist():
            data=new.read(name)
            if name in old.namelist() and (name.startswith('ppt/media/') or
                name in {f'ppt/notesSlides/notesSlide{i}.xml' for i in range(1,10)} or
                name in {f'ppt/slides/slide{i}.xml' for i in [1,4,10]}):
                data=old.read(name)
            # Re-embed the final font package after native PowerPoint save.
            if name.startswith('ppt/fonts/'):
                continue
            if name=='ppt/presentation.xml':
                tree=etree.fromstring(data)
                for element in tree.findall(f'{{{P}}}embeddedFontLst'):
                    tree.remove(element)
                data=etree.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
            if name=='ppt/_rels/presentation.xml.rels':
                tree=etree.fromstring(data)
                for element in list(tree):
                    if element.get('Type','').endswith('/font'):tree.remove(element)
                data=etree.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
            if name=='[Content_Types].xml':
                tree=etree.fromstring(data)
                for element in list(tree):
                    if element.get('Extension')=='fntdata' or element.get('PartName','').startswith('/ppt/fonts/'):
                        tree.remove(element)
                data=etree.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
            target.writestr(name,data)
    return merged


def export(path):
    import win32com.client
    app=win32com.client.Dispatch('PowerPoint.Application')
    deck=app.Presentations.Open(str(path),0,0,0)
    overflow=[]
    try:
        deck.SlideShowSettings.RangeType=2
        deck.SlideShowSettings.StartingSlide=1;deck.SlideShowSettings.EndingSlide=9
        groups={3:[[41,42,43,44,46,47,48,49,50],[52,53,54,55,57,58,59,60,61,64,65,66,67,68]],
                5:[[64,65,66,67,68,69,70,71,72,73,74,76,77]],
                6:[[44,45,46,47,48,49,50,51,53,54,55,57,58,59,65,66,67,69]]}
        for number,click_groups in groups.items():
            slide=deck.Slides.Item(number)
            shapes={s.Id:s for s in slide.Shapes}
            for group in click_groups:
                for j,sid in enumerate(group):
                    effect=slide.TimeLine.MainSequence.AddEffect(shapes[sid],10,0,1 if j==0 else 2)
                    effect.Timing.Duration=.35
        deck.SaveAs(str(BUILD/FINAL.name),24,-1)
        for i in range(1,15):
            s=deck.Slides.Item(i)
            for sh in s.Shapes:
                cells=[sh] if sh.HasTextFrame and sh.TextFrame.HasText else []
                if sh.HasTable:
                    cells += [sh.Table.Cell(r,c).Shape for r in range(1,sh.Table.Rows.Count+1)
                              for c in range(1,sh.Table.Columns.Count+1)]
                for cell in cells:
                    f=cell.TextFrame2;available=float(cell.Height-f.MarginTop-f.MarginBottom)
                    if float(f.TextRange.BoundHeight)>available+2:
                        overflow.append({'slide':i,'text':cell.TextFrame.TextRange.Text,
                                         'required':float(f.TextRange.BoundHeight),'available':available})
                    width=float(cell.Width-f.MarginLeft-f.MarginRight)
                    if float(f.TextRange.BoundWidth)>width+2:
                        overflow.append({'slide':i,'text':cell.TextFrame.TextRange.Text,
                                         'required_width':float(f.TextRange.BoundWidth),'available_width':width})
    finally:
        deck.Close()
    embed_fonts(BUILD/FINAL.name)
    print('OVERFLOW',json.dumps(overflow,ensure_ascii=False,indent=2))
    (BUILD/'overflow.json').write_text(json.dumps(overflow,ensure_ascii=False,indent=2),encoding='utf-8')
    return overflow


def verify():
    old=Presentation(ARCHIVE/FINAL.name);new=Presentation(BUILD/FINAL.name)
    pdf=pymupdf.open(BUILD/FINAL.with_suffix('.pdf').name)
    assert len(new.slides)==len(pdf)==14
    assert all(old.slides[i].notes_slide.notes_text_frame.text==new.slides[i].notes_slide.notes_text_frame.text for i in range(9))
    timing={}
    for i in [3,4,5,6]:
        t=new.slides[i-1]._element.find(f'{{{P}}}timing')
        assert set(t.xpath('.//p:spTgt/@spid'))<={str(s.shape_id) for s in new.slides[i-1].shapes}
        a=old.slides[i-1]._element.find(f'{{{P}}}timing')
        timing[str(i)]={'target_ids_valid':True,'timing_identical':etree.tostring(a)==etree.tostring(t)}
    assert timing['4']['timing_identical']
    capture=json.loads((ROOT/'runs/task_capture_test_20261201/evaluation-summary.json').read_text())
    for method,first_id in [('detail_value',55),('screening_value',65)]:
        values=[(0,capture['first_capture']['errors'])]+[(r['budget_per_image'],r['errors'])
            for r in capture['records'] if r['method']==method and r['sequential']]
        for k,(budget,errors) in enumerate(values):
            marker=shape(new.slides[4],first_id+k)
            x=(marker.left+marker.width/2)/914400;y=(marker.top+marker.height/2)/914400
            assert abs(x-(1.48+7.98*budget/1.8))<.015
            assert abs(y-(5.8-3.21*errors/200))<.015
    audit=json.loads((ROOT/'runs/robust_certifiable_20261202/five-benchmark-audit.json').read_text())
    for key,stratum,expected in [('benchmark1_clean','ALL',59),('benchmark2_cofe_6217','ALL_6217',161),
                                 ('benchmark3_arcnet_6217','ALL_6217',276)]:
        records=[r for r in audit[key]['records'] if r['stratum']==stratum and r['thr_rule']=='thr_95'
                 and (key!='benchmark1_clean' or r['scope']=='disease_evaluation')]
        b=next(r for r in records if r['model']=='global_b0')
        r=next(r for r in records if r['model']=='robust_adaptive')
        assert b['fn']-r['fn']==expected
    assert 290+68+62+80==500
    with ZipFile(ARCHIVE/FINAL.name) as a,ZipFile(BUILD/FINAL.name) as b:
        before={sha_bytes(a.read(n)) for n in a.namelist() if n.startswith('ppt/media/')}
        after={sha_bytes(b.read(n)) for n in b.namelist() if n.startswith('ppt/media/')}
        assert before<=after
        assert len([n for n in b.namelist() if n.startswith('ppt/fonts/')])==4
    for i,page in enumerate(pdf,1):
        page.get_pixmap(matrix=pymupdf.Matrix(1600/page.rect.width,1600/page.rect.width),alpha=False).save(BUILD/f'slide-{i:02}.png')
    with pymupdf.open() as pitch:
        pitch.insert_pdf(pdf,from_page=0,to_page=8);pitch.save(BUILD/'Group11_eye_pitch.pdf')
    for ids,name in [(range(1,7),'main-slides-1'),(range(7,10),'main-slides-2'),(range(10,15),'appendix-slides')]:
        sheet=Image.new('RGB',(1600,((len(ids)+1)//2)*475),'white');draw=ImageDraw.Draw(sheet)
        for k,i in enumerate(ids):
            x=k%2*800;y=k//2*475
            sheet.paste(Image.open(BUILD/f'slide-{i:02}.png').resize((800,450)),(x,y))
            draw.text((x+10,y+452),f'Slide {i}',fill='black')
        sheet.save(REPORT/f'{name}.png')
    def word_count(slide):
        value=' '.join(sh.text for sh in slide.shapes if sh.has_text_frame)
        value+=' '.join(c.text for sh in slide.shapes if sh.has_table for row in sh.table.rows for c in row.cells)
        return len(value.split())
    density={str(i):{'before':word_count(old.slides[i-1]),'after':word_count(new.slides[i-1])} for i in [3,5,6,7,8,9]}
    result={'pitch_slides':9,'appendix_slides':5,'pdf_pages':14,'main_notes_unchanged':True,
            'media_preserved':True,'animations':timing,'visible_word_counts':density,
            'text_overflow':json.loads((BUILD/'overflow.json').read_text()),
            'retake_curve_and_degradation_results_match_source':True,
            'pptx_sha256':sha(BUILD/FINAL.name),'pdf_sha256':sha(BUILD/FINAL.with_suffix('.pdf').name)}
    (REPORT/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))


def main():
    for d in [BUILD,REPORT,ARCHIVE]:d.mkdir(parents=True,exist_ok=True)
    for p in [FINAL,FINAL.with_suffix('.pdf'),FINAL.with_name('Group11_eye_pitch.pdf')]:
        if p.exists() and not (ARCHIVE/p.name).exists():shutil.copy2(p,ARCHIVE/p.name)
    (ARCHIVE/'archive-manifest.json').write_text(json.dumps({'reason':'Preserve the first integrated v2 before reducing visual density',
        'files':[{'path':p.name,'sha256':sha(p)} for p in ARCHIVE.glob('*') if p.suffix in {'.pdf','.pptx'}]},indent=2)+'\n',encoding='utf-8')
    path=build();overflow=export(path)
    assert not overflow,'Resolve layout overflow before delivery'
    verify()


if __name__=='__main__':
    main()
