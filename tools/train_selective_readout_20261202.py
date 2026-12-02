"""Learn a symmetric paid-readout decoder and a conditional diagnostic-risk predictor."""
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
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupShuffleSplit,GroupKFold
import torch
from training.selective_readout import SharedReadout,decoder_inputs,decode,risk_inputs,select_reads
from tools.train_joint_evidence_20261202 import load_data,weight_rows,logits
from training.data import sha256

RUN=ROOT/'runs/selective_readout_20261202/prototype'
READERS=ROOT/'runs/joint_evidence_20261202/readers.joblib'


def pairs_from_states(table,data):
    detail=joblib.load(ROOT/'runs/publication_acquisition_20261201/detail_tree.joblib')
    x=data['features'][:,0]
    gain=np.mean([np.column_stack([head.predict(x) for head in heads]) for heads in detail['models']],axis=0)
    action=np.argmax(gain,axis=1)
    states=1<<action
    ids=np.arange(len(table))
    pairs={key:np.stack([value[:,0],value[ids,states]],axis=1) for key,value in data.items() if key in ['features','embeddings','primary_scores','secondary_scores']}
    return pairs,action


def pair_information(readers,pairs):
    shape=pairs['primary_scores'].shape
    primary=readers['calibrators']['primary'].predict_proba(logits(pairs['primary_scores']).reshape(-1,1))[:,1].reshape(shape)
    secondary=readers['calibrators']['secondary'].predict_proba(logits(pairs['secondary_scores']).reshape(-1,1))[:,1].reshape(shape)
    embedding=readers['pca'].transform(pairs['embeddings'].reshape(-1,1280)).reshape(*shape,-1)
    views=np.concatenate([pairs['features'],embedding],axis=-1)
    return views.astype(np.float32),primary.astype(np.float32),secondary.astype(np.float32)


def fit_decoder(views,primary,secondary,rows,seed,updates,validation=None):
    torch.manual_seed(seed)
    features,probability,mask=decoder_inputs(views,primary,secondary)
    valid=features[mask]
    mean=valid.mean(0)
    scale=valid.std(0).clip(.05)
    inputs=torch.from_numpy(((features-mean)/scale).reshape(-1,4,features.shape[-1]).astype(np.float32))
    p=torch.from_numpy(probability.reshape(-1,4))
    m=torch.from_numpy(mask.reshape(-1,4))
    labels=torch.from_numpy(np.repeat(rows.label.to_numpy(),4).astype(np.float32))
    weights=np.repeat(weight_rows(rows)/4,4)
    network=SharedReadout(features.shape[-1])
    optimizer=torch.optim.AdamW(network.parameters(),lr=1e-3,weight_decay=1e-2)
    rng=np.random.default_rng(seed)
    best=None
    chosen=None
    selected=updates
    curve=[]
    for update in range(1,updates+1):
        ids=rng.choice(len(inputs),512,replace=True,p=weights)
        network.train()
        prediction=network(inputs[ids],p[ids],m[ids])
        loss=(prediction-labels[ids]).square().mean()
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
        if update%200==0 or update==updates:
            state={key:value.detach().clone() for key,value in network.state_dict().items()}
            payload=dict(mean=mean,scale=scale,states=[state])
            record=dict(update=update,loss=float(loss.item()))
            if validation is not None:
                vv,vp,vs,vr=validation
                prediction=decode(payload,vv,vp,vs)
                score=float(np.mean((prediction-vr.label.to_numpy()[:,None])**2))
                record['validation_brier']=score
                if best is None or score<best:
                    best=score
                    chosen=state
                    selected=update
            else:chosen=state
            curve.append(record)
    return dict(mean=mean,scale=scale,states=[chosen],selected_updates=selected,curve=curve)


def decoder_crossfit(views,primary,secondary,rows,updates):
    result=np.empty((len(rows),4),dtype=np.float32)
    for fold,(train,hold) in enumerate(GroupKFold(n_splits=3).split(rows,groups=rows.related_group)):
        model=fit_decoder(views[train],primary[train],secondary[train],rows.iloc[train].reset_index(drop=True),20261202+fold,updates)
        result[hold]=decode(model,views[hold],primary[hold],secondary[hold])
    return result


def fit_risk(inputs,probability,rows,leaves,minimum):
    x=inputs.reshape(-1,inputs.shape[-1])
    y=rows.label.to_numpy()[:,None]
    target=((probability>.5)!=y).astype(np.float32)+.1*(probability-y)**2
    weights=np.repeat(weight_rows(rows)*len(rows),4)
    model=HistGradientBoostingRegressor(max_iter=200,max_leaf_nodes=leaves,min_samples_leaf=minimum,
        l2_regularization=10,early_stopping=False,random_state=20261202)
    model.fit(x,target.ravel(),sample_weight=weights)
    return model


def forecast(model,inputs):
    return model.predict(inputs.reshape(-1,inputs.shape[-1])).reshape(inputs.shape[:2]).clip(0,1.1)


def policy_metrics(predicted,probability,rows,rule='learned'):
    result=[]
    for fraction in [.3,.6,1]:
        errors=0
        for _,group in rows.groupby(['domain','source']):
            ids=group.index.to_numpy()
            state,_,_=select_reads(predicted[ids],int(np.ceil(fraction*len(ids))),rule)
            p=probability[ids,state]
            errors+=int(((p>.5)!=rows.label.to_numpy()[ids]).sum())
        result.append(dict(fraction=fraction,errors=errors))
    return result


def main():
    torch.set_num_threads(4)
    RUN.mkdir(parents=True,exist_ok=True)
    table,data=load_data(ROOT/'runs/joint_evidence_20261202/scenario-index-policy_train.csv')
    pairs,action=pairs_from_states(table,data)
    readers=joblib.load(READERS)
    views,primary,secondary=pair_information(readers,pairs)
    inner,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(table,groups=table.related_group))
    decoder=fit_decoder(views[inner],primary[inner],secondary[inner],table.iloc[inner].reset_index(drop=True),20261202,1200,
        validation=(views[hold],primary[hold],secondary[hold],table.iloc[hold].reset_index(drop=True)))
    updates=decoder['selected_updates']
    training_probability=decoder_crossfit(views[inner],primary[inner],secondary[inner],table.iloc[inner].reset_index(drop=True),updates)
    validation_probability=decode(decoder,views[hold],primary[hold],secondary[hold])
    inputs=risk_inputs(views,primary)
    records=[]
    best=None
    for leaves,minimum in [(15,40),(31,40),(15,80)]:
        risk=fit_risk(inputs[inner],training_probability,table.iloc[inner].reset_index(drop=True),leaves,minimum)
        predicted=forecast(risk,inputs[hold])
        result=policy_metrics(predicted,validation_probability,table.iloc[hold].reset_index(drop=True))
        record=dict(leaves=leaves,minimum=minimum,policies=result,latest=policy_metrics(predicted,validation_probability,table.iloc[hold].reset_index(drop=True),'latest'))
        records.append(record)
        score=sum(r['errors'] for r in result)
        if best is None or score<best:
            best=score
            selected=(leaves,minimum)
            joblib.dump(dict(risk=risk,decoder=decoder),RUN/'internal-best.joblib')
        print('readout selection '+json.dumps(record),flush=True)
    fits=[fit_decoder(views,primary,secondary,table,seed,updates) for seed in [20261202,20261203,20261204]]
    decoder_full={key:fits[0][key] for key in ['mean','scale']}
    decoder_full['states']=[fit['states'][0] for fit in fits]
    probability=decoder_crossfit(views,primary,secondary,table,updates)
    risk=fit_risk(inputs,probability,table,*selected)
    joblib.dump(dict(decoder=decoder_full,risk=risk,readers=readers),RUN/'models.joblib')
    summary=dict(status='complete',images=int(table.sample_id.nunique()),episodes=len(table),
        selected_decoder_updates=updates,selected_risk=dict(leaves=selected[0],minimum=selected[1]),
        decoder_curve=decoder['curve'],risk_selection=records,decoder_teacher='three-fold photo-association-group out-of-fold probabilities',
        shared_decoder='permutation-invariant convex posterior bank; same cheap B0 observations for old/new R50 choice',
        risk_features='only both observed B0 descriptors and selected frame, no uncomputed R50 scores',
        evaluation_used_for_fitting=False,artifact_sha256=sha256(RUN/'models.joblib'))
    (RUN/'training-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
