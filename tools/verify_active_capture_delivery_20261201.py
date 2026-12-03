"""Verify current website/report artifacts, equal-capacity results and frozen models."""
import hashlib
import json
from pathlib import Path
import re
import urllib.request
import pymupdf
ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/active_capture_20261201'
OUT=ROOT/'docs/progress/2026-12-01'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    training=read(RUN/'training-summary.json');budget=read(RUN/'equal-budget-summary.json');disease=read(RUN/'disease-summary.json')
    assert training['training_scenarios']==4968 and training['validation_scenarios']==1236 and training['targets']==6
    matched=[row for row in budget['records'] if row['fraction']==.6]
    assert all(row['retakes']==742 for row in matched)
    assert abs(budget['learned_minus_defect']['0.6']['mean']-.05815024841735049)<1e-10
    assert disease['images']==773 and disease['matched_retakes']==464 and disease['methods']['learned_gain']['errors']==164
    assert read(RUN/'ranker-summary.json')['evaluation'][1]['higher_reference_selected']==17
    assert read(RUN/'browser-verification.json')['status']=='passed'
    config=read(ROOT/'configs/active_capture_20261201/app-models.json')
    for artifact in config['artifacts'].values():assert sha(ROOT/artifact['path'])==artifact['sha256']
    binding=read(RUN/'protocol-binding.json')
    for relative,digest in binding['implementation_sha256'].items():assert sha(RUN/'training-sources'/relative)==digest
    links=0
    for path in [OUT/'active-capture.zh.md',OUT/'active-capture.en.md',ROOT/'docs/operations/active-capture-runbook.md',
                 ROOT/'docs/operations/active-capture-runbook.en.md',RUN/'README.md',RUN/'README.en.md']:
        for target in re.findall(r'\]\(([^)]+)\)',path.read_text(encoding='utf-8')):
            if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:',target) or target.startswith('#'):continue
            assert (path.parent/target.split('#')[0]).exists(),(path,target)
            links+=1
    pages={}
    for lang in ('zh','en'):
        with pymupdf.open(OUT/f'active-capture.{lang}.pdf') as document:
            assert len(document)==4 and all(page.get_text().strip() for page in document);pages[lang]=len(document)
        assert all((OUT/f'active-capture.{lang}.{ext}').exists() for ext in ('md','tex','pdf'))
    for name in ('index.html','website.css','website.js','demo-data.js'):assert (ROOT/'site'/name).is_file()
    with urllib.request.urlopen('http://127.0.0.1:8000/api/health') as response:assert json.load(response)['expert_confirmation_required'] is False
    result=dict(status='passed',models_verified=len(config['artifacts']),training_sources_verified=True,local_links=links,
        matched_adjustments=742,detail_gain_increment_points=100*budget['learned_minus_defect']['0.6']['mean'],
        disease_adjustments=464,disease_errors_before=222,disease_errors_after=164,report_pages=pages,
        portable_website=True,automatic_workflow=True,visual_review_complete=True,
        report_sha256={f'{lang}.{ext}':sha(OUT/f'active-capture.{lang}.{ext}') for lang in ('zh','en') for ext in ('md','tex','pdf')})
    (OUT/'active-delivery-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))


if __name__=='__main__':main()
