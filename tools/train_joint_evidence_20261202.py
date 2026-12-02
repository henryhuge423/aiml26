"""Fit shared immediate and cross-action values on two fixed diagnostic readers."""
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
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
import torch
from training.data import sha256
from training.joint_evidence import JointValueNet,observed_inputs,action_targets,predict_values,allocate_joint,loss_grid

RUN=ROOT/'runs/joint_evidence_20261202'


def write(name,value):
    (RUN/name).write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')


def load_data(path):
    table=pd.read_csv(path,keep_default_na=False)
    data={key:[] for key in ['embeddings','features','quality','primary_scores','secondary_scores']}
    for cache in table.cache:
        with np.load(ROOT/cache) as values:
            for key in data:
                data[key].append(values[key])
    return table,{key:np.stack(value).astype(np.float32) for key,value in data.items()}


def subset(data,ids):
    return {key:value[ids] for key,value in data.items()}


def weight_rows(table):
    counts=table.groupby(['source','label']).size().to_dict()
    w=np.array([1/np.sqrt(counts[(r.source,r.label)]) for r in table.itertuples()])
    return w/w.sum()


def logits(scores):
    return np.log(np.clip(scores,1e-5,1-1e-5)/np.clip(1-scores,1e-5,1-1e-5))


def fit_readers(data,table):
    first=logits(data['primary_scores']).ravel()
    second=logits(data['secondary_scores']).ravel()
    y=np.repeat(table.label.to_numpy(),8)
    w=np.repeat(weight_rows(table)*len(table),8)
    models={}
    for name,x in [('primary',first[:,None]),('secondary',second[:,None]),('pair',np.column_stack([first,second]))]:
        model=LogisticRegression(C=1,max_iter=500)
        model.fit(x,y,sample_weight=w)
        models[name]=model
    return models


def reader_probabilities(models,data):
    first=logits(data['primary_scores']).ravel()
    second=logits(data['secondary_scores']).ravel()
    primary=models['primary'].predict_proba(first[:,None])[:,1].reshape(-1,8)
    secondary=models['secondary'].predict_proba(second[:,None])[:,1].reshape(-1,8)
    pair=models['pair'].predict_proba(np.column_stack([first,second]))[:,1].reshape(-1,8)
    return primary,pair,secondary


def outcomes(primary,pair,table,values,mode=True):
    loss=loss_grid(primary,pair,table.label.to_numpy())
    calls=np.stack([primary,pair],axis=-1).reshape(-1,16)>.5
    results=[]
    for (domain,source),group in table.groupby(['domain','source']):
        ids=group.index.to_numpy()
        states,r,c,_=allocate_joint(values[ids],int(np.ceil(.6*len(ids))),int(np.ceil(.6*len(ids))),joint=mode)
        selected=loss[ids,states]
        results.append(dict(domain=domain,source=source,images=len(ids),risk=float(selected.mean()),
            errors=int((calls[ids,states]!=table.label.to_numpy()[ids]).sum())))
    return dict(error_rate=sum(r['errors'] for r in results)/len(table),risk=float(np.average([r['risk'] for r in results],weights=[r['images'] for r in results])),sources=results)


def fit_net(x,target,table,seed,updates,validation=None):
    torch.manual_seed(seed)
    flat=x.reshape(-1,x.shape[-1])
    targets=target.reshape(-1,8)
    mean=flat.mean(0)
    scale=flat.std(0).clip(.05)
    tm=targets.mean(0)
    ts=targets.std(0).clip(.05)
    inputs=torch.from_numpy(((flat-mean)/scale).astype(np.float32))
    labels=torch.from_numpy(((targets-tm)/ts).astype(np.float32))
    weights=np.repeat(weight_rows(table)/16,16)
    rng=np.random.default_rng(seed)
    net=JointValueNet(flat.shape[1])
    optimizer=torch.optim.AdamW(net.parameters(),lr=4e-4,weight_decay=1e-3)
    best=None
    selected=updates
    chosen=None
    curve=[]
    for update in range(1,updates+1):
        ids=rng.choice(len(inputs),256,replace=True,p=weights)
        net.train()
        pred=net(inputs[ids])
        loss=torch.nn.functional.mse_loss(pred[:,:7],labels[ids,:7])+.2*torch.nn.functional.mse_loss(pred[:,7],labels[ids,7])
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(),5)
        optimizer.step()
        if update%200==0 or update==updates:
            state={key:value.detach().clone() for key,value in net.state_dict().items()}
            entry=dict(update=update,loss=float(loss.item()))
            payload=dict(mean=mean,scale=scale,target_mean=tm,target_scale=ts,states=[state])
            if validation is not None:
                vx,vtable,primary,pair=validation
                value=predict_values(payload,vx)
                metrics=outcomes(primary,pair,vtable,value)
                entry.update(error_rate=metrics['error_rate'],risk=metrics['risk'])
                criterion=(metrics['error_rate'],metrics['risk'])
                if best is None or criterion<best:
                    best=criterion
                    selected=update
                    chosen=state
            else:
                chosen=state
            curve.append(entry)
            print(f'value seed={seed} '+json.dumps(entry),flush=True)
    return dict(mean=mean,scale=scale,target_mean=tm,target_scale=ts,state=chosen,selected_updates=selected,curve=curve)


def mechanism(primary,pair,table):
    loss=loss_grid(primary,pair,table.label.to_numpy())
    target=action_targets(primary,pair,table.label.to_numpy())
    interaction=target[:,0,4:7]-target[:,0,:3]-target[:,0,3,None]
    return dict(initial_primary_errors=int(((primary[:,0]>.5)!=table.label.to_numpy()).sum()),
        initial_pair_errors=int(((pair[:,0]>.5)!=table.label.to_numpy()).sum()),
        second_reader_corrects=int((((primary[:,0]>.5)!=table.label.to_numpy())&((pair[:,0]>.5)==table.label.to_numpy())).sum()),
        second_reader_introduces=int((((primary[:,0]>.5)==table.label.to_numpy())&((pair[:,0]>.5)!=table.label.to_numpy())).sum()),
        positive_cross_interaction_episodes=int((interaction.max(1)>.05).sum()),episodes=len(table),
        mean_max_interaction=float(interaction.max(1).mean()))


def main():
    global RUN
    parser=argparse.ArgumentParser()
    parser.add_argument('--smoke',action='store_true')
    parser.add_argument('--updates',type=int,default=2000)
    args=parser.parse_args()
    if args.smoke:
        RUN=RUN/'smoke'
        args.updates=200
    torch.set_num_threads(4)
    started=time.time()
    table,data=load_data(RUN/'scenario-index-policy_train.csv')
    inner,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(table,groups=table.related_group))
    calibrators=fit_readers(subset(data,inner),table.iloc[inner].reset_index(drop=True))
    primary,pair,secondary=reader_probabilities(calibrators,data)
    pca=PCA(n_components=min(32,len(inner)*8),svd_solver='randomized',random_state=20261202)
    pca.fit(data['embeddings'][inner].reshape(-1,1280))
    selected={}
    curves={}
    for name,response in [('response',True),('current_only',False)]:
        x=observed_inputs(data,pca,primary,pair,secondary,response)
        target=action_targets(primary,pair,table.label.to_numpy())
        fit=fit_net(x[inner],target[inner],table.iloc[inner].reset_index(drop=True),20261202,args.updates,
            validation=(x[hold],table.iloc[hold].reset_index(drop=True),primary[hold],pair[hold]))
        selected[name]=fit['selected_updates']
        curves[name]=fit['curve']
    write('selection-summary.json',dict(selected_updates=selected,curves=curves,training_images=int(table.iloc[inner].sample_id.nunique()),
        validation_images=int(table.iloc[hold].sample_id.nunique()),criterion='pooled error rate, then smoothed diagnostic risk at 0.6 capture and 0.6 reader capacity'))
    calibrators=fit_readers(data,table)
    pca.fit(data['embeddings'].reshape(-1,1280))
    primary,pair,secondary=reader_probabilities(calibrators,data)
    write('training-mechanism.json',mechanism(primary,pair,table))
    joblib.dump(dict(calibrators=calibrators,pca=pca),RUN/'readers.joblib')
    for name,response in [('response',True),('current_only',False)]:
        x=observed_inputs(data,pca,primary,pair,secondary,response)
        target=action_targets(primary,pair,table.label.to_numpy())
        fits=[fit_net(x,target,table,seed,selected[name]) for seed in [20261202,20261203,20261204]]
        first=fits[0]
        # All seeds see the same data and therefore share normalization.
        payload={key:first[key] for key in ['mean','scale','target_mean','target_scale']}
        payload.update(states=[fit['state'] for fit in fits],response=response)
        joblib.dump(payload,RUN/f'values-{name}.joblib')
    write('training-summary.json',dict(status='complete',policy_images=int(table.sample_id.nunique()),episodes=len(table),
        reader_calibration='train-source weighted logistic calibration for primary and fixed two-reader function',
        selected_updates=selected,seeds=[20261202,20261203,20261204],elapsed_seconds=time.time()-started,
        target='classification error + 0.1 Brier; immediate actions, direct capture-then-reader gain, recoverable risk',
        evaluation_used_for_fitting=False,artifacts={name:sha256(RUN/name) for name in ['readers.joblib','values-response.joblib','values-current_only.joblib']}))


if __name__=='__main__':
    main()
