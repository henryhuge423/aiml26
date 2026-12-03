"""Check the completed cost-objective and robustness results independently."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from training.data import sha256
from training.multiview_acquisition import HISTORIES


def main():
    run=ROOT/'runs/multiview_acquisition_20261202'
    cost=run/'cost_sensitive'
    summary=json.loads((cost/'summary.json').read_text())
    frame=pd.read_csv(cost/'primary-decisions.csv')
    assert not frame.duplicated(['sample_id','domain','policy']).any()
    assert frame.retakes.tolist()==[len(HISTORIES[h]) for h in frame.history]
    assert frame.groupby(['domain','policy']).retakes.sum().nunique()==1
    for row in summary['records']:
        if row['budget']!=.6:
            continue
        selected=frame[frame.domain.eq(row['domain'])&frame.policy.eq(row['policy'])]
        fn=int((selected.label.eq(1)&~selected.call).sum())
        fp=int((selected.label.eq(0)&selected.call).sum())
        assert fn==row['fn'] and fp==row['fp']
        assert row['weighted_error']==row['miss_weight']*fn+fp
        assert row['retakes']==int(selected.retakes.sum())
    robust=ROOT/'runs/robust_backbone_20261202'
    results=json.loads((robust/'evaluation-summary.json').read_text())
    training=json.loads((robust/'training-summary.json').read_text())
    assert results['model_sha256']==training['best_sha256']==sha256(robust/'best.pt')
    assert results['selected_additional_update']==training['selected_additional_update']
    predictions=pd.read_csv(robust/'first-observation-predictions.csv')
    assert predictions.sample_id.nunique()==6217
    assert not predictions.duplicated(['domain','sample_id']).any()
    assert np.isfinite(predictions.prediction).all() and predictions.prediction.between(0,1).all()
    for row in results['records']:
        selected=predictions[predictions.domain.eq(row['domain'])]
        score='old_prediction' if row['policy'].startswith('old') else 'prediction'
        calls=selected[score]>row['threshold']
        assert row['errors']==int((calls!=selected.label).sum())
        assert row['fn']==int((selected.label.eq(1)&~calls).sum())
        assert row['fp']==int((selected.label.eq(0)&calls).sum())
        assert np.isclose(row['brier'],((selected[score]-selected.label)**2).mean())
    proof=dict(status='passed',cost_decisions=len(frame),robustness_observations=len(predictions),
        cost_objectives_recomputed=True,equal_capture_counts=True,robustness_counts_recomputed=True,
        best_checkpoint_binding=True,selected_vs_final_updates_preserved=True,
        code_sha256=sha256(Path(__file__)))
    (run/'followup-verification.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
    print(json.dumps(proof,indent=2))


if __name__=='__main__':
    main()
