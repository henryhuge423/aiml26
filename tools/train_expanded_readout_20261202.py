"""Use all frozen-reader training photos as auxiliary conditional-readout supervision."""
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
import tools.train_selective_readout_20261202 as base
from training.selective_readout import decode,risk_inputs
from tools.train_joint_evidence_20261202 import load_data
from training.data import sha256

RUN=ROOT/'runs/selective_readout_20261202/expanded'


def mixed_weights(rows):
    result=np.zeros(len(rows))
    for pool,g in rows.groupby('supervision_pool'):
        counts=g.groupby(['source','label']).size().to_dict()
        w=np.asarray([1/np.sqrt(counts[(r.source,r.label)]) for r in g.itertuples()])
        mass=.25 if pool=='reader_train' else 1.
        result[g.index.to_numpy()]=mass*w/w.sum()
    return result/result.sum()


def main():
    torch.set_num_threads(4)
    RUN.mkdir(parents=True,exist_ok=True)
    base.weight_rows=mixed_weights
    readers=joblib.load(base.READERS)
    policy,data=load_data(ROOT/'runs/joint_evidence_20261202/scenario-index-policy_train.csv')
    pairs,_=base.pairs_from_states(policy,data)
    pv,pp,ps=base.pair_information(readers,pairs)
    del data,pairs
    expansion=pd.read_csv(ROOT/'runs/selective_readout_20261202/expansion-index.csv',keep_default_na=False)
    values={key:[] for key in ['features','embeddings','primary_scores','secondary_scores']}
    for row in expansion.itertuples():
        with np.load(ROOT/row.cache) as f:
            for key in values:values[key].append(f[key][row.domain_index])
    av,ap,asecond=base.pair_information(readers,{key:np.stack(value) for key,value in values.items()})
    del values
    policy['supervision_pool']='policy_validation'
    expansion['supervision_pool']='reader_train'
    inner,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(policy,groups=policy.related_group))
    rows=pd.concat([policy.iloc[inner],expansion],ignore_index=True)
    vv,vp,vs=np.concatenate([pv[inner],av]),np.concatenate([pp[inner],ap]),np.concatenate([ps[inner],asecond])
    decoder=base.fit_decoder(vv,vp,vs,rows,20261202,800,validation=(pv[hold],pp[hold],ps[hold],policy.iloc[hold].reset_index(drop=True)))
    updates=decoder['selected_updates']
    teacher=base.decoder_crossfit(vv,vp,vs,rows,updates)
    validation=decode(decoder,pv[hold],pp[hold],ps[hold])
    inputs=risk_inputs(vv,vp)
    hold_inputs=risk_inputs(pv[hold],pp[hold])
    records=[]
    best=None
    for leaves,minimum in [(7,40),(15,40),(31,40),(15,120)]:
        risk=base.fit_risk(inputs,teacher,rows,leaves,minimum)
        forecast=base.forecast(risk,hold_inputs)
        result=base.policy_metrics(forecast,validation,policy.iloc[hold].reset_index(drop=True))
        record=dict(leaves=leaves,minimum=minimum,policies=result,
            latest=base.policy_metrics(forecast,validation,policy.iloc[hold].reset_index(drop=True),'latest'))
        records.append(record)
        score=sum(r['errors'] for r in result)
        if best is None or score<best:best,chosen=score,(leaves,minimum)
        print('expanded selection '+json.dumps(record),flush=True)
    rows=pd.concat([policy,expansion],ignore_index=True)
    vv,vp,vs=np.concatenate([pv,av]),np.concatenate([pp,ap]),np.concatenate([ps,asecond])
    decoder=base.fit_decoder(vv,vp,vs,rows,20261202,updates)
    teacher=base.decoder_crossfit(vv,vp,vs,rows,updates)
    risk=base.fit_risk(risk_inputs(vv,vp),teacher,rows,*chosen)
    joblib.dump(dict(decoder=decoder,risk=risk,readers=readers),RUN/'models.joblib')
    summary=dict(status='complete',policy_photos=int(policy.sample_id.nunique()),auxiliary_reader_train_photos=int(expansion.sample_id.nunique()),
        episodes=len(rows),selected_decoder_updates=updates,selected_risk=dict(leaves=chosen[0],minimum=chosen[1]),selection=records,
        auxiliary_pool_weight=.25,policy_pool_weight=1,
        interpretation='fixed readers already trained on auxiliary photos; ordinary auxiliary policy supervision, internal selection on separate policy-validation photos',
        artifact_sha256=sha256(RUN/'models.joblib'))
    (RUN/'training-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
