"""Use a paid low-resolution interpretation to decide which native packets to request."""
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
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold,GroupShuffleSplit
from training.native_feedback import allocate_feedback,feedback_inputs
from training.resolution_allocation import allocate_resolution
from tools.evaluate_native_roi_20261202 import fit_readers,predict_readers,subset,weights,logits,loss,fit_values,values,feature_inputs,metrics
from tools.evaluate_publication_acquisition_20261202 import paired_difference


def fit_joint(data,rows):
    model=fit_readers(data,rows)
    x=np.c_[logits(data['primary']),logits(data['low']),logits(data['native'])]
    model['both']=LogisticRegression(C=1,max_iter=500).fit(x,rows.label,sample_weight=weights(rows))
    return model


def decode(model,data):
    p=predict_readers(model,data)[:,[0,2,1]]
    both=model['both'].predict_proba(np.c_[logits(data['primary']),logits(data['low']),logits(data['native'])])[:,1]
    # Repeating the same observed output cannot create diagnostic information.
    duplicate=np.isclose(data['low'],data['native'],atol=1e-6,rtol=0)
    both[duplicate]=p[duplicate,1]
    return np.c_[p,both]


def crossfit(data,rows):
    result=np.empty((len(rows),4))
    for train,hold in GroupKFold(3).split(rows,groups=rows.related_group):
        model=fit_joint(subset(data,train),rows.iloc[train].reset_index(drop=True))
        result[hold]=decode(model,subset(data,hold))
    return result


def initial_rank(gain,probability,rule):
    if rule=='low':return gain[:,1]
    if rule=='uncertainty':return 1-np.abs(2*probability[:,0]-1)
    return gain[:,:2].max(1)


def fit_post(features,probability,data,rows,leaves,continuous):
    x=feedback_inputs(features,probability[:,0],probability[:,1],data['low'])
    y=rows.label.to_numpy()
    risk=((probability>.5)!=y[:,None]).astype(float)+continuous*(probability-y[:,None])**2
    target=risk[:,1]-risk[:,3]
    model=HistGradientBoostingRegressor(max_iter=150,max_leaf_nodes=leaves,min_samples_leaf=40,
        l2_regularization=10,early_stopping=False,random_state=20261202)
    model.fit(x,target,sample_weight=weights(rows))
    return model


def fit_pre(features,probability,rows,leaves,continuous):
    y=rows.label.to_numpy()
    risk=((probability>.5)!=y[:,None]).astype(float)+continuous*(probability-y[:,None])**2
    model=HistGradientBoostingRegressor(max_iter=150,max_leaf_nodes=leaves,min_samples_leaf=40,
        l2_regularization=10,early_stopping=False,random_state=20261202)
    model.fit(features,risk[:,1]-risk[:,3],sample_weight=weights(rows))
    return model


def plan(model,features,data,p,gain,reads,packets,rule='max',feedback=True,pre_model=None):
    def after(ids):
        if not feedback:return pre_model.predict(features[ids])
        x=feedback_inputs(features[ids],p[ids,0],p[ids,1],data['low'][ids])
        return model.predict(x)
    return allocate_feedback(initial_rank(gain,p,rule),gain[:,0],after,reads,packets)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',default='runs/native_roi_20261202')
    parser.add_argument('--wait',action='store_true')
    args=parser.parse_args()
    run=ROOT/args.run
    if args.wait:
        while not (run/'resolution-evaluation-summary.json').exists():time.sleep(5)
    parent=joblib.load(run/'request-models.joblib')
    training=json.loads((run/'request-training-summary.json').read_text())
    manifest=pd.read_csv(ROOT/training.get('manifest_path','data/prepared/native_roi_20261202/manifest.csv'),keep_default_na=False,low_memory=False)
    index=pd.read_csv(run/'evidence-index.csv',keep_default_na=False)
    with np.load(run/'evidence.npz') as f:cached={key:f[key].astype(np.float32) for key in f.files}
    manifest['evidence_index']=manifest.sha256.map({key:i for i,key in enumerate(index.sha256)})
    features=feature_inputs(cached,parent['pca'],parent['quality_head'])
    val=manifest[manifest.role.eq('validation')].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    ids=val.evidence_index.to_numpy()
    data=subset(cached,ids)
    x=features[ids]
    inner,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(val,groups=val.related_group))
    rows=val.iloc[inner].reset_index(drop=True)
    teachers=crossfit(subset(data,inner),rows)
    decoder=fit_joint(subset(data,inner),rows)
    p=decode(decoder,subset(data,hold))
    # Fit the pre-read value predictor without internal-hold labels.
    cfg=training['selected_risk']
    # fit_values expects [primary,native,low,global_secondary]; the final column
    # is unused for this read allocation, so the both-state teacher is a valid auxiliary.
    direct=fit_values(x[inner],teachers[:,[0,2,1,3]],rows,cfg['leaves'],cfg['minimum'],mode=cfg.get('mode','absolute_gain'))
    gain=values(direct,x[hold])
    records=[]
    chosen=None
    best=None
    for leaves,continuous in [(7,.1),(15,.1),(31,.1),(15,1)]:
        post=fit_post(x[inner],teachers,subset(data,inner),rows,leaves,continuous)
        for rule in ['low','max','uncertainty']:
            state,_,_=plan(post,x[hold],subset(data,hold),p,gain,int(np.ceil(.6*len(hold))),int(np.ceil(.3*len(hold))),rule)
            prediction=p[np.arange(len(hold)),state]
            errors=int(((prediction>.5)!=val.label.to_numpy()[hold]).sum())
            record=dict(leaves=leaves,continuous=continuous,probe_rule=rule,errors=errors)
            records.append(record)
            if best is None or errors<best:best,chosen=errors,(leaves,continuous,rule)
            print('feedback selection '+json.dumps(record),flush=True)
    decoder=fit_joint(data,val)
    teacher=crossfit(data,val)
    post=fit_post(x,teacher,data,val,*chosen[:2])
    pre=fit_pre(x,teacher,val,*chosen[:2])
    joblib.dump(dict(decoder=decoder,post=post,pre=pre,probe_rule=chosen[2]),run/'feedback-models.joblib')
    totals=[]
    paired=[]
    decisions=[]
    excluded=set(manifest.loc[manifest.role.isin(['train','validation']),'actual_source_sha256'])
    for scope in ['publication_evaluation','disease_evaluation']:
        rows=manifest[manifest.role.eq(scope)&~manifest.actual_source_sha256.isin(excluded)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
        ids=rows.evidence_index.to_numpy()
        observed=subset(cached,ids)
        p=decode(decoder,observed)
        gain=values(parent['request'],features[ids])
        y=rows.label.to_numpy()
        for c,b in [(.3,.1),(.6,.1),(.6,.3),(.6,.6),(1,.1),(1,.3),(1,.6)]:
            reads=int(np.ceil(c*len(rows)))
            packets=int(np.ceil(b*len(rows)))
            state,probes,_=plan(post,features[ids],observed,p,gain,reads,packets,chosen[2])
            fixed,_,_=plan(post,features[ids],observed,p,gain,reads,packets,chosen[2],False,pre)
            direct_state=allocate_resolution(gain[:,[1,0]],reads,packets)
            uncertainty=np.zeros(len(rows),dtype=np.int8)
            uncertainty[probes]=1
            conditional=p[:,0].copy()
            conditional[probes]=p[probes,1]
            targets=np.argsort(-1+np.abs(2*conditional-1),kind='stable')[:packets]
            uncertainty[targets]+=2
            output={}
            for name,allocation in [('feedback',state),('same_probes_no_feedback',fixed),('same_probes_uncertainty',uncertainty),('direct_joint',direct_state)]:
                prediction=p[np.arange(len(rows)),allocation]
                output[name]=prediction
                calls=int(np.array([0,1,1,2])[allocation].sum())
                assert calls==reads and int((allocation>=2).sum())==packets
                totals.append(dict(scope=scope,policy=name,read_fraction=c,native_fraction=b,images=len(rows),
                    reader_calls=calls,native_requests=packets,upgrades=int((allocation==3).sum()),
                    **metrics(prediction,y)))
                if c==.6 and b==.3:
                    for row,score,s in zip(rows.itertuples(),prediction,allocation):
                        decisions.append(dict(scope=scope,policy=name,sample_id=row.sample_id,related_group=row.related_group,
                            actual_source_sha256=row.actual_source_sha256,label=int(row.label),state=int(s),prediction=float(score)))
            for comparison in ['same_probes_no_feedback','same_probes_uncertainty','direct_joint']:
                delta=((output['feedback']>.5)!=y).astype(int)-((output[comparison]>.5)!=y).astype(int)
                paired.append(dict(scope=scope,read_fraction=c,native_fraction=b,comparison=comparison,errors_delta=int(delta.sum()),
                    **paired_difference(delta,rows.related_group.to_numpy(),2000,20261202)))
        print(scope,'feedback complete',flush=True)
    pd.DataFrame(totals).to_csv(run/'feedback-budget-results.csv',index=False)
    pd.DataFrame(decisions).to_csv(run/'feedback-decisions.csv',index=False)
    summary=dict(status='complete',selection=records,chosen=dict(leaves=chosen[0],continuous=chosen[1],probe_rule=chosen[2]),
        totals=totals,paired=paired,cost='low only 1 call/0 packets; direct native 1 call/1 packet; upgraded 2 calls/1 packet',
        information='post-read predictor observes low scores only for actually selected and paid low-resolution probes',
        no_feedback_control='same low-to-both risk target, same initial low cases, pre-read features only',
        interpretation='joint direct and feedback share primary/low/native readout; both-read state uses both paid scores and deduplicates identical evidence')
    (run/'feedback-evaluation-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
