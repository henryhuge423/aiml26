"""Fit group-selected neural action values and matched regression controls."""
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
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupShuffleSplit
import torch
from training.acquisition_value import AcquisitionValueNet,targets,planning_values
from training.task_capture import allocate,outcome
from training.data import sha256

CFG=json.loads((ROOT/'configs/publication_acquisition_20261201/protocol.json').read_text())
RUN=ROOT/CFG['run_dir']


def write(name,value):
    (RUN/name).write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')


def load_index(path):
    table=pd.read_csv(path,keep_default_na=False)
    arrays={key:[] for key in ['features','embeddings','scores','quality','clean_score']}
    for row in table.itertuples():
        with np.load(ROOT/row.cache) as values:
            for key in arrays:arrays[key].append(values[key])
    return table,{key:np.stack(values).astype(np.float32) for key,values in arrays.items()}


def design(data,pca,quality=True):
    x=data['features'].copy()
    if not quality:x[:,:,56:]=0
    p=np.clip(data['scores'],1e-6,1-1e-6)
    embedding=pca.transform(data['embeddings'].reshape(-1,1280)).reshape(len(x),8,-1)
    return np.concatenate([x,np.log(p/(1-p))[:,:,None],embedding],axis=-1)


def macro_outcome(value,data,table,threshold,sequential=True):
    results=[]
    for source,group in table.groupby('source'):
        ids=group.index.to_numpy()
        states,_,_=allocate(value[ids],int(np.ceil(.6*len(ids))),sequential)
        result=outcome(data['scores'][ids],table.label.to_numpy()[ids],data['quality'][ids],states,threshold)
        results.append(dict(source=source,images=len(ids),error_rate=result['errors']/len(ids),**result))
    return dict(macro_error_rate=float(np.mean([r['error_rate'] for r in results])),macro_brier=float(np.mean([r['brier'] for r in results])),sources=results)


def neural_prediction(payload,data):
    x=design(data,payload['pca'],payload['use_quality'])
    history=np.array([[(state>>a)&1 for a in range(3)] for state in range(8)],dtype=np.float32)
    x=np.concatenate([x,np.broadcast_to(history,x.shape[:2]+(3,))],axis=-1).reshape(-1,x.shape[-1]+3)
    x=(x-payload['mean'])/payload['scale']
    outputs=[]
    network=AcquisitionValueNet(x.shape[1]).eval()
    for state in payload['states']:
        network.load_state_dict(state)
        values=[]
        with torch.inference_mode():
            for start in range(0,len(x),2048):values.append(network(torch.from_numpy(x[start:start+2048])).numpy())
        outputs.append(np.concatenate(values)[:,:6]*payload['target_scale']+payload['target_mean'])
    prediction=np.mean(outputs,axis=0).reshape(-1,8,6)
    return prediction[:,:,:3],prediction[:,:,3:]


def fit_neural(data,table,pca,seed,updates,use_quality=True,auxiliary=True,validation=None,threshold=None):
    torch.manual_seed(seed)
    x=design(data,pca,use_quality)
    history=np.array([[(s>>a)&1 for a in range(3)] for s in range(8)],dtype=np.float32)
    x=np.concatenate([x,np.broadcast_to(history,x.shape[:2]+(3,))],axis=-1)
    one,two,next_scores=targets(data['scores'],table.label.to_numpy())
    target=np.concatenate([one,two],axis=-1).reshape(-1,6)
    x=x.reshape(-1,x.shape[-1]);mean=x.mean(0);scale=x.std(0).clip(.05)
    target_mean=target.mean(0);target_scale=target.std(0).clip(.02)
    normalized=(target-target_mean)/target_scale
    label=np.repeat(table.label.to_numpy(),8).astype(np.float32)
    future=next_scores.reshape(-1,3)
    counts=table.groupby(['source','label']).size().to_dict()
    weights=np.repeat(np.array([1/np.sqrt(counts[(r.source,r.label)]) for r in table.itertuples()]),8)
    weights=weights/weights.sum()
    tensors=[torch.from_numpy(a.astype(np.float32)).cuda() for a in [(x-mean)/scale,normalized,label,future]]
    network=AcquisitionValueNet(x.shape[-1]).cuda()
    optimizer=torch.optim.AdamW(network.parameters(),lr=3e-4,weight_decay=1e-3)
    rng=np.random.default_rng(seed)
    curve=[];best=None;best_state=None;started=time.time()
    for update in range(1,updates+1):
        network.train();ids=torch.as_tensor(rng.choice(len(x),256,replace=True,p=weights),device='cuda')
        pred=network(tensors[0][ids])
        loss=torch.nn.functional.mse_loss(pred[:,:6],tensors[1][ids])
        if auxiliary:
            loss=loss+.1*torch.nn.functional.binary_cross_entropy_with_logits(pred[:,6:9],tensors[3][ids])+.1*torch.nn.functional.binary_cross_entropy_with_logits(pred[:,9],tensors[2][ids])
        optimizer.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(network.parameters(),5);optimizer.step()
        if update%200==0 or update==updates:
            state={k:v.detach().cpu().clone() for k,v in network.state_dict().items()}
            if validation is not None:
                payload=dict(pca=pca,use_quality=use_quality,mean=mean,scale=scale,target_mean=target_mean,target_scale=target_scale,states=[state])
                vdata,vtable=validation
                first,second=neural_prediction(payload,vdata)
                metrics=macro_outcome(planning_values(first,second),vdata,vtable,threshold)
                criterion=(metrics['macro_error_rate'],metrics['macro_brier'])
                if best is None or criterion<best:best=criterion;best_state=state;chosen=update
                entry=dict(update=update,loss=float(loss.item()),macro_error_rate=metrics['macro_error_rate'],macro_brier=metrics['macro_brier'])
            else:entry=dict(update=update,loss=float(loss.item()));best_state=state;chosen=update
            curve.append(entry)
            print(f'Neural seed={seed} quality={use_quality} aux={auxiliary}: '+json.dumps(entry),flush=True)
    return dict(state=best_state,selected_updates=chosen,curve=curve,mean=mean,scale=scale,target_mean=target_mean,target_scale=target_scale,
        elapsed_seconds=time.time()-started)


def subset(data,ids):return {key:value[ids] for key,value in data.items()}


def fit_tree(x,target,seed):
    models=[]
    rng=np.random.default_rng(seed);ids=rng.choice(len(x),round(.85*len(x)),replace=False)
    for action in range(3):
        model=HistGradientBoostingRegressor(max_iter=150,max_leaf_nodes=21,min_samples_leaf=30,l2_regularization=5,early_stopping=False,random_state=seed+action)
        model.fit(x[ids],target[ids,action]);models.append(model)
    return models


def main():
    global RUN
    parser=argparse.ArgumentParser();parser.add_argument('--smoke',action='store_true');args=parser.parse_args()
    torch.set_num_threads(4);RUN.mkdir(parents=True,exist_ok=True)
    table,data=load_index(RUN/'scenario-index-policy_train.csv')
    if args.smoke:RUN=RUN/'smoke';RUN.mkdir(parents=True,exist_ok=True)
    if args.smoke:table=table.iloc[:min(120,len(table))].reset_index(drop=True);data=subset(data,np.arange(len(table)))
    partial=table.domain.isin(['cofe_partial','arcnet_partial']).to_numpy()
    ids=np.flatnonzero(partial)
    table=table.iloc[ids].reset_index(drop=True);data=subset(data,ids)
    split=GroupShuffleSplit(n_splits=1,test_size=.3,random_state=CFG['seed'])
    inner,hold=next(split.split(table,groups=table.related_group))
    assert set(table.iloc[inner].related_group).isdisjoint(set(table.iloc[hold].related_group))
    app=json.loads((ROOT/CFG['disease_checkpoint']).read_text());threshold=app['disease_threshold']
    pca=PCA(n_components=min(64,len(inner)*8),svd_solver='randomized',random_state=CFG['seed'])
    pca.fit(data['embeddings'][inner].reshape(-1,1280))
    experiments=[('joint',True,True),('no_quality',False,True),('no_auxiliary',True,False)]
    updates=200 if args.smoke else 2000
    selected={};curves={}
    for name,use_quality,auxiliary in experiments:
        fit=fit_neural(subset(data,inner),table.iloc[inner].reset_index(drop=True),pca,CFG['seed'],updates,use_quality,auxiliary,
            validation=(subset(data,hold),table.iloc[hold].reset_index(drop=True)),threshold=threshold)
        selected[name]=fit['selected_updates'];curves[name]=fit['curve']
    write('selection-summary.json',dict(selected_updates=selected,internal_training_images=int(table.iloc[inner].sample_id.nunique()),
        internal_validation_images=int(table.iloc[hold].sample_id.nunique()),curves=curves,criterion='mean source-specific error rate, then mean source-specific Brier at 60% sequential capture capacity',smoke=args.smoke))
    pca.fit(data['embeddings'].reshape(-1,1280));artifacts={}
    for name,use_quality,auxiliary in experiments:
        fits=[]
        for seed in CFG['model_seeds'] if not args.smoke else [CFG['seed']]:
            fits.append(fit_neural(data,table,pca,seed,selected[name],use_quality,auxiliary))
        payload=dict(pca=pca,use_quality=use_quality,auxiliary=auxiliary,states=[f['state'] for f in fits],
            mean=fits[0]['mean'],scale=fits[0]['scale'],target_mean=fits[0]['target_mean'],target_scale=fits[0]['target_scale'],
            selected_updates=selected[name],seeds=CFG['model_seeds'],threshold=threshold)
        path=RUN/f'value-{name}.joblib';joblib.dump(payload,path);artifacts[name]=sha256(path)
    one,two,_=targets(data['scores'],table.label.to_numpy())
    x=design(data,pca).reshape(len(table),8,-1)
    quality_target=np.empty((len(table),8,3),dtype=np.float32)
    for state in range(8):
        for action in range(3):quality_target[:,state,action]=data['quality'][:,state|(1<<action)]-data['quality'][:,state]
    for name,feature,target,mask in [('task_tree',x,one,np.ones(len(table),dtype=bool)),
        ('cofe_only_tree',x,one,table.domain.eq('cofe_partial').to_numpy()),
        ('detail_tree',data['features'],quality_target,np.ones(len(table),dtype=bool))]:
        models=[fit_tree(feature[mask].reshape(-1,feature.shape[-1]),target[mask].reshape(-1,3),seed) for seed in CFG['model_seeds']]
        path=RUN/(name+'.joblib');joblib.dump(dict(models=models,pca=pca,threshold=threshold),path);artifacts[name]=sha256(path)
        print('Trained '+name,flush=True)
    write('training-summary.json',dict(status='complete',training_images=int(table.sample_id.nunique()),training_episodes=len(table),training_states=len(table)*8,
        seeds=CFG['model_seeds'],selected_updates=selected,artifacts=artifacts,smoke=args.smoke,quality_model_sha256=sha256(ROOT/CFG['quality_checkpoint']),
        training_domains=['cofe_partial','arcnet_partial'],disease_threshold=threshold,disease_checkpoint_update=2400,
        original_policy_split='original disease validation partition; group-split internal acquisition selection',
        implementation_sha256={p:sha256(ROOT/p) for p in ['training/acquisition_value.py','tools/train_publication_value_20261201.py']}))


if __name__=='__main__':main()
