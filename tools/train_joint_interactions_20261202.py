"""Learn cross-action residuals and compare shared additive/interaction decision rules."""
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
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupShuffleSplit
import torch
from tools.train_joint_evidence_20261202 import RUN,load_data,subset,fit_readers,reader_probabilities,weight_rows,loss_grid
from training.joint_evidence import observed_inputs,action_targets,allocate_joint


def decomposed_targets(primary,pair,labels):
    values=action_targets(primary,pair,labels)
    interaction=values[:,:,4:7].copy()
    for state in range(16):
        camera=state//2
        interaction[:,state]-=values[:,state,:3]+values[:,2*camera,3,None]
    return np.concatenate([values[:,:,:4],interaction],axis=-1)


def fit_heads(inputs,targets,rows,max_leaf_nodes,min_samples_leaf):
    models=[]
    x=inputs.reshape(-1,inputs.shape[-1])
    y=targets.reshape(-1,targets.shape[-1])
    w=np.repeat(weight_rows(rows)*len(rows),16)
    for head in range(7):
        action=head if head<4 else head-4
        allowed=np.array([(state%2==0 if action==3 else not (state//2)&(1<<action)) for state in range(16)])
        allowed=np.broadcast_to(allowed,targets.shape[:2]).ravel()
        model=HistGradientBoostingRegressor(max_iter=200,max_leaf_nodes=max_leaf_nodes,min_samples_leaf=min_samples_leaf,
            l2_regularization=8,early_stopping=False,random_state=20261202+head)
        model.fit(x[allowed],y[allowed,head],sample_weight=w[allowed])
        models.append(model)
    return models


def predict_heads(payload,inputs):
    x=inputs.reshape(-1,inputs.shape[-1])
    prediction=np.column_stack([model.predict(x) for model in payload['models']]).reshape(*inputs.shape[:2],7)
    values=np.zeros((*inputs.shape[:2],8),dtype=np.float32)
    values[:,:,:4]=prediction[:,:,:4]
    for state in range(16):
        values[:,state,4:7]=prediction[:,state,4:7]+prediction[:,state,:3]+prediction[:,2*(state//2),3,None]
    return values


def evaluate(values,primary,pair,rows,mode):
    probability=np.stack([primary,pair],axis=-1).reshape(-1,16)
    risk=loss_grid(primary,pair,rows.label.to_numpy())
    errors=0
    loss=0
    for _,group in rows.groupby(['domain','source']):
        ids=group.index.to_numpy()
        states,_,_,_=allocate_joint(values[ids],int(np.ceil(.6*len(ids))),int(np.ceil(.6*len(ids))),joint=mode)
        errors+=int(((probability[ids,states]>.5)!=rows.label.to_numpy()[ids]).sum())
        loss+=float(risk[ids,states].sum())
    return dict(errors=errors,error_rate=errors/len(rows),risk=loss/len(rows))


def main():
    torch.set_num_threads(4)
    started=time.time()
    out=RUN/'interactions'
    out.mkdir(exist_ok=True)
    table,data=load_data(RUN/'scenario-index-policy_train.csv')
    inner,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(table,groups=table.related_group))
    readers=fit_readers(subset(data,inner),table.iloc[inner].reset_index(drop=True))
    primary,pair,secondary=reader_probabilities(readers,data)
    pca=PCA(n_components=32,svd_solver='randomized',random_state=20261202).fit(data['embeddings'][inner].reshape(-1,1280))
    inputs=observed_inputs(data,pca,primary,pair,secondary)
    targets=decomposed_targets(primary,pair,table.label.to_numpy())
    configurations=[(15,60),(31,40),(31,100)]
    records=[]
    best=None
    for leaves,minimum in configurations:
        heads=fit_heads(inputs[inner],targets[inner],table.iloc[inner].reset_index(drop=True),leaves,minimum)
        payload=dict(models=heads,leaves=leaves,minimum=minimum)
        value=predict_heads(payload,inputs[hold])
        metrics=evaluate(value,primary[hold],pair[hold],table.iloc[hold].reset_index(drop=True),True)
        records.append(dict(leaves=leaves,min_samples=minimum,**metrics,
            additive=evaluate(value,primary[hold],pair[hold],table.iloc[hold].reset_index(drop=True),'additive'),
            greedy=evaluate(value,primary[hold],pair[hold],table.iloc[hold].reset_index(drop=True),False)))
        criterion=(metrics['errors'],metrics['risk'])
        if best is None or criterion<best:
            best=criterion
            selected=(leaves,minimum)
            joblib.dump(dict(payload=payload,readers=readers,pca=pca),out/'internal-best.joblib')
        print('interaction selection '+json.dumps(records[-1]),flush=True)
    readers_full=joblib.load(RUN/'readers.joblib')
    primary,pair,secondary=reader_probabilities(readers_full['calibrators'],data)
    inputs=observed_inputs(data,readers_full['pca'],primary,pair,secondary)
    targets=decomposed_targets(primary,pair,table.label.to_numpy())
    leaves,minimum=selected
    heads=fit_heads(inputs,targets,table,leaves,minimum)
    joblib.dump(dict(models=heads,leaves=leaves,minimum=minimum),out/'values.joblib')
    summary=dict(status='complete',selected=dict(leaves=leaves,min_samples=minimum),internal_results=records,
        target='cross-action diagnostic interaction = joint gain - capture gain - current primary-view reader gain',
        calibration_shared_with_neural_experiment=True,evaluation_used_for_fitting=False,elapsed_seconds=time.time()-started)
    (out/'training-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':
    main()
