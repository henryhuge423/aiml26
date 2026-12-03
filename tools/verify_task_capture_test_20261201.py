"""Check that the reserved test used the fixed policy and recompute reported calls."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from training.data import sha256


def main():
    run=ROOT/'runs/task_capture_test_20261201'
    protocol=json.loads((run/'protocol-binding.json').read_text())
    summary=json.loads((run/'evaluation-summary.json').read_text())
    training=json.loads((ROOT/'runs/task_capture_20261201/training-summary.json').read_text())
    assert protocol['selected']==training['selected']==summary['selected']
    assert sha256(ROOT/'runs/task_capture_20261201'/f'{training["selected"]}.joblib')==protocol['checkpoint_sha256']
    assert sha256(ROOT/'runs/task_capture_20261201/training-summary.json')==protocol['training_summary_sha256']
    assert sha256(ROOT/'data/prepared/expanded_20261113/manifest.csv')==protocol['manifest_sha256']
    assert sha256(run/'test-manifest.csv')==protocol['test_manifest_sha256']
    assert sha256(ROOT/'tools/evaluate_task_capture_test_20261201.py')==protocol['implementation_sha256']
    test=pd.read_csv(run/'test-manifest.csv')
    prior=pd.read_csv(ROOT/'runs/task_capture_20261201/scenario-index.csv')
    assert set(test.related_group).isdisjoint(set(prior.related_group))
    assert test['split'].eq('test').all() and len(test)==770
    assert test.label.value_counts().to_dict()=={0:385,1:385}
    decisions=pd.read_csv(run/'selected-decisions.csv')
    for sequential,group in decisions.groupby('sequential'):
        assert len(group)==770 and group.sample_id.nunique()==770
        assert group.retakes.sum()==462
        calls=group.final_score.to_numpy()>protocol['threshold']
        labels=group.label.to_numpy()
        expected=next(r for r in summary['records'] if r['method']=='screening_value' and r['sequential']==bool(sequential) and r['budget_per_image']==.6)
        assert int(np.sum((labels==1)&~calls))==expected['fn']
        assert int(np.sum((labels==0)&calls))==expected['fp']
        assert int(np.sum(calls!=labels))==expected['errors']
    for row in summary['records']:
        assert row['retakes']==int(np.ceil(770*row['budget_per_image']))
        assert row['errors']==row['fn']+row['fp']
    record=dict(status='passed',original_reserved_test_images=770,training_development_test_group_overlap=0,
        fixed_model_and_selection_verified=True,no_test_fitting=True,matched_budgets_verified=True,
        primary_calls_recomputed=True,policy_checkpoint_sha256=protocol['checkpoint_sha256'])
    (run/'verification.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    print(json.dumps(record,indent=2))


if __name__=='__main__':main()
