"""Reproduce selected internal checkpoints and compare interaction controls before evaluation."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import joblib
import numpy as np
from sklearn.decomposition import PCA
from sklearn.model_selection import GroupShuffleSplit
import torch
from tools.train_joint_evidence_20261202 import (RUN,load_data,subset,fit_readers,reader_probabilities,fit_net,outcomes,mechanism)
from training.joint_evidence import observed_inputs,action_targets,predict_values,allocate_joint,loss_grid


def main():
    torch.set_num_threads(4)
    table,data=load_data(RUN/'scenario-index-policy_train.csv')
    selected=json.loads((RUN/'selection-summary.json').read_text())['selected_updates']
    inner,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(table,groups=table.related_group))
    calibrators=fit_readers(subset(data,inner),table.iloc[inner].reset_index(drop=True))
    primary,pair,secondary=reader_probabilities(calibrators,data)
    pca=PCA(n_components=32,svd_solver='randomized',random_state=20261202).fit(data['embeddings'][inner].reshape(-1,1280))
    result=[]
    vtable=table.iloc[hold].reset_index(drop=True)
    for name,response in [('response',True),('current_only',False)]:
        x=observed_inputs(data,pca,primary,pair,secondary,response)
        target=action_targets(primary,pair,table.label.to_numpy())
        fit=fit_net(x[inner],target[inner],table.iloc[inner].reset_index(drop=True),20261202,selected[name],
            validation=(x[hold],vtable,primary[hold],pair[hold]))
        payload={key:fit[key] for key in ['mean','scale','target_mean','target_scale']}
        payload['states']=[fit['state']]
        joblib.dump(dict(readers=calibrators,pca=pca,payload=payload,response=response),RUN/f'internal-{name}.joblib')
        values=predict_values(payload,x[hold])
        for label,joint,order in [('joint',True,None),('additive','additive',None),('greedy',False,None),
            ('capture_then_read',False,'capture_then_read'),('read_then_capture',False,'read_then_capture')]:
            metrics=outcomes(primary[hold],pair[hold],vtable,values,joint) if order is None else None
            if order is not None:
                losses=loss_grid(primary[hold],pair[hold],vtable.label.to_numpy())
                probabilities=np.stack([primary[hold],pair[hold]],axis=-1).reshape(-1,16)
                errors=0
                risks=0
                for _,group in vtable.groupby(['domain','source']):
                    ids=group.index.to_numpy()
                    states,_,_,_=allocate_joint(values[ids],int(np.ceil(.6*len(ids))),int(np.ceil(.6*len(ids))),False,order)
                    errors+=int(((probabilities[ids,states]>.5)!=vtable.label.to_numpy()[ids]).sum())
                    risks+=float(losses[ids,states].sum())
                metrics=dict(error_rate=errors/len(vtable),risk=risks/len(vtable))
            result.append(dict(model=name,policy=label,**metrics))
    summary=dict(status='complete',scope='567 internally held-out photographs; two simulator episodes per photograph',
        reader_calibration_fitted_on_inner_only=True,metrics=result,mechanism=mechanism(primary[hold],pair[hold],vtable))
    (RUN/'internal-review.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
