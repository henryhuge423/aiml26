"""Independent source, pixel, information and resource checks for the native-ROI study."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import joblib
import numpy as np
import pandas as pd
from PIL import Image
from training.native_roi import matched_crops,matched_antialiased_crops
from training.data import sha256
from tools.evaluate_native_roi_20261202 import feature_inputs,predict_readers,subset

RUN=ROOT/'runs/native_roi_20261202'


def main():
    global RUN
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',default='runs/native_roi_20261202')
    args=parser.parse_args()
    RUN=ROOT/args.run
    request_training=json.loads((RUN/'request-training-summary.json').read_text())
    manifest=pd.read_csv(ROOT/request_training.get('manifest_path','data/prepared/native_roi_20261202/manifest.csv'),keep_default_na=False,low_memory=False)
    index=pd.read_csv(RUN/'evidence-index.csv',keep_default_na=False)
    with np.load(RUN/'evidence.npz') as f:data={key:f[key].astype(np.float32) for key in f.files}
    assert all(len(value)==len(index) and np.isfinite(value).all() for value in data.values())
    for key in ['primary','native','low','global_secondary']:
        assert ((data[key]>=0)&(data[key]<=1)).all()
    manifest['evidence_index']=manifest.sha256.map({key:i for i,key in enumerate(index.sha256)})
    assert manifest.evidence_index.notna().all()
    native_train=manifest[manifest.role.eq('train')].drop_duplicates('actual_source_sha256')
    train_hashes=set(native_train.actual_source_sha256)
    identity=dict(unique_actual_training_photos=len(train_hashes),
        overlap_by_role={role:int(group.actual_source_sha256.isin(train_hashes).sum()) for role,group in manifest[~manifest.role.eq('train')].groupby('role')},
        unique_actual_by_role=manifest.groupby('role').actual_source_sha256.nunique().to_dict())
    # Recreate crops from actual source files, including odd dimensions and fallback sources.
    selected=manifest.sort_values(['source','original_width']).groupby('source').head(1)
    selected=pd.concat([selected,manifest[(manifest.original_width%2==1)|(manifest.original_height%2==1)].head(4)]).drop_duplicates('sha256')
    pixel_checks=[]
    for row in selected.itertuples():
        assert sha256(ROOT/row.actual_source_path)==row.actual_source_sha256
        with Image.open(ROOT/row.actual_source_path) as original:
            method=matched_antialiased_crops if int(row.mapping_version)>=3 else matched_crops
            high,low,preview,box=method(original,json.loads(row.box_320))
        comparisons=[(preview,'global_path')] if int(row.mapping_version)>=4 else [(high,'native_path'),(low,'low_path'),(preview,'global_path')]
        for expected,key in comparisons:
            with Image.open(ROOT/getattr(row,key)) as actual:
                np.testing.assert_array_equal(np.asarray(expected),np.asarray(actual))
        np.testing.assert_allclose(box,json.loads(row.native_box),atol=1e-8)
        pixel_checks.append(dict(sample_id=row.sample_id,source=row.source,actual_source_sha256=row.actual_source_sha256))
    model=joblib.load(RUN/'request-models.joblib')
    take=np.arange(min(64,len(index)))
    small=subset(data,take)
    before=feature_inputs(small,model['pca'],model['quality_head'])
    mutated={key:value.copy() for key,value in small.items()}
    mutated['native']=1-mutated['native']
    mutated['low']=1-mutated['low']
    after=feature_inputs(mutated,model['pca'],model['quality_head'])
    np.testing.assert_array_equal(before,after)
    same={key:value.copy() for key,value in small.items()}
    same['native']=same['low'].copy()
    probabilities=predict_readers(model['readers'],same)
    np.testing.assert_array_equal(probabilities[:,1],probabilities[:,2])
    decisions=pd.read_csv(RUN/'resolution-budget-decisions.csv',keep_default_na=False)
    budget=json.loads((RUN/'resolution-evaluation-summary.json').read_text())
    for row in budget['totals']:
        assert row['errors']==row['fn']+row['fp']
        assert row['reader_calls']==int(np.ceil(row['read_fraction']*row['images']))
        assert row['native_requests']==int(np.ceil(row['native_fraction']*row['images']))
        assert row['additional_raw_rgb_bytes']==row['native_requests']*307200
    recomputed=[]
    for (scope,policy),group in decisions.groupby(['scope','policy']):
        group=group.reset_index(drop=True)
        assert not group.actual_source_sha256.isin(train_hashes).any()
        lookup=manifest.drop_duplicates('actual_source_sha256').set_index('actual_source_sha256')
        ids=lookup.loc[group.actual_source_sha256,'evidence_index'].to_numpy()
        p=predict_readers(model['readers'],subset(data,ids))[:,[0,2,1]]
        predicted=p[np.arange(len(group)),group.state.to_numpy()]
        np.testing.assert_allclose(predicted,group.prediction,atol=1e-7,rtol=0)
        errors=int(((predicted>.5)!=group.label).sum())
        recorded=next(row for row in budget['totals'] if row['scope']==scope and row['policy']==policy and row['read_fraction']==.6 and row['native_fraction']==.3)
        assert recorded['errors']==errors
        assert int((group.state>0).sum())==recorded['reader_calls']
        assert int((group.state==2).sum())==recorded['native_requests']
        recomputed.append(dict(scope=scope,policy=policy,errors=errors,photos=len(group)))
    if (RUN/'training-summary.json').exists():
        training=json.loads((RUN/'training-summary.json').read_text())
        assert training['selected_updates']==min(training['curve'],key=lambda r:r['validation_brier'])['update']
        assert training['best_model_sha256']==sha256(RUN/'decoder.joblib')
        selected_update,final_update=training['selected_updates'],training['final_updates']
    else:
        training=json.loads((RUN/'reader/training-summary.json').read_text())
        curve=json.loads((RUN/'reader/validation-summary.json').read_text())['curve']
        assert training['selected_update']==min(curve,key=lambda r:r['macro_brier'])['update']
        assert training['best_sha256']==sha256(RUN/'reader/best.pt')
        selected_update,final_update=training['selected_update'],training['final_update']
    measured=manifest.drop_duplicates(['role','actual_source_sha256'])
    measured=measured.assign(measured_disc=~measured.locator_fallback.astype(bool))
    resolution=[]
    for (role,source),group in measured.groupby(['role','source']):
        valid=group[~group.locator_fallback.astype(bool)]
        resolution.append(dict(role=role,source=source,photos=len(group),fallback=int(group.locator_fallback.astype(bool).sum()),
            median_original_side=float(np.maximum(group.original_width,group.original_height).median()),
            measured_photos=len(valid),median_measured_disc_native=float(valid.disc_diameter_native.median()) if len(valid) else None,
            median_measured_disc_thumbnail=float(valid.disc_diameter_320.median()) if len(valid) else None,
            median_crop_side_native=float(group.crop_side_native.median())))
    summary=dict(status='passed',finite_cache=True,pixel_checks=pixel_checks,identity=identity,
        unrequested_native_scores_do_not_change_policy_inputs=True,same_roi_scores_have_same_shared_diagnosis=True,
        budgets_checked=len(budget['totals']),diagnoses_recomputed=recomputed,resolution_by_source=resolution,
        selected_update=selected_update,final_update=final_update,
        code_sha256=sha256(Path(__file__)))
    (RUN/'verification.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps({key:value for key,value in summary.items() if key not in ['pixel_checks','diagnoses_recomputed','resolution_by_source']},indent=2))


if __name__=='__main__':main()
