"""Match reader calls and additional raw-pixel requests in a two-resource plan."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS','4')
import joblib
import numpy as np
import pandas as pd
from training.resolution_allocation import allocate_resolution,staged_resolution
from tools.evaluate_native_roi_20261202 import predict_readers,values,subset,metrics,feature_inputs
from tools.evaluate_publication_acquisition_20261202 import paired_difference
from training.data import sha256

RUN=ROOT/'runs/native_roi_20261202'


def main():
    global RUN
    parser=argparse.ArgumentParser()
    parser.add_argument('--wait-for-policy',action='store_true')
    parser.add_argument('--run',default='runs/native_roi_20261202')
    args=parser.parse_args()
    RUN=ROOT/args.run
    if args.wait_for_policy:
        while not (RUN/'evaluation-summary.json').exists():time.sleep(5)
    model=joblib.load(RUN/'request-models.joblib')
    training=json.loads((RUN/'request-training-summary.json').read_text())
    manifest=pd.read_csv(ROOT/training.get('manifest_path','data/prepared/native_roi_20261202/manifest.csv'),keep_default_na=False,low_memory=False)
    index=pd.read_csv(RUN/'evidence-index.csv',keep_default_na=False)
    lookup={s:i for i,s in enumerate(index.sha256)}
    manifest['evidence_index']=manifest.sha256.map(lookup)
    with np.load(RUN/'evidence.npz') as f:cached={key:f[key].astype(np.float32) for key in f.files}
    features=feature_inputs(cached,model['pca'],model['quality_head'])
    used=set(manifest.loc[manifest.role.isin(['train','validation']),'actual_source_sha256'])
    totals=[]
    paired=[]
    decisions=[]
    for scope in ['publication_evaluation','disease_evaluation']:
        rows=manifest[manifest.role.eq(scope)&~manifest.actual_source_sha256.isin(used)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
        ids=rows.evidence_index.to_numpy()
        prediction=predict_readers(model['readers'],subset(cached,ids))
        # Planner order: stop, thumbnail-ROI, native-ROI.
        probability=prediction[:,[0,2,1]]
        forecast=values(model['request'],features[ids])[:,[1,0]]
        uncertainty=1-np.abs(2*probability[:,0]-1)
        quality=cached['quality'][ids,5]+.5*cached['quality'][ids,4]
        distilled_quality=features[ids,-3]+.5*features[ids,-4]
        ratio=np.log(np.maximum(rows.original_width,rows.original_height).to_numpy()/320)
        rng=np.random.default_rng(20261202)
        y=rows.label.to_numpy()
        for c,b in [(.3,.1),(.6,.1),(.6,.3),(.6,.6),(1,.1),(1,.3),(1,.6)]:
            read_count=int(np.ceil(c*len(rows)))
            native_count=int(np.ceil(b*len(rows)))
            joint=allocate_resolution(forecast,read_count,native_count)
            policies=dict(joint_value=joint,staged_value=staged_resolution(forecast,read_count,native_count),
                uncertainty=staged_resolution(forecast,read_count,native_count,uncertainty,uncertainty),
                uncertainty_then_pixel_value=staged_resolution(forecast,read_count,native_count,uncertainty),
                uncertainty_then_resolution=staged_resolution(forecast,read_count,native_count,uncertainty,ratio),
                quality=staged_resolution(forecast,read_count,native_count,quality,quality),
                high_quality=staged_resolution(forecast,read_count,native_count,-quality,-quality),
                distilled_quality=staged_resolution(forecast,read_count,native_count,distilled_quality,distilled_quality),
                random=staged_resolution(forecast,read_count,native_count,rng.random(len(rows)),rng.random(len(rows))))
            joint_cases=(joint>0)
            fixed=np.zeros(len(rows),dtype=np.int8)
            fixed[joint_cases]=1
            chosen=np.flatnonzero(joint_cases)
            fixed[chosen[np.argsort(-uncertainty[chosen],kind='stable')[:native_count]]]=2
            policies['same_cases_uncertainty_resolution']=fixed
            fixed=np.zeros(len(rows),dtype=np.int8)
            fixed[joint_cases]=1
            fixed[chosen[np.argsort(-ratio[chosen],kind='stable')[:native_count]]]=2
            policies['same_cases_resolution_supply']=fixed
            outputs={}
            for name,state in policies.items():
                p=probability[np.arange(len(rows)),state]
                outputs[name]=p
                assert (state>0).sum()==read_count and (state==2).sum()==native_count
                totals.append(dict(scope=scope,policy=name,read_fraction=c,native_fraction=b,images=len(rows),
                    reader_calls=read_count,native_requests=native_count,additional_raw_rgb_bytes=native_count*320*320*3,
                    **metrics(p,y)))
                if c==.6 and b==.3:
                    for row,score,s in zip(rows.itertuples(),p,state):
                        decisions.append(dict(scope=scope,sample_id=row.sample_id,related_group=row.related_group,
                            actual_source_sha256=row.actual_source_sha256,source=row.source,label=int(row.label),
                            policy=name,state=int(s),prediction=float(score),native_diameter=float(row.disc_diameter_native),
                            locator_fallback=str(row.locator_fallback).lower()=='true',native_side=max(row.original_width,row.original_height)))
            for name,p in outputs.items():
                if name=='joint_value':continue
                delta=((outputs['joint_value']>.5)!=y).astype(int)-((p>.5)!=y).astype(int)
                paired.append(dict(scope=scope,read_fraction=c,native_fraction=b,comparison=name,errors_delta=int(delta.sum()),
                    **paired_difference(delta,rows.related_group.to_numpy(),2000,20261202)))
            print(scope,c,b,'complete',flush=True)
    pd.DataFrame(totals).to_csv(RUN/'resolution-budget-results.csv',index=False)
    pd.DataFrame(decisions).to_csv(RUN/'resolution-budget-decisions.csv',index=False)
    summary=dict(status='complete',totals=totals,paired=paired,scope='same-photo task-guided resolution and read allocation',
        primary_budget=dict(read_fraction=.6,native_fraction=.3),
        native_packet='320x320x3 uint8 pixels; fixed 307200-byte raw RGB payload; additional to common thumbnail',
        planning='one discrete option per photo; exact constrained maximum of predicted values by integral sparse LP',
        same_decoder='native and thumbnail ROI share R50 weights and the same two-score diagnostic fusion',
        code_sha256=sha256(Path(__file__)))
    (RUN/'resolution-evaluation-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
