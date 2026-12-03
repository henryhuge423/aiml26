"""Recompute paired decisions and check allocation and model bindings."""
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from training.data import sha256
from training.multiview_acquisition import HISTORIES, STATES


def main():
    run = ROOT/'runs/multiview_acquisition_20261202'
    summary = json.loads((run/'evaluation-summary.json').read_text())
    train = json.loads((run/'training-summary.json').read_text())
    for name,expected in train['artifacts'].items():
        assert sha256(run/name)==expected==summary['artifacts'][name]
    decisions = pd.read_csv(run/'primary-decisions.csv',keep_default_na=False)
    assert decisions.groupby(['domain','source','policy']).retakes.sum().groupby(level=[0,1]).nunique().eq(1).all()
    assert decisions.final_state.to_numpy().tolist()==STATES[decisions.history.to_numpy()].tolist()
    assert decisions.retakes.to_numpy().tolist()==[len(HISTORIES[h]) for h in decisions.history]
    assert not decisions.duplicated(['domain','policy','sample_id']).any()
    for record in summary['records']:
        if record['budget']!=.6:
            continue
        selected = decisions[decisions.domain.eq(record['domain'])&decisions.policy.eq(record['policy'])]
        assert record['images']==len(selected)
        assert record['errors']==int((selected.call!=selected.label).sum())
        assert record['retakes']==int(selected.retakes.sum())
        assert record['fn']==int((selected.label.eq(1)&~selected.call).sum())
        assert record['fp']==int((selected.label.eq(0)&selected.call).sum())
    for domain,group in decisions.groupby('domain'):
        queues=[]
        for policy in ['memory_detail','newest_detail','mean_detail','legacy_detail']:
            queues.append(group[group.policy.eq(policy)].sort_values('sample_id').history.to_numpy())
        assert all(np.array_equal(queues[0],queue) for queue in queues[1:])
    for comparison in summary['paired_primary_budget']:
        selected = decisions[decisions.domain.eq(comparison['domain'])]
        if comparison['source']!='ALL':
            selected=selected[selected.source.eq(comparison['source'])]
        a=selected[selected.policy.eq(comparison['candidate'])].sort_values('sample_id')
        b=selected[selected.policy.eq(comparison['control'])].sort_values('sample_id')
        delta=int((a.call!=a.label).sum()-(b.call!=b.label).sum())
        assert delta==comparison['errors_delta']
    proof=dict(status='passed',decisions=len(decisions),images=summary['evaluation_images'],
        sources=summary['evaluation_sources'],model_bindings=True,equal_budgets=True,
        exact_fusion_control_queues=True,history_and_action_counts=True,recomputed_error_counts=True,
        paired_differences=True,verification_code_sha256=sha256(Path(__file__)))
    (run/'verification.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
    print(json.dumps(proof,indent=2))


if __name__=='__main__':
    main()
