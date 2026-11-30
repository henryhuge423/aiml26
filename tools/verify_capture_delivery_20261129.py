"""Verify published capture feasibility against per-pair records and PDF files."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from training.retake_policy import capture_action, three_way_costs

OUT = ROOT / 'docs/progress/2026-11-29'


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4*1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--record-visual-review', action='store_true')
    args = parser.parse_args()
    result = json.loads((OUT / 'feasibility-results.json').read_text(encoding='utf-8'))
    pairs = pd.read_csv(OUT / 'paired-replay.csv', dtype={'pair_id': str})
    assert len(pairs) == 138 and not pairs.duplicated(['source', 'pair_id']).any()
    cal_ids = set(result['quality']['quality_threshold']['calibration_pair_ids'])
    replay_ids = set(result['quality']['quality_threshold']['replay_pair_ids'])
    assert len(cal_ids) == len(replay_ids) == 60 and cal_ids.isdisjoint(replay_ids)
    threshold = result['quality']['quality_threshold']['threshold']
    for role, entry in result['quality']['cohorts'].items():
        group = pairs[pairs.role.eq(role)]
        assert len(group) == entry['n_pairs']
        for name, column in [('q', 'q'), ('sharpness', 'green_laplacian_variance'),
                             ('contrast', 'green_contrast_std')]:
            difference = group[f'{column}_high'] - group[f'{column}_low']
            count = float((difference > 0).sum() + .5 * (difference == 0).sum())
            assert count == entry[name]['higher_reference_selected']
        for first in ('low', 'high'):
            retakes = accepted_high = accepted_low = unresolved = 0
            for row in group.itertuples():
                second = 'high' if first == 'low' else 'low'
                quality = [getattr(row, f'q_{first}'), getattr(row, f'q_{second}')]
                output = capture_action(quality[:1], threshold)
                if output['action'] == 'retake':
                    retakes += 1
                    output = capture_action(quality, threshold)
                selected = first if output['best_capture_index'] == 0 else second
                unresolved += output['action'] == 'refer'
                accepted_high += output['action'] == 'auto' and selected == 'high'
                accepted_low += output['action'] == 'auto' and selected == 'low'
            for key, number in [('retakes', retakes), ('accepted_reference_high', accepted_high),
                                ('accepted_reference_low', accepted_low), ('unresolved', unresolved)]:
                assert entry[first + '_first'][key] == number
            assert accepted_high + accepted_low + unresolved == len(group)
    registrations = pd.read_csv(OUT / 'registration.csv')
    assert len(registrations) == 12 and int(registrations.accepted.sum()) == result['registration']['accepted'] == 4
    costs = pd.read_csv(OUT / 'cost-sensitivity.csv')
    assert len(costs) == 45
    for row in costs.itertuples():
        output = three_way_costs(row.auto_risk, row.retake_success_probability,
                                row.residual_risk_after_success, retake_cost=row.retake_cost,
                                referral_cost=row.specialist_cost)
        assert str(output['action']) == row.action
        assert np.isclose(float(output['expected_loss']), row.expected_loss)
    for relative, expected in result['source_hashes'].items():
        assert sha256(ROOT / relative) == expected
    annotations = pd.read_csv(OUT / 'annotation-availability.csv', keep_default_na=False)
    assert len(annotations) == 300
    matched = annotations[annotations.local_eyeq_original.ne('')]
    assert len(matched) == 100 and set(matched.eyeq_official_split) == {'test'}
    sources = json.loads((OUT / 'source-review.json').read_text(encoding='utf-8'))
    assert all(row['status'] == 'retrieved' and row['excerpts'] for row in sources['sources'])
    broken = []
    for markdown in [*OUT.glob('*.md'), ROOT / 'docs/progress/README.md', ROOT / 'docs/progress/README.en.md']:
        for link in re.findall(r'\]\(([^\s)]+)', markdown.read_text(encoding='utf-8')):
            target = markdown.parent / link.split('#')[0]
            if (not link.startswith(('http://', 'https://', '#')) and not target.exists()
                    and target.resolve() != (OUT / 'delivery-verification.json').resolve()):
                broken.append(f'{markdown.name}: {link}')
    assert not broken, broken
    render = json.loads((OUT / 'render-verification.json').read_text(encoding='utf-8'))
    for language in ('zh', 'en'):
        assert not render[language]['layout_warnings']
        for extension in ('md', 'tex', 'pdf'):
            assert sha256(OUT / f'capture-feasibility.{language}.{extension}') == render[language]['artifact_sha256'][extension]
        with pymupdf.open(OUT / f'capture-feasibility.{language}.pdf') as document:
            assert len(document) == render[language]['pages'] == 6
            assert all(page.get_text().strip() for page in document)
    assert result['reserved_test_inference'] == result['new_disease_inference'] == result['new_training_runs'] == 0
    test_evidence = json.loads((OUT / 'test-verification.json').read_text(encoding='utf-8'))
    assert test_evidence['exit_code'] == 0
    for relative, expected in test_evidence['source_sha256'].items():
        assert sha256(ROOT / relative) == expected, 'Code changed after the recorded test run'
    record = dict(status='passed', pair_records=138, registration_pairs=12, cost_scenarios=45,
                  masks_checked=300, pdf_pages={'zh': 6, 'en': 6}, broken_local_links=broken,
                  checks=['paired counts and bounded-retake replay', 'cost decisions', 'input fingerprints',
                          'annotation roles', 'primary sources', 'PDF hashes and layout', 'local links'],
                  targeted_test_command=test_evidence['command'],
                  targeted_test_result=test_evidence['result'],
                  visual_review=dict(both_languages_read=args.record_visual_review,
                                     all_12_pdf_pages_reviewed=args.record_visual_review,
                                     all_5_report_figures_reviewed=args.record_visual_review),
                  artifact_sha256={p.name: sha256(p) for p in OUT.iterdir() if p.is_file() and p.name != 'delivery-verification.json'})
    (OUT / 'delivery-verification.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in record.items() if k != 'artifact_sha256'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
