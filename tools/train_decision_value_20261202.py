"""Train call/native allocation values directly with a structured decision loss."""
import argparse
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS','4')
import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.model_selection import GroupShuffleSplit
from training.resolution_allocation import allocate_resolution
from tools.evaluate_native_roi_20261202 import crossfit_readers,fit_readers,predict_readers,fit_values,values,feature_inputs,subset,weights,loss,metrics
from tools.evaluate_publication_acquisition_20261202 import paired_difference


class DecisionValue(torch.nn.Module):
    def __init__(self,features):
        super().__init__()
        self.net=torch.nn.Sequential(torch.nn.Linear(features,64),torch.nn.SiLU(),torch.nn.Dropout(.1),torch.nn.Linear(64,2))
        torch.nn.init.zeros_(self.net[-1].weight);torch.nn.init.zeros_(self.net[-1].bias)
    def forward(self,x,base):return base+self.net(x)


def assignment(state):return np.c_[state==1,state==2].astype(np.float32)


def forecast(payload,x,base):
    model=DecisionValue(x.shape[-1]).eval()
    model.load_state_dict(payload['state'])
    with torch.inference_mode():
        return model(torch.from_numpy(((x-payload['mean'])/payload['scale']).astype(np.float32)),
            torch.from_numpy(base.astype(np.float32))).numpy()


def fit(x,base,p,rows,updates,validation=None):
    torch.manual_seed(20261202)
    mean,scale=x.mean(0),x.std(0).clip(.05)
    tx=torch.from_numpy(((x-mean)/scale).astype(np.float32))
    tb=torch.from_numpy(base.astype(np.float32))
    risks=loss(p,rows.label.to_numpy())
    target=(risks[:,0,None]-risks[:,[2,1]]).astype(np.float32)
    model=DecisionValue(x.shape[-1])
    optimizer=torch.optim.AdamW(model.parameters(),lr=3e-4,weight_decay=.01)
    rng=np.random.default_rng(20261202)
    w=weights(rows);w=w/w.sum()
    best=None;chosen=None;curve=[]
    for update in range(1,updates+1):
        ids=rng.choice(len(rows),96,replace=True,p=w)
        truth=target[ids]
        reads,packets=int(np.ceil(.6*len(ids))),int(np.ceil(.3*len(ids)))
        oracle=assignment(allocate_resolution(truth,reads,packets))
        model.train()
        score=model(tx[ids],tb[ids])
        detached=score.detach().numpy()
        augmented=assignment(allocate_resolution(2*detached-truth,reads,packets))
        # Maximization form of SPO+: gradient is 2 * (augmented - oracle).
        gradient=torch.from_numpy(augmented-oracle)
        objective=(2*score*gradient-torch.from_numpy(truth*(augmented-oracle))).sum()/len(ids)
        optimizer.zero_grad(set_to_none=True);objective.backward();optimizer.step()
        if update%200==0 or update==updates:
            state={key:value.detach().clone() for key,value in model.state_dict().items()}
            payload=dict(state=state,mean=mean,scale=scale)
            record=dict(update=update,spo_plus_loss=float(objective.item()))
            if validation is not None:
                vx,vb,vp,vr=validation
                predicted=forecast(payload,vx,vb)
                allocation=allocate_resolution(predicted,int(np.ceil(.6*len(vr))),int(np.ceil(.3*len(vr))))
                probability=vp[:,[0,2,1]][np.arange(len(vr)),allocation]
                record['validation_errors']=int(((probability>.5)!=vr.label).sum())
                record['validation_brier']=float(np.mean((probability-vr.label)**2))
                metric=(record['validation_errors'],record['validation_brier'])
                if best is None or metric<best:best=metric;chosen=payload;selected=update
            else:chosen=payload;selected=update
            curve.append(record);print('decision value '+json.dumps(record),flush=True)
    chosen.update(selected_updates=selected,curve=curve)
    return chosen


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',default='runs/native_roi_20261202')
    parser.add_argument('--updates',type=int,default=800)
    args=parser.parse_args()
    run=ROOT/args.run
    torch.set_num_threads(4)
    parent=joblib.load(run/'request-models.joblib')
    protocol=json.loads((run/'request-training-summary.json').read_text())
    table=pd.read_csv(ROOT/protocol.get('manifest_path','data/prepared/native_roi_20261202/manifest.csv'),keep_default_na=False,low_memory=False)
    index=pd.read_csv(run/'evidence-index.csv',keep_default_na=False)
    with np.load(run/'evidence.npz') as f:data={key:f[key].astype(np.float32) for key in f.files}
    table['evidence_index']=table.sha256.map({key:i for i,key in enumerate(index.sha256)})
    features=feature_inputs(data,parent['pca'],parent['quality_head'])
    val=table[table.role.eq('validation')].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    ids=val.evidence_index.to_numpy();x=features[ids];observed=subset(data,ids)
    inner,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(val,groups=val.related_group))
    rows=val.iloc[inner].reset_index(drop=True)
    raw=parent['readers'].get('raw_fixed',False)
    teacher=crossfit_readers(subset(observed,inner),rows,raw)
    reader=fit_readers(subset(observed,inner),rows,raw)
    p=predict_readers(reader,subset(observed,hold))
    cfg=protocol['selected_risk']
    initial=fit_values(x[inner],teacher,rows,cfg['leaves'],cfg['minimum'],mode=cfg.get('mode','absolute_gain'))
    inner_base=values(initial,x[inner])[:,[1,0]]
    hold_base=values(initial,x[hold])[:,[1,0]]
    model=fit(x[inner],inner_base,teacher,rows,args.updates,(x[hold],hold_base,p,val.iloc[hold].reset_index(drop=True)))
    chosen_updates=model['selected_updates'];selection=model['curve']
    teacher=crossfit_readers(observed,val,raw)
    base=values(parent['request'],x)[:,[1,0]]
    model=fit(x,base,teacher,val,chosen_updates)
    joblib.dump(model,run/'decision-value.joblib')
    totals=[];paired=[]
    used=set(table.loc[table.role.isin(['train','validation']),'actual_source_sha256'])
    for scope in ['publication_evaluation','disease_evaluation']:
        rows=table[table.role.eq(scope)&~table.actual_source_sha256.isin(used)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
        ids=rows.evidence_index.to_numpy()
        p=predict_readers(parent['readers'],subset(data,ids))[:,[0,2,1]]
        baseline=values(parent['request'],features[ids])[:,[1,0]]
        gain=forecast(model,features[ids],baseline)
        y=rows.label.to_numpy()
        for c,b in [(.3,.1),(.6,.1),(.6,.3),(.6,.6),(1,.1),(1,.3),(1,.6)]:
            predictions={}
            for name,score in [('decision_loss',gain),('pointwise_value',baseline)]:
                state=allocate_resolution(score,int(np.ceil(c*len(rows))),int(np.ceil(b*len(rows))))
                prediction=p[np.arange(len(rows)),state]
                predictions[name]=prediction
                totals.append(dict(scope=scope,policy=name,read_fraction=c,native_fraction=b,images=len(rows),
                    reader_calls=int((state>0).sum()),native_requests=int((state==2).sum()),**metrics(prediction,y)))
            delta=((predictions['decision_loss']>.5)!=y).astype(int)-((predictions['pointwise_value']>.5)!=y).astype(int)
            paired.append(dict(scope=scope,read_fraction=c,native_fraction=b,errors_delta=int(delta.sum()),
                **paired_difference(delta,rows.related_group.to_numpy(),2000,20261202)))
        print(scope,'decision loss complete',flush=True)
    summary=dict(status='complete',selected_updates=chosen_updates,selection=selection,totals=totals,paired=paired,
        method='SPO+ structured loss for the same call/native-packet assignment; neural residual on the shared pointwise gain forecasts',
        training='internal selection on photo association groups; no external evaluation labels used for fitting')
    (run/'decision-evaluation-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
