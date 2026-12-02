"""Internal, label-informed mechanism analysis; not a deployable acquisition policy."""
import json
import os
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS','4')
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit
import torch
from tools.train_joint_evidence_20261202 import reader_probabilities
from training.joint_evidence import observed_inputs,action_targets,predict_values,allocate_joint,loss_grid


def count_by_domain(table,mask):
    return {domain:int(mask[table.domain.eq(domain).to_numpy()].sum()) for domain in sorted(table.domain.unique())}


def replay(values,primary,pair,table,retake_fraction,read_fraction,joint,order=None):
    probabilities=np.stack([primary,pair],axis=-1).reshape(-1,16)
    loss=loss_grid(primary,pair,table.label.to_numpy())
    rows=[]
    decisions=[]
    for (domain,source),group in table.groupby(['domain','source']):
        ids=group.index.to_numpy()
        r_budget=int(np.ceil(retake_fraction*len(ids)))
        c_budget=int(np.ceil(read_fraction*len(ids)))
        states,r,c,steps=allocate_joint(values[ids],r_budget,c_budget,joint=joint,order=order)
        calls=probabilities[ids,states]>.5
        labels=table.label.to_numpy()[ids]
        rows.append(dict(domain=domain,source=source,episodes=len(ids),errors=int((calls!=labels).sum()),
            risk=float(loss[ids,states].sum()),retakes=int(r.sum()),reader_calls=int(c.sum()),
            bundles=sum(rr==cc==1 for _,_,rr,cc,_,_ in steps)))
        for local,state,call in zip(range(len(ids)),states,calls):
            row=table.iloc[ids[local]]
            decisions.append(dict(sample_id=row.sample_id,domain=row.domain,source=row.source,
                state=int(state),call=bool(call),label=int(row.label),error=int(call!=row.label)))
    return dict(errors=sum(r['errors'] for r in rows),risk=sum(r['risk'] for r in rows)/len(table),
        retakes=sum(r['retakes'] for r in rows),reader_calls=sum(r['reader_calls'] for r in rows),
        bundles=sum(r['bundles'] for r in rows),sources=rows),decisions


def main():
    torch.set_num_threads(4)
    started=time.time()
    run=ROOT/'runs/joint_evidence_20261202'
    table=pd.read_csv(run/'scenario-index-policy_train.csv',keep_default_na=False)
    _,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(table,groups=table.related_group))
    table=table.iloc[hold].reset_index(drop=True)
    arrays={key:[] for key in ['embeddings','features','quality','primary_scores','secondary_scores']}
    for row in table.itertuples():
        with np.load(ROOT/row.cache) as values:
            for key in arrays:
                arrays[key].append(values[key])
    data={key:np.stack(value).astype(np.float32) for key,value in arrays.items()}
    internal=joblib.load(run/'internal-current_only.joblib')
    primary,pair,secondary=reader_probabilities(internal['readers'],data)
    inputs=observed_inputs(data,internal['pca'],primary,pair,secondary,False)
    prediction=predict_values(internal['payload'],inputs)
    target=action_targets(primary,pair,table.label.to_numpy())
    delta=target[:,:,4:7].copy()
    for state in range(16):
        delta[:,state]-=target[:,state,:3]+target[:,2*(state//2),3,None]
    camera=target[:,0,:3]
    reader=target[:,0,3,None]
    together=target[:,0,4:7]
    interaction=delta[:,0]
    positive=(interaction>1e-7)
    actionable=positive&(together>np.maximum(np.maximum(camera,reader),0)+1e-7)
    best_single=np.maximum(np.maximum(camera.max(1),reader[:,0]),0)
    price_actionable=(together/2>best_single[:,None]+1e-7)&positive
    strong=interaction>.05
    strong_actionable=strong&actionable
    strong_price_actionable=strong&price_actionable
    masks=dict(positive_interaction=positive.any(1),strong_positive_interaction=strong.any(1),
        positive_and_joint_beats_own_camera_reader_or_stop=actionable.any(1),
        strong_positive_and_joint_beats_own_camera_reader_or_stop=strong_actionable.any(1),
        positive_and_price_adjusted_joint_beats_best_single_or_stop=price_actionable.any(1),
        strong_positive_and_price_adjusted_joint_beats_best_single_or_stop=strong_price_actionable.any(1))
    mechanisms={key:dict(episodes=int(mask.sum()),unique_photographs=int(table.loc[mask,'sample_id'].nunique()),
        by_domain=count_by_domain(table,mask)) for key,mask in masks.items()}
    shared_true_delta=prediction.copy()
    shared_positive_delta=prediction.copy()
    for state in range(16):
        additive=prediction[:,state,:3]+prediction[:,2*(state//2),3,None]
        shared_true_delta[:,state,4:7]=additive+delta[:,state]
        shared_positive_delta[:,state,4:7]=additive+np.maximum(delta[:,state],0)
    comparisons=[]
    all_decisions=[]
    settings=[(.1,.1),(.3,.3),(.6,.6),(.6,.1),(.1,.6)]
    policies=[('learned_joint',prediction,True,None,False),
        ('shared_additive',prediction,'additive',None,False),
        ('shared_immediate',prediction,False,None,False),
        ('capture_then_read',prediction,False,'capture_then_read',False),
        ('true_delta_shared_immediate',shared_true_delta,True,None,True),
        ('true_positive_delta_shared_immediate',shared_positive_delta,True,None,True),
        ('true_immediate_greedy',target,False,None,True),
        ('true_joint_greedy',target,True,None,True)]
    for retakes,reads in settings:
        for name,values,joint,order,oracle in policies:
            metrics,decisions=replay(values,primary,pair,table,retakes,reads,joint,order)
            comparisons.append(dict(policy=name,retake_fraction=retakes,read_fraction=reads,
                label_informed_diagnostic_only=oracle,**metrics))
            if retakes==reads==.6:
                all_decisions.extend([dict(policy=name,**row) for row in decisions])
        print(f'diagnostics R={retakes} C={reads} complete',flush=True)
    summary=dict(scope='567 internally held-out photographs; 1134 shared-photo episodes; no GPU inference',
        internal_artifact='runs/joint_evidence_20261202/internal-current_only.joblib',
        split_seed=20261202,episodes=len(table),unique_photographs=int(table.sample_id.nunique()),
        definition='true delta matches additive baseline: G_AR(s,a)-G_A(s,a)-G_R(unread current camera state)',
        price_definition='at equal initial remaining budgets compare G_AR/2 against all camera actions, current reader and stop',
        mechanism=mechanisms,comparisons=comparisons,
        diagnostic_limit='true-delta and true-immediate/joint policies use held-out labels and are not deployable; true-greedy is not an exact global optimizer',
        elapsed_seconds=time.time()-started)
    out=ROOT/'docs/research/innovation-review-20261202.diagnostics.json'
    out.write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    pd.DataFrame(all_decisions).to_csv(ROOT/'docs/research/innovation-review-20261202.diagnostic-decisions.csv',index=False)
    print(json.dumps(summary['mechanism'],indent=2))
    print(json.dumps([{key:row[key] for key in ['policy','errors','risk','retakes','reader_calls','bundles']} for row in comparisons if row['retake_fraction']==row['read_fraction']==.6],indent=2))


if __name__=='__main__':
    main()
