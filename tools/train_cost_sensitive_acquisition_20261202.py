"""Train acquisition value for explicitly weighted misses and false positives."""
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
import torch
from training.multiview_acquisition import CHILDREN,HISTORIES,STATES,predict_evidence,allocate_history
from tools.train_multiview_acquisition_20261202 import RUN,prepare_inputs,value_inputs,weights
from tools.train_publication_value_20261201 import load_index,subset
from tools.evaluate_publication_acquisition_20261202 import paired_difference


def risk_targets(probability,labels,miss_weight):
    labels=np.asarray(labels)[:,None]
    calls=probability>.5
    loss=miss_weight*((labels==1)&~calls)+((labels==0)&calls)
    # A small continuous term provides supervision away from classification crossings.
    loss=loss.astype(np.float32)+.1*(probability-labels)**2*(1+(miss_weight-1)*labels)
    target=np.zeros((*probability.shape,3),dtype=np.float32)
    for history in range(len(HISTORIES)):
        for action,child in enumerate(CHILDREN[history]):
            if child>=0:
                target[:,history,action]=loss[:,history]-loss[:,child]
    return target


def main():
    torch.set_num_threads(4)
    started=time.time()
    out=RUN/'cost_sensitive'
    out.mkdir(exist_ok=True)
    payload=joblib.load(RUN/'evidence-fusion.joblib')
    table,data=load_index(ROOT/'runs/publication_acquisition_20261201/scenario-index-policy_train.csv')
    ids=np.flatnonzero(table.domain.isin(['cofe_partial','arcnet_partial']))
    table=table.iloc[ids].reset_index(drop=True)
    data=subset(data,ids)
    with np.load(RUN/'crossfit-probabilities.npz') as probabilities:
        oof={name:probabilities[name] for name in ['memory','single']}
    models={}
    for memory in [False,True]:
        name='memory' if memory else 'single'
        x=value_inputs(prepare_inputs(data,payload['pca'],memory),oof[name])
        w=np.repeat(weights(table),len(HISTORIES))
        for ratio in [1,2,4]:
            target=risk_targets(oof[name],table.label.to_numpy(),ratio)
            heads=[]
            for action in range(3):
                allowed=np.broadcast_to(CHILDREN[:,action]>=0,target.shape[:2]).ravel()
                head=HistGradientBoostingRegressor(max_iter=150,max_leaf_nodes=21,min_samples_leaf=40,
                    l2_regularization=8,early_stopping=False,random_state=20261202+action)
                head.fit(x.reshape(-1,x.shape[-1])[allowed],target[:,:,action].ravel()[allowed],sample_weight=w[allowed]*len(w))
                heads.append(head)
            models[f'{name}_cost{ratio}']=heads
            joblib.dump(heads,out/f'values-{name}-cost{ratio}.joblib')
            print(f'cost objective fitted: {name}, miss ratio={ratio}',flush=True)
    episodes=pd.read_csv(ROOT/'runs/publication_acquisition_20261201/scenario-index-evaluation.csv',keep_default_na=False)
    rows=[]
    decisions=[]
    for (domain,source),group in episodes.groupby(['domain','source']):
        group=group.reset_index(drop=True)
        data={key:[] for key in ['embeddings','scores','features']}
        for cache in group.cache:
            with np.load(ROOT/cache) as values:
                for key in data:
                    data[key].append(values[key])
        data={key:np.stack(value).astype(np.float32) for key,value in data.items()}
        for memory in [False,True]:
            name='memory' if memory else 'single'
            inputs=prepare_inputs(data,payload['pca'],memory)
            probability=predict_evidence(payload,inputs)
            x=value_inputs(inputs,probability)
            for ratio in [1,2,4]:
                policy=f'{name}_cost{ratio}'
                value=np.column_stack([head.predict(x.reshape(-1,x.shape[-1])) for head in models[policy]]).reshape(len(group),16,3)
                for budget in [.3,.6,.9,1.2,1.8]:
                    history,counts,_=allocate_history(value,int(np.ceil(budget*len(group))))
                    p=probability[np.arange(len(group)),history]
                    calls=p>.5
                    y=group.label.to_numpy()
                    fn=int(((y==1)&~calls).sum())
                    fp=int(((y==0)&calls).sum())
                    rows.append(dict(domain=domain,source=source,policy=policy,miss_weight=ratio,budget=budget,
                        images=len(group),retakes=int(counts.sum()),fn=fn,fp=fp,errors=fn+fp,weighted_error=ratio*fn+fp))
                    if budget==.6:
                        frame=group[['sample_id','source','domain','related_group','label']].copy()
                        frame['policy']=policy
                        frame['probability']=p
                        frame['call']=calls
                        frame['history']=history
                        frame['retakes']=counts
                        decisions.append(frame)
        print(f'cost evaluation {domain} {source}',flush=True)
    result=pd.DataFrame(rows)
    result.to_csv(out/'source-budget.csv',index=False)
    decisions=pd.concat(decisions,ignore_index=True)
    decisions.to_csv(out/'primary-decisions.csv',index=False)
    aggregate=[]
    for (domain,policy,budget),group in result.groupby(['domain','policy','budget']):
        row=dict(domain=domain,policy=policy,budget=float(budget),miss_weight=int(group.miss_weight.iloc[0]))
        for key in ['images','retakes','fn','fp','errors','weighted_error']:
            row[key]=int(group[key].sum())
        aggregate.append(row)
    baseline=pd.read_csv(RUN/'primary-decisions.csv')
    paired=[]
    for (domain,policy),group in decisions.groupby(['domain','policy']):
        ratio=int(policy[-1])
        control='memory_detail' if policy.startswith('memory') else 'newest_detail'
        a=group.sort_values('sample_id').reset_index(drop=True)
        b=baseline[baseline.domain.eq(domain)&baseline.policy.eq(control)].sort_values('sample_id').reset_index(drop=True)
        assert a.sample_id.tolist()==b.sample_id.tolist()
        assert a.retakes.sum()==b.retakes.sum()
        def costs(frame):
            return ratio*(frame.label.eq(1)&~frame.call).astype(int)+(frame.label.eq(0)&frame.call).astype(int)
        delta=(costs(a)-costs(b)).to_numpy()
        paired.append(dict(domain=domain,policy=policy,control=control,miss_weight=ratio,
            weighted_error_delta=int(delta.sum()),**paired_difference(delta,a.related_group.to_numpy(),2000,20261202)))
    summary=dict(status='complete',objective='miss_weight * false negatives + false positives + 0.1 weighted Brier',
        miss_weights=[1,2,4],weight_interpretation='explicit research tradeoffs; no empirical clinical cost estimate',
        evidence_model='same internally selected 400-update evidence ensemble; no refitting on evaluation images',
        target_supervision='three-fold group-out-of-fold evidence predictions',evaluation_used_for_fitting=False,
        records=aggregate,paired_primary_budget=paired,elapsed_seconds=time.time()-started)
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps([r for r in aggregate if r['budget']==.6],indent=2),flush=True)


if __name__=='__main__':
    main()
