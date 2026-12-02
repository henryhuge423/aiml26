"""Predict camera/reader interactions with shared action-conditioned supervision."""
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS','4')
import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupShuffleSplit
import torch
from tools.train_joint_evidence_20261202 import RUN,load_data,reader_probabilities,weight_rows
from tools.train_joint_interactions_20261202 import decomposed_targets,evaluate
from training.joint_evidence import observed_inputs,predict_values,action_targets


def fit_interaction(inputs,target,rows,leaves,minimum):
    x=np.repeat(inputs[:,:,None,:],3,axis=2)
    action=np.broadcast_to(np.eye(3,dtype=np.float32),(len(inputs),16,3,3))
    x=np.concatenate([x,action],axis=-1).reshape(-1,inputs.shape[-1]+3)
    y=target[:,:,4:7].ravel()
    allowed=np.array([[not (state//2)&(1<<a) for a in range(3)] for state in range(16)])
    allowed=np.broadcast_to(allowed,(len(inputs),16,3)).ravel()
    weights=np.repeat(weight_rows(rows)*len(rows),48)
    model=HistGradientBoostingRegressor(max_iter=200,max_leaf_nodes=leaves,min_samples_leaf=minimum,
        l2_regularization=10,early_stopping=False,random_state=20261202)
    model.fit(x[allowed],y[allowed],sample_weight=weights[allowed])
    return model


def corrected_values(model,base,inputs,shrinkage=1):
    x=np.repeat(inputs[:,:,None,:],3,axis=2)
    action=np.broadcast_to(np.eye(3,dtype=np.float32),(len(inputs),16,3,3))
    x=np.concatenate([x,action],axis=-1).reshape(-1,inputs.shape[-1]+3)
    delta=model.predict(x).reshape(-1,16,3)
    values=base.copy()
    for state in range(16):
        values[:,state,4:7]=base[:,state,:3]+base[:,2*(state//2),3,None]+shrinkage*delta[:,state]
    return values


def main():
    torch.set_num_threads(4)
    out=RUN/'pooled_interaction'
    out.mkdir(exist_ok=True)
    table,data=load_data(RUN/'scenario-index-policy_train.csv')
    inner,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(table,groups=table.related_group))
    internal=joblib.load(RUN/'internal-current_only.joblib')
    primary,pair,secondary=reader_probabilities(internal['readers'],data)
    response_inputs=observed_inputs(data,internal['pca'],primary,pair,secondary,True)
    current_inputs=observed_inputs(data,internal['pca'],primary,pair,secondary,False)
    base=predict_values(internal['payload'],current_inputs[hold])
    targets=decomposed_targets(primary,pair,table.label.to_numpy())
    records=[]
    best=None
    for leaves,minimum in [(15,60),(15,120),(31,120)]:
        model=fit_interaction(response_inputs[inner],targets[inner],table.iloc[inner].reset_index(drop=True),leaves,minimum)
        for alpha in [.25,.5,1]:
            value=corrected_values(model,base,response_inputs[hold],alpha)
            metrics=evaluate(value,primary[hold],pair[hold],table.iloc[hold].reset_index(drop=True),True)
            record=dict(leaves=leaves,min_samples=minimum,alpha=alpha,**metrics,
                additive=evaluate(value,primary[hold],pair[hold],table.iloc[hold].reset_index(drop=True),'additive'))
            records.append(record)
            criterion=(metrics['errors'],metrics['risk'])
            if best is None or criterion<best:
                best=criterion
                selected=(leaves,minimum,alpha)
                joblib.dump(dict(model=model,alpha=alpha),out/'internal-best.joblib')
            print(json.dumps(record),flush=True)
    readers=joblib.load(RUN/'readers.joblib')
    primary,pair,secondary=reader_probabilities(readers['calibrators'],data)
    inputs=observed_inputs(data,readers['pca'],primary,pair,secondary,True)
    target=decomposed_targets(primary,pair,table.label.to_numpy())
    leaves,minimum,alpha=selected
    model=fit_interaction(inputs,target,table,leaves,minimum)
    joblib.dump(dict(model=model,alpha=alpha,leaves=leaves,minimum=minimum),out/'values.joblib')
    summary=dict(status='complete',selected=dict(leaves=leaves,min_samples=minimum,alpha=alpha),internal_results=records,
        base='shared current-only immediate value heads',interaction='one GBDT with camera action one-hot',
        selection_uses_evaluation=False)
    (out/'training-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':
    main()
