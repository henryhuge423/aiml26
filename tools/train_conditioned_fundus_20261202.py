"""Learn shared local diagnostic updates using all global/local training representations."""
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
import torch
from training.conditioned_fundus import ConditionedFundus
from tools.evaluate_native_roi_20261202 import feature_inputs,weights,logits
from tools.evaluate_native_roi_20261202 import metrics
from training.data import sha256


def predict(network,global_x,local_x,primary_logit):
    network.eval()
    results=[]
    with torch.inference_mode():
        for start in range(0,len(global_x),2048):
            gx=torch.from_numpy(global_x[start:start+2048])
            lx=torch.from_numpy(local_x[start:start+2048])
            g=torch.from_numpy(primary_logit[start:start+2048])
            p0=network(gx,lx[:,0],g,torch.zeros(len(g))).sigmoid()
            pn=network(gx,lx[:,0],g,torch.ones(len(g))).sigmoid()
            pl=network(gx,lx[:,1],g,torch.ones(len(g))).sigmoid()
            results.append(torch.stack([p0,pn,pl],dim=1).numpy())
    return np.concatenate(results)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--wait',action='store_true')
    parser.add_argument('--updates',type=int,default=1600)
    parser.add_argument('--base',default='runs/native_roi_20261202/refined')
    parser.add_argument('--run',default='runs/native_roi_20261202/conditioned')
    args=parser.parse_args()
    base=ROOT/args.base
    run=ROOT/args.run
    run.mkdir(parents=True,exist_ok=True)
    if args.wait:
        while not (base/'evaluation-summary.json').exists():time.sleep(5)
    torch.set_num_threads(4)
    torch.manual_seed(20261202)
    parent=joblib.load(base/'request-models.joblib')
    binding=json.loads((base/'request-training-summary.json').read_text())
    manifest=ROOT/binding['manifest_path']
    table=pd.read_csv(manifest,keep_default_na=False,low_memory=False)
    index=pd.read_csv(base/'evidence-index.csv',keep_default_na=False)
    with np.load(base/'evidence.npz') as f:data={key:f[key] for key in f.files}
    table['evidence_index']=table.sha256.map({key:i for i,key in enumerate(index.sha256)})
    train=table[table.role.eq('train')].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    val=table[table.role.eq('validation')].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    ti,vi=train.evidence_index.to_numpy(),val.evidence_index.to_numpy()
    # Every training photograph contributes one deterministically selected resolution
    # to the local PCA; both resolutions enter the supervised update training.
    choices=np.random.default_rng(20261202).integers(2,size=len(ti))
    local_pca=PCA(32,random_state=20261202).fit(data['local_embeddings'][ti,choices].astype(np.float32))
    local=local_pca.transform(data['local_embeddings'].reshape(-1,2048).astype(np.float32)).reshape(len(index),2,32)
    local=np.concatenate([local,np.stack([logits(data['native']),logits(data['low'])],axis=1)[...,None]],axis=-1)
    global_x=feature_inputs(data,parent['pca'],parent['quality_head']).astype(np.float32)
    gm,gs=global_x[ti].mean(0),global_x[ti].std(0).clip(.05)
    lm,ls=local[ti].mean((0,1)),local[ti].std((0,1)).clip(.05)
    global_x=((global_x-gm)/gs).astype(np.float32)
    local=((local-lm)/ls).astype(np.float32)
    primary_logit=logits(data['primary']).astype(np.float32)
    y=torch.from_numpy(train.label.to_numpy().astype(np.float32))
    network=ConditionedFundus(global_x.shape[-1],local.shape[-1])
    optimizer=torch.optim.AdamW(network.parameters(),lr=3e-4,weight_decay=1e-2)
    gx=torch.from_numpy(global_x[ti])
    lx=torch.from_numpy(local[ti])
    pg=torch.from_numpy(primary_logit[ti])
    w=weights(train);w=w/w.sum()
    rng=np.random.default_rng(20261202)
    best=None
    selected=None
    curve=[]
    for update in range(1,args.updates+1):
        ids=rng.choice(len(train),512,replace=True,p=w)
        choice=rng.integers(2,size=len(ids))
        available=torch.from_numpy((rng.random(len(ids))>.5).astype(np.float32))
        network.train()
        output=network(gx[ids],lx[ids,choice],pg[ids],available)
        loss=torch.nn.functional.binary_cross_entropy_with_logits(output,y[ids])
        optimizer.zero_grad(set_to_none=True);loss.backward();optimizer.step()
        if update%200==0 or update==args.updates:
            p=predict(network,global_x[vi],local[vi],primary_logit[vi])
            brier=float(((p-val.label.to_numpy()[:,None])**2).mean())
            entry=dict(update=update,validation_brier=brier,errors=[int(((p[:,i]>.5)!=val.label).sum()) for i in range(3)])
            curve.append(entry)
            if best is None or brier<best:
                best=brier;selected=update
                state={key:value.detach().clone() for key,value in network.state_dict().items()}
            print('conditioned selection '+json.dumps(entry),flush=True)
    network.load_state_dict(state)
    p=predict(network,global_x,local,primary_logit)
    direct_results=[]
    excluded=set(table.loc[table.role.isin(['train','validation']),'actual_source_sha256'])
    for scope in ['publication_evaluation','disease_evaluation']:
        rows=table[table.role.eq(scope)&~table.actual_source_sha256.isin(excluded)].drop_duplicates('actual_source_sha256')
        for column,name in enumerate(['cheap','native','low']):
            direct_results.append(dict(scope=scope,policy=name,images=len(rows),**metrics(p[rows.evidence_index,column],rows.label.to_numpy())))
    payload=dict(state=state,global_mean=gm,global_scale=gs,local_mean=lm,local_scale=ls,
        local_pca=local_pca,parent_global_pca=parent['pca'],parent_quality_head=parent['quality_head'])
    joblib.dump(payload,run/'decoder.joblib')
    data['original_primary']=data['primary'].copy()
    data['original_native']=data['native'].copy()
    data['original_low']=data['low'].copy()
    data['primary'],data['native'],data['low']=p[:,0],p[:,1],p[:,2]
    np.savez(run/'evidence.npz',**data)
    index.to_csv(run/'evidence-index.csv',index=False)
    summary=dict(status='complete',train_images=len(train),validation_images=len(val),selected_updates=selected,
        direct_results=direct_results,
        final_updates=args.updates,curve=curve,manifest_path=manifest.relative_to(ROOT).as_posix(),
        interpretation='shared native/low residual update conditioned on global descriptors; masked update is a strong cheap-only baseline',
        training_availability='50% global-only; 25% native; 25% low-resolution, sampled over all disease training sources',
        best_model_sha256=sha256(run/'decoder.joblib'),evidence_sha256=sha256(run/'evidence.npz'))
    (run/'training-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    (run/'cache-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
