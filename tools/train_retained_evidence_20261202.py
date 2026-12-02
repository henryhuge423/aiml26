"""Cross-fit a memory gate, then learn absolute risks of retained-evidence actions."""
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS','4')
import joblib
import numpy as np
from sklearn.model_selection import GroupShuffleSplit,GroupKFold
import torch
from training.data import sha256
from training.retained_evidence import (STATES,OLD_PAID,RetentionGate,gate_inputs,retained_probabilities,
    policy_inputs,terminal_risks,TerminalRiskNet,predict_risk_values,allocate)
from tools.train_joint_evidence_20261202 import RUN,load_data,reader_probabilities,weight_rows,subset

OUT=RUN/'retained'


def fit_gate(x,primary,pair,rows,seed,updates,validation=None):
    torch.manual_seed(seed)
    flat=x.reshape(-1,x.shape[-1])
    mean=flat.mean(0)
    scale=flat.std(0).clip(.05)
    inputs=torch.from_numpy(((flat-mean)/scale).astype(np.float32))
    current=np.stack([primary[:,STATES[state][0]] for state in OLD_PAID],axis=1).ravel()
    old=np.stack([pair[:,STATES[state][1]] for state in OLD_PAID],axis=1).ravel()
    labels=np.repeat(rows.label.to_numpy(),len(OLD_PAID)).astype(np.float32)
    tensors=[torch.from_numpy(a.astype(np.float32)) for a in [current,old,labels]]
    weights=np.repeat(weight_rows(rows)/len(OLD_PAID),len(OLD_PAID))
    rng=np.random.default_rng(seed)
    network=RetentionGate(inputs.shape[-1])
    optimizer=torch.optim.AdamW(network.parameters(),lr=1e-3,weight_decay=1e-2)
    best=None
    selected=updates
    chosen=None
    curve=[]
    for update in range(1,updates+1):
        ids=rng.choice(len(inputs),512,replace=True,p=weights)
        network.train()
        weight=network(inputs[ids]).sigmoid()
        probability=weight*tensors[1][ids]+(1-weight)*tensors[0][ids]
        loss=(probability-tensors[2][ids]).square().mean()
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
        if update%200==0 or update==updates:
            state={key:value.detach().clone() for key,value in network.state_dict().items()}
            record=dict(update=update,loss=float(loss.item()))
            if validation is not None:
                vx,vprimary,vpair,vlabels=validation
                tx=torch.from_numpy(((vx.reshape(-1,vx.shape[-1])-mean)/scale).astype(np.float32))
                with torch.inference_mode():
                    w=network(tx).sigmoid().numpy().reshape(vx.shape[:2])
                c=np.stack([vprimary[:,STATES[s][0]] for s in OLD_PAID],axis=1)
                old=np.stack([vpair[:,STATES[s][1]] for s in OLD_PAID],axis=1)
                p=w*old+(1-w)*c
                score=float(np.mean((p-vlabels[:,None])**2))
                record['validation_brier']=score
                if best is None or score<best:
                    best=score
                    chosen=state
                    selected=update
            else:chosen=state
            curve.append(record)
    return dict(mean=mean,scale=scale,states=[chosen],selected_updates=selected,curve=curve)


def crossfit_gate(data,primary,pair,secondary,rows,pca,updates):
    probability=np.empty((len(rows),len(STATES)),dtype=np.float32)
    for fold,(train,valid) in enumerate(GroupKFold(n_splits=3).split(rows,groups=rows.related_group)):
        x=gate_inputs(subset(data,train),primary[train],pair[train],secondary[train],pca)
        fitted=fit_gate(x,primary[train],pair[train],rows.iloc[train].reset_index(drop=True),20261202+fold,updates)
        probability[valid]=retained_probabilities(fitted,subset(data,valid),primary[valid],pair[valid],secondary[valid],pca)
    return probability


def metrics(values,probability,table,mode='joint',order=None):
    errors=0
    brier=0
    for _,group in table.groupby(['domain','source']):
        ids=group.index.to_numpy()
        states,_,_,_=allocate(values[ids],int(np.ceil(.6*len(ids))),int(np.ceil(.6*len(ids))),mode,order)
        p=probability[ids,states]
        y=table.label.to_numpy()[ids]
        errors+=int(((p>.5)!=y).sum())
        brier+=float(((p-y)**2).sum())
    return dict(errors=errors,brier=brier/len(table))


def fit_risks(inputs,targets,rows,seed,updates,validation=None):
    torch.manual_seed(seed)
    flat=inputs.reshape(-1,inputs.shape[-1])
    mean=flat.mean(0)
    scale=flat.std(0).clip(.05)
    x=torch.from_numpy(((flat-mean)/scale).astype(np.float32))
    y=torch.from_numpy((targets.reshape(-1,8)/1.1).astype(np.float32))
    weight=np.repeat(weight_rows(rows)/len(STATES),len(STATES))
    rng=np.random.default_rng(seed)
    network=TerminalRiskNet(inputs.shape[-1])
    optimizer=torch.optim.AdamW(network.parameters(),lr=3e-4,weight_decay=1e-3)
    selected=updates
    best=None
    chosen=None
    curve=[]
    for update in range(1,updates+1):
        ids=rng.choice(len(x),256,replace=True,p=weight)
        network.train()
        prediction=network(x[ids])
        loss=torch.nn.functional.binary_cross_entropy_with_logits(prediction,y[ids])
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(network.parameters(),5)
        optimizer.step()
        if update%200==0 or update==updates:
            state={key:value.detach().clone() for key,value in network.state_dict().items()}
            payload=dict(mean=mean,scale=scale,states=[state])
            record=dict(update=update,loss=float(loss.item()))
            if validation is not None:
                vx,vprob,vrows=validation
                value=predict_risk_values(payload,vx)
                record.update(metrics(value,vprob,vrows))
                record['factorized']=metrics(value,vprob,vrows,'factorized')
                record['camera_first']=metrics(value,vprob,vrows,'greedy','camera_first')
                record['reader_first']=metrics(value,vprob,vrows,'greedy','reader_first')
                criterion=(record['errors'],record['brier'])
                if best is None or criterion<best:
                    best=criterion
                    chosen=state
                    selected=update
            else:chosen=state
            curve.append(record)
            print('retained risks '+json.dumps(record),flush=True)
    return dict(mean=mean,scale=scale,states=[chosen],selected_updates=selected,curve=curve)


def main():
    torch.set_num_threads(4)
    OUT.mkdir(exist_ok=True)
    rows,data=load_data(RUN/'scenario-index-policy_train.csv')
    inner,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(rows,groups=rows.related_group))
    prototype=joblib.load(RUN/'internal-current_only.joblib')
    primary,pair,secondary=reader_probabilities(prototype['readers'],data)
    pca=prototype['pca']
    x=gate_inputs(data,primary,pair,secondary,pca)
    gate=fit_gate(x[inner],primary[inner],pair[inner],rows.iloc[inner].reset_index(drop=True),20261202,1200,
        validation=(x[hold],primary[hold],pair[hold],rows.label.to_numpy()[hold]))
    joblib.dump(dict(gate=gate,readers=prototype['readers'],pca=pca),OUT/'internal-gate.joblib')
    selected_gate=gate['selected_updates']
    internal_probability=crossfit_gate(subset(data,inner),primary[inner],pair[inner],secondary[inner],
        rows.iloc[inner].reset_index(drop=True),pca,selected_gate)
    validation_probability=retained_probabilities(gate,subset(data,hold),primary[hold],pair[hold],secondary[hold],pca)
    train_inputs=policy_inputs(subset(data,inner),primary[inner],pair[inner],secondary[inner],internal_probability,pca)
    validation_inputs=policy_inputs(subset(data,hold),primary[hold],pair[hold],secondary[hold],validation_probability,pca)
    target=terminal_risks(internal_probability,rows.label.to_numpy()[inner])
    risk=fit_risks(train_inputs,target,rows.iloc[inner].reset_index(drop=True),20261202,2400,
        validation=(validation_inputs,validation_probability,rows.iloc[hold].reset_index(drop=True)))
    joblib.dump(dict(payload=risk,gate=gate,readers=prototype['readers'],pca=pca),OUT/'internal-risk.joblib')
    selected_risk=risk['selected_updates']
    readers=joblib.load(RUN/'readers.joblib')
    primary,pair,secondary=reader_probabilities(readers['calibrators'],data)
    pca=readers['pca']
    x=gate_inputs(data,primary,pair,secondary,pca)
    fits=[fit_gate(x,primary,pair,rows,seed,selected_gate) for seed in [20261202,20261203,20261204]]
    gate_full={key:fits[0][key] for key in ['mean','scale']}
    gate_full['states']=[fit['states'][0] for fit in fits]
    joblib.dump(gate_full,OUT/'gate.joblib')
    probability=crossfit_gate(data,primary,pair,secondary,rows,pca,selected_gate)
    inputs=policy_inputs(data,primary,pair,secondary,probability,pca)
    target=terminal_risks(probability,rows.label.to_numpy())
    risks=[fit_risks(inputs,target,rows,seed,selected_risk) for seed in [20261202,20261203,20261204]]
    payload={key:risks[0][key] for key in ['mean','scale']}
    payload['states']=[fit['states'][0] for fit in risks]
    joblib.dump(payload,OUT/'risks.joblib')
    summary=dict(status='complete',states=len(STATES),selected_gate_updates=selected_gate,selected_risk_updates=selected_risk,
        gate_curve=gate['curve'],risk_curve=risk['curve'],gate_teacher='three-fold association-group out-of-fold probabilities',
        diagnostic_function='no paid reader: primary; current paid reader: fixed pair; old paid reader: trained convex combination with current primary',
        risk_function='predict absolute current and terminal error + 0.1 Brier, then take risk differences',evaluation_used_for_fitting=False,
        artifacts={name:sha256(OUT/name) for name in ['gate.joblib','risks.joblib']})
    (OUT/'training-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':
    main()
