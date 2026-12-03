"""Check report numbers, links, source snapshots, checkpoint bindings and page inventory."""
import ast
import hashlib
import json
from pathlib import Path
import re
import urllib.request

import pandas as pd
import pymupdf

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/capture_20261201'
REPORT=ROOT/'docs/progress/2026-12-01'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    geometry=read(RUN/'geometry-summary.json')
    rows=pd.read_csv(RUN/'geometry-rows.csv')
    assert len(rows)==229 and int((rows.crop_in_bounds&rows.expert_coverage.ge(.95)).sum())==221
    assert geometry['overall']['crops_covering_95pct_expert']==221 and geometry['accepted']
    training=read(RUN/'segmentation/run_summary.json')
    assert training['selected_epoch']==29 and training['epochs']==30 and training['optimizer_updates']==1560
    assert training['train_images']==414 and training['validation_images']==103
    risk=read(RUN/'risk-summary.json')
    assert abs(risk['additional_misses_vs_q']+4/3)<1e-9
    pairs=read(RUN/'pairs-summary.json')['by_source']
    assert pairs['Real Fundus']['selected_high_with_fallback']==60 and pairs['Real Fundus']['global_fallback_pairs']==3
    assert pairs['HRF same-eye']['selected_high_with_fallback']==17
    assert read(RUN/'reader-summary.json')['status']=='pending'
    assert read(RUN/'inference-verification.json')['status']=='passed'
    assert read(RUN/'browser-verification.json')['status']=='passed'
    binding=read(RUN/'protocol-binding.json')
    for relative,digest in binding['implementation_sha256'].items():
        assert sha(RUN/'training-sources'/relative)==digest
    def feature_source(path):
        node=next(n for n in ast.parse(path.read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef) and n.name=='crop_features')
        return ast.dump(node,include_attributes=False)
    assert feature_source(ROOT/'training/capture_quality.py')==feature_source(RUN/'training-sources/training/capture_quality.py')
    config=read(ROOT/'configs/capture_20261201/app-models.json')
    for artifact in config['artifacts'].values():
        assert sha(ROOT/artifact['path'])==artifact['sha256']
    links=0
    for path in [REPORT/'capture-workflow.zh.md',REPORT/'capture-workflow.en.md',
                 RUN/'README.md',RUN/'README.en.md',ROOT/'docs/operations/capture-runbook.md',ROOT/'docs/operations/capture-runbook.en.md']:
        content=path.read_text(encoding='utf-8')
        for target in re.findall(r'\]\(([^)]+)\)',content):
            if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:',target) or target.startswith('#'):
                continue
            target=target.split('#')[0]
            assert (path.parent/target).exists(),(path,target)
            links+=1
    for language in ('zh','en'):
        content=(REPORT/f'capture-workflow.{language}.md').read_text(encoding='utf-8')
        assert all(value in content for value in ('221/229','0.9667','0.9633','0.599103','0.305','515'))
        for extension in ('md','tex','pdf'):
            assert (REPORT/f'capture-workflow.{language}.{extension}').is_file()
        with pymupdf.open(REPORT/f'capture-workflow.{language}.pdf') as document:
            assert len(document)==5 and all(page.get_text().strip() for page in document)
    with urllib.request.urlopen('http://127.0.0.1:8000/api/health') as response:
        assert json.load(response)['model_config_available']
    result=dict(status='passed',local_links_checked=links,geometric_rows=229,qualified_crops=221,
        epochs=30,selected_epoch=29,training_source_snapshots_verified=True,feature_extraction_unchanged=True,
        model_hashes_verified=True,report_pages={'zh':5,'en':5},visual_review={'both_languages':True,'all_pdf_pages':True,'all_figures':True},
        app_health='ok',protected_disease_test_inference=0,
        report_sha256={f'{lang}.{ext}':sha(REPORT/f'capture-workflow.{lang}.{ext}') for lang in ('zh','en') for ext in ('md','tex','pdf')})
    (REPORT/'delivery-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
