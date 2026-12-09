"""Build four Q&A appendix slides while preserving the original nine slides."""
from pathlib import Path
import json
import shutil
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.append_presentation_appendix_20261207 import (
    header, text, rect, table, read, sha, GREEN, INK, MUTED, PALE,
)
from pptx import Presentation
from PIL import Image
import pymupdf

BUILD = ROOT / '.build/presentation-qa-20261208'
REPORT = ROOT / 'docs/progress/2026-12-08/presentation-qa'
FINAL = ROOT / 'docs/presentation/Group11_eye_finalpresentation.pptx'
ARCHIVE = ROOT / 'archive/presentation_versions/2026-12-08'
BASE = ROOT / 'archive/presentation_versions/2026-12-07/pre-appendix/Group11_eye_finalpresentation.pptx'


def build():
    prs = Presentation(BASE)
    previous = Presentation(ARCHIVE / 'Group11_eye_finalpresentation_full_appendix.pptx')
    def notes(*indices):
        return '\n\n'.join(previous.slides[i-1].notes_slide.notes_text_frame.text for i in indices)
    release = read('data/prepared/expanded_20261113/release.json')['allocation']['counts']
    audit = read('runs/robust_certifiable_20261202/five-benchmark-audit.json')

    s = header(prs, 1, 'Data and evaluation sets',
        '24,491 retinal photographs; source glaucoma / referral labels retained.',
        'Sources: frozen expanded_20261113 release; reserved AIROGS test; robust screening audit.', notes(10,11))
    table(s, .67, 2.3, [3.88,1.74,2.0], [
        ['Data role', 'Images', 'Purpose'],
        ['Training', f"{release['train']:,}", 'Fit models'],
        ['Model validation', f"{release['val']:,}", 'Select models'],
        ['Rule development', f"{release['boundary']:,}", 'Develop policies'],
        ['Reserved + external tests', f"{release['test']+release['external_acrima']+release['external_hygd']:,}", 'Evaluate'],
    ], [.49]*5, 18, (1,))
    text(s, 8.64, 2.34, 4.02, .43, 'Across public datasets', 22, GREEN, True)
    text(s, 8.64, 3.01, 4.02, 1.52,
         'AIROGS, ODIR, LAG, KEH,\nChákṣu, GRAPE and others.\nKnown patients and image\nfamilies stay in one split.', 18, MUTED)
    rect(s, .67, 5.27, 5.84, 1.22, PALE, True)
    text(s, .88, 5.44, 5.42, .34, 'Retake test: 770 AIROGS images', 20, GREEN, True)
    text(s, .88, 5.97, 5.42, .3, '385 referable + 385 nonreferable; held out.', 16, MUTED)
    rect(s, 6.82, 5.27, 5.84, 1.22, PALE, True)
    text(s, 7.03, 5.44, 5.42, .34, 'Clean screening: 6,965 images', 20, GREEN, True)
    text(s, 7.03, 5.97, 5.42, .3, '17 sources; pools development and test roles.', 16, MUTED)

    s = header(prs, 2, 'How the three-stage workflow works',
        'Capture guidance, local screening, then a limited specialist queue.',
        'Sources: current workbench configuration; capture and task-value training records.', notes(12,13))
    for x, number, label, detail in [
        (.67,'01','Choose a retake', 'Locate the optic disc\nAssess focus and exposure\nPredict the next action\nCompare same-eye photos'),
        (4.82,'02','Screen offline', '320 px retinal input\nEfficientNet-B0 + ResNet-50\nBounded score correction\nLocal inference on a PC'),
        (8.97,'03','Prioritize review', 'Above 0.735 → positive screen\nRank borderline negatives\n10% image review budget\nExport image and record'),
    ]:
        rect(s,x,2.36,3.7,2.91,PALE,True)
        text(s,x+.2,2.58,3.3,.3,number,15,GREEN,True)
        text(s,x+.2,3.12,3.3,.43,label,22,INK,True)
        text(s,x+.2,3.83,3.3,1.34,detail,17,MUTED)
    text(s,.67,5.68,12,.43,'Research policy predicts how an action improves screening.',23,GREEN,True)
    text(s,.67,6.29,12,.41,
         'The demonstrated workbench predicts detail gain. Detailed training and model choices are in the notes.',16,MUTED)

    s = header(prs, 3, 'Core results at the same workload',
        'Retake and specialist-review policies were evaluated in separate experiments.',
        'Sources: reserved AIROGS replay and human-review-triage-summary.json; review counts are expected values.',notes(14,16))
    text(s,.67,2.21,5.84,.41,'462 simulated retakes per policy',22,GREEN,True)
    text(s,.67,2.81,5.84,.3,'770 reserved AIROGS images; sequential replay.',16,MUTED)
    table(s,.67,3.42,[3.52,1.16,1.16],[
        ['Policy','Errors','Misses'],
        ['Image detail first','144','127'],
        ['Screening benefit first','108','83'],
    ],[.5]*3,18,(2,))
    text(s,.67,5.22,5.84,.48,'25% fewer errors',30,GREEN,True)
    text(s,.67,5.98,5.84,.66,
         'Error difference −36; 95% CI [−53, −20].\nFalse positives increased from 17 to 25.',16,MUTED)
    text(s,6.82,2.21,5.84,.41,'697 specialist reviews (10%)',22,GREEN,True)
    text(s,6.82,2.81,5.84,.3,'6,965 clean images; borderline negatives first.',16,MUTED)
    table(s,6.82,3.42,[2.67,1.58,1.59],[
        ['Policy','Sensitivity','Specificity'],
        ['AI alone','84.8%','93.3%'],
        ['AI + review','92.5%','92.8%'],
    ],[.5]*3,17,(2,))
    text(s,6.82,5.22,5.84,.48,'About half as many misses',27,GREEN,True)
    text(s,6.82,5.98,5.84,.66,
         'Expected misses: 463 → 227.6.\nSimulated reader: 85% sensitivity / 95% specificity.',15,MUTED)

    s = header(prs, 4, 'Validation and the next test',
        'Robust screening improves retrospective results; real capture effects still need testing.',
        'Source: robust screening audit; errors use frozen τ = 0.735071; no retakes in this comparison.',notes(15,17))
    rows=[['Evaluation condition','Images','AUROC¹','Errors: B0 → ours']]
    for name,key,stratum in [('Clean pooled set','benchmark1_clean','ALL'),
                              ('CoFe optical degradation','benchmark2_cofe_6217','ALL_6217'),
                              ('ArcNet added haze','benchmark3_arcnet_6217','ALL_6217')]:
        def find(model):
            return next(r for r in audit[key]['records'] if r['model']==model and r['stratum']==stratum
                and r['thr_rule']=='thr_95' and (key!='benchmark1_clean' or r['scope']=='disease_evaluation'))
        b,r=find('global_b0'),find('robust_adaptive')
        rows.append([name,f"{r['images']:,}",f"{r['auc']:.4f}",f"{b['errors']:,} → {r['errors']:,}"])
    table(s,.67,2.3,[4.58,1.52,1.52,4.38],rows,[.51]*4,18,(1,))
    text(s,.67,4.59,12,.34,
         '¹ AUROC measures ranking of positive versus negative images; higher is better.',15,MUTED)
    rect(s,.67,5.23,5.84,1.32,PALE,True)
    text(s,.88,5.42,5.42,.36,'Real same-eye photos: 138 pairs',20,GREEN,True)
    text(s,.88,5.97,5.42,.59,
         'Consistency was mixed across HRF and Real Fundus.\nFull pair results are in the notes.',15,MUTED)
    rect(s,6.82,5.23,5.84,1.32,PALE,True)
    text(s,7.03,5.42,5.42,.36,'Next: prospective capture + reader study',19,GREEN,True)
    text(s,7.03,5.97,5.42,.59,
         'Record real actions, clinical labels and operator time.\nValidate at new sites and measure completed referrals.',15,MUTED)
    generated=BUILD/'generated.pptx'
    prs.save(generated)
    output=BUILD/FINAL.name
    with ZipFile(BASE) as original, ZipFile(generated) as new, ZipFile(output,'w',ZIP_DEFLATED) as out:
        allowed={'[Content_Types].xml','ppt/presentation.xml','ppt/_rels/presentation.xml.rels'}
        original_names=set(original.namelist())
        assert original_names.issubset(new.namelist())
        for name in original.namelist():
            out.writestr(name,new.read(name) if name in allowed else original.read(name))
        for name in new.namelist():
            if name not in original_names:
                out.writestr(name,new.read(name))
    return output


def export(path):
    import win32com.client
    app=win32com.client.Dispatch('PowerPoint.Application')
    deck=app.Presentations.Open(str(path),0,0,0)
    overflow=[]
    try:
        assert deck.Slides.Count==13
        deck.SaveAs(str(BUILD/'full-deck.pdf'),32)
        for i in range(10,14):
            slide=deck.Slides.Item(i)
            slide.Export(str(BUILD/f'slide-{i}.png'),'PNG',1600,900)
            for shape in slide.Shapes:
                cells=[shape] if shape.HasTextFrame and shape.TextFrame.HasText else []
                if shape.HasTable:
                    cells.extend(shape.Table.Cell(r,c).Shape for r in range(1,shape.Table.Rows.Count+1)
                                 for c in range(1,shape.Table.Columns.Count+1))
                for cell in cells:
                    frame=cell.TextFrame2
                    available=float(cell.Height-frame.MarginTop-frame.MarginBottom)
                    if float(frame.TextRange.BoundHeight)>available+2:
                        overflow.append(dict(slide=i,text=cell.TextFrame.TextRange.Text,
                                             required=float(frame.TextRange.BoundHeight),available=available))
    finally:
        deck.Close()
    return overflow


def main():
    for path in [BUILD,REPORT,ARCHIVE]:
        path.mkdir(parents=True,exist_ok=True)
    snapshot=ARCHIVE/'Group11_eye_finalpresentation_full_appendix.pptx'
    if not snapshot.exists():
        assert len(Presentation(FINAL).slides)==17
        shutil.copy2(FINAL,snapshot)
        shutil.copy2(FINAL.with_suffix('.pdf'),snapshot.with_suffix('.pdf'))
    manifest={'date':'2026-12-08','reason':'Preserve the full eight-slide appendix before condensing it for Q&A',
              'files':[{ 'path':p.name,'sha256':sha(p)} for p in [snapshot,snapshot.with_suffix('.pdf')]]}
    (ARCHIVE/'archive-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    output=build()
    overflow=export(output)
    old_pdf=pymupdf.open(BASE.with_suffix('.pdf'))
    new_pdf=pymupdf.open(BUILD/'full-deck.pdf')
    identical=[old_pdf[i].get_pixmap().samples==new_pdf[i].get_pixmap().samples for i in range(9)]
    assert all(identical)
    with ZipFile(BASE) as old,ZipFile(output) as new:
        changed=[n for n in old.namelist() if old.read(n)!=new.read(n)]
    assert set(changed)=={'[Content_Types].xml','ppt/presentation.xml','ppt/_rels/presentation.xml.rels'}
    verification=dict(original_slides=9,appendix_slides=4,total_slides=13,text_overflow=overflow,
        original_parts_preserved=True,original_pdf_pages_pixel_identical=identical,
        previous_pptx_sha256=sha(snapshot),output_pptx_sha256=sha(output),output_pdf_sha256=sha(BUILD/'full-deck.pdf'))
    (BUILD/'verification.json').write_text(json.dumps(verification,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(verification,indent=2))
    assert not overflow,'Fix layout before delivery'
    contact=Image.new('RGB',(1600,900),'white')
    for i in range(4):
        contact.paste(Image.open(BUILD/f'slide-{i+10}.png').resize((800,450)),((i%2)*800,(i//2)*450))
    contact.save(BUILD/'appendix-contact-sheet.png')


if __name__=='__main__':
    main()
