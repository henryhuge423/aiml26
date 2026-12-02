"""Treat capture/reader budgets as ceilings and allow predicted-benefit stopping."""
import json
import math
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import joblib
import numpy as np
import pandas as pd
import torch
from tools.train_joint_evidence_20261202 import RUN,reader_probabilities
from tools.evaluate_joint_evidence_20261202 import read_group,measures
from tools.train_joint_interactions_20261202 import predict_heads
from tools.train_pooled_interaction_20261202 import corrected_values
from tools.train_reader_response_20261202 import predict_response
from tools.evaluate_publication_acquisition_20261202 import paired_difference
from training.joint_evidence import observed_inputs,predict_values,allocate_joint


def main():
    torch.set_num_threads(4)
    readers=joblib.load(RUN/'readers.joblib')
    current_model=joblib.load(RUN/'values-current_only.joblib')
    teacher_model=joblib.load(RUN/'reader_response/values.joblib')
    interaction_model=joblib.load(RUN/'interactions/values.joblib')
    pooled_model=joblib.load(RUN/'pooled_interaction/values.joblib')
    table=pd.read_csv(RUN/'scenario-index-evaluation.csv',keep_default_na=False)
    budgets=[(.1,.6),(.3,.3),(.6,.6),(.6,1)]
    price_options=[(0,0),(.01,.005),(.02,.005)]
    rows=[]
    decisions=[]
    for (domain,source),group in table.groupby(['domain','source']):
        group=group.reset_index(drop=True)
        data=read_group(group)
        primary,pair,secondary=reader_probabilities(readers['calibrators'],data)
        probability=np.stack([primary,pair],axis=-1).reshape(-1,16)
        inputs=observed_inputs(data,readers['pca'],primary,pair,secondary)
        current=predict_values(current_model,observed_inputs(data,readers['pca'],primary,pair,secondary,False))
        teacher=predict_response(teacher_model,inputs)
        trees=predict_heads(interaction_model,inputs)
        pooled=corrected_values(pooled_model['model'],current,inputs,pooled_model['alpha'])
        policies={
            'teacher_interaction':(teacher,True,None),
            'teacher_additive':(teacher,'additive',None),
            'teacher_greedy':(teacher,False,None),
            'teacher_stage':(teacher,False,'capture_then_read'),
            'current_stage':(current,False,'capture_then_read'),
            'tree_interaction':(trees,True,None),
            'tree_additive':(trees,'additive',None),
            'tree_stage':(trees,False,'capture_then_read'),
            'pooled_interaction':(pooled,True,None),
            'pooled_additive':(pooled,'additive',None)
        }
        for r_capacity,c_capacity in budgets:
            for r_price,c_price in price_options:
                for policy,(values,joint,order) in policies.items():
                    states,r,c,steps=allocate_joint(values,int(np.ceil(r_capacity*len(group))),int(np.ceil(c_capacity*len(group))),
                        joint,order,True,(r_price,c_price))
                    p=probability[np.arange(len(group)),states]
                    result=measures(p,group.label.to_numpy())
                    rows.append(dict(domain=domain,source=source,policy=policy,retake_capacity=r_capacity,read_capacity=c_capacity,
                        retake_price=r_price,read_price=c_price,images=len(group),retakes=int(r.sum()),reader_calls=int(c.sum()),
                        **result,cost_risk=result['risk']+(r_price*r.sum()+c_price*c.sum())/len(group)))
                    if (r_capacity,c_capacity,r_price,c_price)==(.1,.6,.01,.005):
                        frame=group[['sample_id','source','domain','related_group','label']].copy()
                        frame['policy']=policy
                        frame['call']=p>.5
                        frame['probability']=p
                        frame['state']=states
                        frame['retakes']=r
                        frame['reader_calls']=c
                        frame['risk']=(frame.call!=frame.label).astype(float)+.1*(p-frame.label)**2
                        frame['cost_risk']=frame.risk+r_price*r+c_price*c
                        decisions.append(frame)
        print(f'budget caps {domain} {source}',flush=True)
    result=pd.DataFrame(rows)
    result.to_csv(RUN/'caps-source-budget.csv',index=False)
    decision=pd.concat(decisions,ignore_index=True)
    decision.to_csv(RUN/'caps-primary-decisions.csv',index=False)
    aggregate=[]
    keys=['domain','policy','retake_capacity','read_capacity','retake_price','read_price']
    for key,group in result.groupby(keys):
        record=dict(zip(keys,key))
        for field in ['images','retakes','reader_calls','errors','fn','fp']:
            record[field]=int(group[field].sum())
        for field in ['risk','cost_risk','brier']:
            record[field]=float(np.average(group[field],weights=group.images))
        aggregate.append(record)
    paired=[]
    for domain,group in decision.groupby('domain'):
        for control in ['teacher_additive','teacher_greedy','teacher_stage','current_stage','tree_interaction','tree_stage']:
            a=group[group.policy.eq('teacher_interaction')].sort_values('sample_id').reset_index(drop=True)
            b=group[group.policy.eq(control)].sort_values('sample_id').reset_index(drop=True)
            assert a.sample_id.tolist()==b.sample_id.tolist()
            difference=(a.call!=a.label).astype(int).to_numpy()-(b.call!=b.label).astype(int).to_numpy()
            paired.append(dict(domain=domain,candidate='teacher_interaction',control=control,errors_delta=int(difference.sum()),
                **paired_difference(difference,a.related_group.to_numpy(),2000,20261202),
                retakes_delta=int(a.retakes.sum()-b.retakes.sum()),reader_calls_delta=int(a.reader_calls.sum()-b.reader_calls.sum()),
                mean_cost_risk_delta=float((a.cost_risk-b.cost_risk).mean())))
    summary=dict(status='complete',interpretation='budgets are upper bounds; stop when no predicted net positive feasible action remains',
        prices='specified research risk tradeoffs per capture and extra reader call, not measured clinical costs',
        primary=dict(retake_capacity=.1,read_capacity=.6,retake_price=.01,read_price=.005),
        records=aggregate,paired_primary=paired)
    (RUN/'caps-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps([r for r in aggregate if r['retake_capacity']==.1 and r['read_capacity']==.6 and r['retake_price']==.01],indent=2))


if __name__=='__main__':
    main()
