"""Recompute the primary replay results from saved image-level decisions."""

import json
import math
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.evaluate_publication_acquisition_20261202 import CONFIG_DIR, CFG, RUN, paired_difference, write_json
from training.data import sha256


def main():
    summary = json.loads((RUN / 'evaluation-summary.json').read_text())
    binding = json.loads((RUN / 'evaluation-binding.json').read_text())
    plan = binding['plan']
    threshold = binding['threshold']
    budget = binding['budget_per_image']
    assert sha256(CONFIG_DIR / 'evaluation-20261202.json') == binding['plan_sha256']
    assert sha256(RUN / 'training-summary.json') == binding['training_sha256']
    assert sha256(ROOT / 'tools/evaluate_publication_acquisition_20261202.py') == binding['evaluator_sha256']
    manifest = pd.read_csv(ROOT / CFG['manifest'], keep_default_na=False)
    cohort = manifest[manifest.role.eq('evaluation')]
    decisions = pd.read_csv(RUN / 'primary-decisions.csv')
    source_metrics = pd.read_csv(RUN / 'source-budget.csv')
    assert len(cohort) == summary['images'] and len(decisions) == summary['episodes']
    assert decisions.groupby(['domain', 'sample_id']).size().eq(1).all()
    assert set(decisions.domain) == set(CFG['evaluation_domains'])
    assert not set(cohort.related_group) & set(manifest[manifest.role.eq('policy_train')].related_group)
    known_patients = manifest[manifest.patient_id.ne('')]
    assert known_patients.groupby(['source', 'patient_id']).role.nunique().max() == 1
    for domain, part in decisions.groupby('domain'):
        pd.testing.assert_frame_equal(part[['sample_id', 'related_group', 'label', 'source']].sort_values('sample_id')
                                      .reset_index(drop=True),
                                      cohort[['sample_id', 'related_group', 'label', 'source']].sort_values('sample_id')
                                      .reset_index(drop=True))

    budgets_checked = 0
    for (_, _ , fraction), part in source_metrics.groupby(['domain', 'source', 'budget_per_image']):
        assert part.captures.eq(math.ceil(fraction * part.images.iloc[0])).all()
        assert (part.fn + part.fp).eq(part.errors).all()
        budgets_checked += 1
    primary = source_metrics[source_metrics.budget_per_image.eq(budget)].set_index(['domain', 'source', 'policy'])
    for (domain, source), part in decisions.groupby(['domain', 'source']):
        for policy in primary.loc[(domain, source)].index:
            metrics = primary.loc[(domain, source, policy)]
            called = part[f'{policy}_score'].to_numpy(dtype=np.float32) > threshold
            labels = part.label.to_numpy(dtype=bool)
            counts = part[f'{policy}_count']
            assert counts.tolist() == [int(state).bit_count() for state in part[f'{policy}_state']]
            assert metrics.captures == counts.sum() and metrics.images_adjusted == counts.ne(0).sum()
            assert metrics.fn == (labels & ~called).sum() and metrics.fp == (~labels & called).sum()

    for record in summary['paired_comparisons']:
        part = decisions[decisions.domain.eq(record['domain'])]
        if record['source'] != 'pooled':
            part = part[part.source.eq(record['source'])]
        labels = part.label.to_numpy(dtype=bool)
        errors = [(part[f"{record[key]}_score"].to_numpy(dtype=np.float32) > threshold) != labels
                  for key in ('candidate', 'control')]
        difference = errors[0].astype(int) - errors[1]
        result = paired_difference(difference, part.related_group, plan['bootstrap_draws'], plan['bootstrap_seed'])
        assert record['errors_delta'] == difference.sum()
        assert all(record[key] == value for key, value in result.items())

    prior = pd.read_csv(ROOT / 'runs/task_capture_test_20261201/selected-decisions.csv')
    pixel_model = pd.read_csv(ROOT / 'runs/pixel_quality_20261201/manifest.csv')
    locator = pd.read_csv(ROOT / 'data/prepared/disc_locator_20261122/train_manifest.csv')
    verification = dict(
        status='passed', evaluation_images=len(cohort), evaluation_episodes=len(decisions),
        source_domain_budget_cells_verified=budgets_checked,
        paired_results_recomputed=len(summary['paired_comparisons']),
        previous_airogs_test_images_reused=len(set(cohort.sample_id) & set(prior.sample_id)),
        direct_sha256_overlap_with_quality_train_or_validation=int(cohort.sha256.isin(pixel_model.image_sha256).sum()),
        direct_sha256_overlap_with_locator_train_or_validation=int(cohort.sha256.isin(locator.sha256).sum()),
        known_training_evaluation_group_overlap=0, known_source_patient_role_overlap=0)
    write_json(RUN / 'verification.json', verification)
    print(json.dumps(verification, indent=2))


if __name__ == '__main__':
    main()
