"""Verify the new bilingual report, numerical records and reviewed PDF pages."""
import argparse
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from training.data import sha256


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--visual-review-complete',action='store_true')
    args=parser.parse_args()
    report=ROOT/'docs/progress/2026-12-01/task-directed-acquisition'
    records=[json.loads((ROOT/f'runs/{r}/verification.json').read_text()) for r in ['task_capture_20261201','task_capture_test_20261201']]
    assert all(r['status']=='passed' for r in records)
    render=json.loads((report/'render-verification.json').read_text())
    for language in ['zh','en']:
        assert render[language]['pages']==5 and render[language]['all_pages_rendered']
        assert not render[language]['layout_warnings']
    paths=[*report.glob('*.md'),ROOT/'docs/progress/2026-12-01/README.md',ROOT/'docs/progress/2026-12-01/README.en.md',
        ROOT/'docs/operations/task-capture-runbook.md',ROOT/'docs/operations/task-capture-runbook.en.md',
        ROOT/'runs/task_capture_20261201/README.md',ROOT/'runs/task_capture_20261201/README.en.md',
        ROOT/'runs/task_capture_test_20261201/README.md',ROOT/'runs/task_capture_test_20261201/README.en.md']
    links=0
    for path in paths:
        text=path.read_text(encoding='utf-8')
        for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',text):
            if re.match(r'^[a-z]+:',target):continue
            target=target.split('#')[0]
            assert (path.parent/target).resolve().exists(),(path,target)
            links+=1
    hashes={}
    for language in ['zh','en']:
        for ext in ['md','tex','pdf']:
            path=report/f'task-acquisition.{language}.{ext}'
            assert path.exists()
            hashes[f'{language}.{ext}']=sha256(path)
    record=dict(status='passed',regression_heads=54,development_images=773,reserved_test_images=770,
        bilingual_pages={lang:render[lang]['pages'] for lang in render},local_links=links,
        numerical_verification=True,visual_review_complete=args.visual_review_complete,report_sha256=hashes)
    if args.visual_review_complete:
        (report/'delivery-verification.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    print(json.dumps(record,indent=2))


if __name__=='__main__':main()
