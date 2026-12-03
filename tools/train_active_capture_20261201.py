"""Train action-specific information gains from local synthetic acquisition pairs."""
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import cv2
import joblib
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from training.data import sha256
from training.disc_regions import square
from training.active_capture import ACTIONS,detail_features,detail_retention,capture_parameters,simulate_capture


def main():
    cv2.setNumThreads(1)
    config_path=ROOT/'configs/active_capture_20261201/protocol.json'
    config=json.loads(config_path.read_text())
    out=ROOT/config['run_dir'];out.mkdir(parents=True,exist_ok=True)
    if (out/'action-gain.joblib').exists():raise FileExistsError('Existing trained run; use a new directory')
    rows=pd.read_csv(ROOT/config['source_split'],keep_default_na=False)
    assert len(rows)==517 and rows.groupby('related_group').capture_role.nunique().max()==1
    xs,ys,meta,validation_views=[],[],[],[]
    start=time.time()
    for i,row in enumerate(rows.itertuples()):
        path=ROOT/'data'/row.path
        assert sha256(path)==row.sha256
        with Image.open(path) as image:
            reference=np.asarray(image.convert('RGB').crop(square((row.center_x,row.center_y),round(2*row.diameter_px))).resize((128,128),Image.Resampling.BILINEAR))
        for scenario in range(config['variants_per_image']):
            parameters=capture_parameters(config['seed']+i*100+scenario,scenario)
            first=simulate_capture(reference,parameters)
            parts,quality=detail_retention(reference,first)
            views=[first]+[simulate_capture(reference,parameters,action) for action in ACTIONS]
            gains=[detail_retention(reference,view)[1]-quality for view in views[1:]]
            xs.append(detail_features(first));ys.append(np.r_[parts,gains])
            meta.append(dict(sample_id=row.sample_id,related_group=row.related_group,role=row.capture_role,
                scenario=scenario,first_detail=quality,**{action:float(gain) for action,gain in zip(ACTIONS,gains)}))
            if row.capture_role=='validation':validation_views.append(np.stack(views))
        if (i+1)%100==0:print(f'Prepared {i+1}/517 images, {len(xs)} acquisition scenarios',flush=True)
    x,y=np.asarray(xs),np.asarray(ys)
    frame=pd.DataFrame(meta)
    train=frame.role.eq('train').to_numpy();val=~train
    assert set(frame.loc[train,'related_group']).isdisjoint(set(frame.loc[val,'related_group']))
    models=[]
    for index in range(y.shape[1]):
        model=HistGradientBoostingRegressor(max_iter=config['regressor_iterations'],max_leaf_nodes=21,
            l2_regularization=2,early_stopping=False,random_state=config['seed']+index)
        model.fit(x[train],y[train,index]);models.append(model)
        print(f'Trained target {index+1}/6',flush=True)
    predictions=np.column_stack([model.predict(x[val]) for model in models])
    costs=config['retake_cost']
    actual_gains=y[val,3:]
    predicted_gains=predictions[:,3:]
    learned=np.argmax(np.c_[np.zeros(val.sum()),predicted_gains-costs],axis=1)
    chosen=np.c_[np.zeros(val.sum()),actual_gains][np.arange(val.sum()),learned]
    oracle=np.max(np.c_[np.zeros(val.sum()),actual_gains-costs],axis=1)
    frame.loc[val,'predicted_action']=np.asarray(['keep',*ACTIONS])[learned]
    frame.loc[val,'chosen_gain']=chosen
    frame.to_csv(out/'acquisition-scenarios.csv',index=False)
    np.savez_compressed(out/'validation-scenarios.npz',views=np.stack(validation_views),features=x[val],targets=y[val])
    artifact=out/'action-gain.joblib'
    joblib.dump(dict(models=models,metadata=config),artifact)
    raw=ROOT/'runs/capture_20261201/defect_classifier.joblib'
    classifier=joblib.load(raw)
    from training.capture_quality import crop_features
    defect_preds=classifier.predict(np.asarray([crop_features(view[0]) for view in validation_views]))
    defect_actions=np.asarray([{'defocus':1,'dark':2,'bright':2,'obstruction':3}.get(p,0) for p in defect_preds])
    defect_gain=np.c_[np.zeros(val.sum()),actual_gains][np.arange(val.sum()),defect_actions]
    variants=frame.loc[val]
    first_mean=float(variants.first_detail.mean())
    baselines={
        'keep':dict(mean_gain=0.,mean_net_gain=0.,retake_fraction=0.),
        'fixed_refocus':dict(mean_gain=float(actual_gains[:,0].mean()),mean_net_gain=float(actual_gains[:,0].mean()-costs),retake_fraction=1.),
        'random_action':dict(mean_gain=float(actual_gains.mean()),mean_net_gain=float(actual_gains.mean()-costs),retake_fraction=1.),
        'defect_type':dict(mean_gain=float(defect_gain.mean()),mean_net_gain=float(np.mean(defect_gain-costs*(defect_actions!=0))),retake_fraction=float(np.mean(defect_actions!=0))),
        'learned_gain':dict(mean_gain=float(chosen.mean()),mean_net_gain=float(np.mean(chosen-costs*(learned!=0))),retake_fraction=float(np.mean(learned!=0))),
        'oracle':dict(mean_gain=float(np.mean(np.max(np.c_[np.zeros(val.sum()),actual_gains],axis=1))),mean_net_gain=float(oracle.mean()),retake_fraction=float(np.mean(np.max(actual_gains,axis=1)>costs))) }
    from tools.analyze_expansion_results_20261113 import group_weights
    weights=group_weights(variants.related_group.to_numpy(),2000,20261201)
    delta=chosen-defect_gain
    interval=np.percentile((weights@delta)/weights.sum(axis=1),[2.5,97.5]).tolist()
    summary=dict(status='complete',training_images=int(rows.capture_role.eq('train').sum()),validation_images=int(rows.capture_role.eq('validation').sum()),
        training_scenarios=int(train.sum()),validation_scenarios=int(val.sum()),actions=list(ACTIONS),targets=6,
        first_mean_detail=first_mean,baselines=baselines,mae_per_target=mean_absolute_error(y[val],predictions,multioutput='raw_values').tolist(),
        incremental_gain_vs_defect_type=float(delta.mean()),incremental_gain_95pct=interval,
        group_overlap=0,iterations=config['regressor_iterations'],checkpoint_sha256=sha256(artifact),elapsed_seconds=time.time()-start,
        training_data='414 Chaksu training images; 12 synthetic scenarios per image',evaluation_data='103 held-out Chaksu images; 12 synthetic scenarios per image',
        simulated_actions='remove the matching defect component; keep other defects fixed')
    (out/'training-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'protocol-binding.json').write_text(json.dumps(dict(protocol_sha256=sha256(config_path),source_split_sha256=sha256(ROOT/config['source_split']),
        implementation_sha256={name:sha256(ROOT/name) for name in ['training/active_capture.py','tools/train_active_capture_20261201.py']}),indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main()
