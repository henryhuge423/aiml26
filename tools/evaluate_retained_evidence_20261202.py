"""Separate paid-information retention from action allocation under identical budgets."""
import json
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
from tools.evaluate_publication_acquisition_20261202 import paired_difference
from training.joint_evidence import observed_inputs,allocate_joint
from training.retained_evidence import STATES,STATE_INDEX,OLD_PAID,retained_probabilities,policy_inputs,predict_risk_values,allocate

OUT=RUN/'retained'


def alternative_probabilities(probability,primary,pair,weight):
    result=probability.copy()
    for state in OLD_PAID:
        camera,paid=STATES[state]
        result[:,state]=weight*pair[:,paid]+(1-weight)*primary[:,camera]
    return result


def main():
    while not (OUT/'training-summary.json').exists():time.sleep(5)
    torch.set_num_threads(4)
    readers=joblib.load(RUN/'readers.joblib')
    gate=joblib.load(OUT/'gate.joblib')
    model=joblib.load(OUT/'risks.joblib')
    legacy=joblib.load(RUN/'interactions/values.joblib')
    table=pd.read_csv(RUN/'scenario-index-evaluation.csv',keep_default_na=False)
    budgets=[(r,c) for r in [0,.1,.3,.6,.9] for c in [0,.1,.3,.6,1.0]]
    rows=[]
    decisions=[]
    retention_rows=[]
    for (domain,source),group in table.groupby(['domain','source']):
        group=group.reset_index(drop=True)
        data=read_group(group)
        primary,pair,secondary=reader_probabilities(readers['calibrators'],data)
        probability=retained_probabilities(gate,data,primary,pair,secondary,readers['pca'])
        inputs=policy_inputs(data,primary,pair,secondary,probability,readers['pca'])
        values=predict_risk_values(model,inputs)
        alternatives={name:alternative_probabilities(probability,primary,pair,weight) for name,weight in [('latest_only',0),('old_paid_only',1),('fixed_mean',.5)]}
        legacy_inputs=observed_inputs(data,readers['pca'],primary,pair,secondary)
        legacy_values=predict_heads(legacy,legacy_inputs)
        for r_capacity,c_capacity in budgets:
            policies={'joint':('joint',None),'factorized':('factorized',None),'greedy':('greedy',None),
                'camera_first':('greedy','camera_first'),'reader_first':('greedy','reader_first')}
            for policy,(mode,order) in policies.items():
                states,r,c,steps=allocate(values,int(np.ceil(r_capacity*len(group))),int(np.ceil(c_capacity*len(group))),mode,order)
                p=probability[np.arange(len(group)),states]
                outcome=measures(p,group.label.to_numpy())
                rows.append(dict(domain=domain,source=source,policy=policy,retake_capacity=r_capacity,read_capacity=c_capacity,
                    images=len(group),retakes=int(r.sum()),reader_calls=int(c.sum()),**outcome,
                    bundles=sum(step[2]==step[3]==1 for step in steps),
                    paid_information_available=int(sum(STATES[s][1]>=0 for s in states)),
                    old_paid_information_used=int(sum(STATES[s][1]>=0 and STATES[s][1]!=STATES[s][0] for s in states))))
                if r_capacity==.6 and c_capacity==.6:
                    frame=group[['sample_id','source','domain','related_group','label']].copy()
                    frame['policy']=policy
                    frame['call']=p>.5
                    frame['probability']=p
                    frame['state']=states
                    frame['retakes']=r
                    frame['reader_calls']=c
                    decisions.append(frame)
                    if policy=='joint':
                        for alternative,probs in alternatives.items():
                            pp=probs[np.arange(len(group)),states]
                            retention_rows.append(dict(domain=domain,source=source,trajectory='new_joint',diagnosis=alternative,
                                images=len(group),retakes=int(r.sum()),reader_calls=int(c.sum()),**measures(pp,group.label.to_numpy())))
            if (r_capacity,c_capacity)==(.6,.6):
                # Reuse the previous controller's actions exactly; only diagnosis retains paid evidence.
                old_states,r,c,steps=allocate_joint(legacy_values,int(np.ceil(r_capacity*len(group))),int(np.ceil(c_capacity*len(group))),True)
                last=np.full(len(group),-1,dtype=int)
                for row,action,rr,cc,before,after in steps:
                    if cc:last[row]=after//2
                retained=np.array([STATE_INDEX[(int(state//2),int(paid))] for state,paid in zip(old_states,last)])
                for name,probs in [('learned_gate',probability),*alternatives.items()]:
                    p=probs[np.arange(len(group)),retained]
                    retention_rows.append(dict(domain=domain,source=source,trajectory='previous_joint',diagnosis=name,
                        images=len(group),retakes=int(r.sum()),reader_calls=int(c.sum()),**measures(p,group.label.to_numpy())))
        print(f'retained evaluation {domain} {source}',flush=True)
    source=pd.DataFrame(rows)
    source.to_csv(OUT/'source-budget.csv',index=False)
    decision=pd.concat(decisions,ignore_index=True)
    decision.to_csv(OUT/'primary-decisions.csv',index=False)
    retention=pd.DataFrame(retention_rows)
    retention.to_csv(OUT/'retention-source.csv',index=False)
    aggregate=[]
    for (domain,policy,r,c),group in source.groupby(['domain','policy','retake_capacity','read_capacity']):
        row=dict(domain=domain,policy=policy,retake_capacity=float(r),read_capacity=float(c))
        for key in ['images','retakes','reader_calls','errors','fn','fp','bundles','paid_information_available','old_paid_information_used']:
            row[key]=int(group[key].sum())
        for key in ['brier','risk']:row[key]=float(np.average(group[key],weights=group.images))
        aggregate.append(row)
    retained_aggregate=[]
    for (domain,trajectory,diagnosis),group in retention.groupby(['domain','trajectory','diagnosis']):
        row=dict(domain=domain,trajectory=trajectory,diagnosis=diagnosis)
        for key in ['images','retakes','reader_calls','errors','fn','fp']:row[key]=int(group[key].sum())
        row['brier']=float(np.average(group.brier,weights=group.images))
        retained_aggregate.append(row)
    paired=[]
    for domain,group in decision.groupby('domain'):
        for control in ['factorized','greedy','camera_first','reader_first']:
            for name in ['ALL',*sorted(group.source.unique())]:
                selected=group if name=='ALL' else group[group.source.eq(name)]
                a=selected[selected.policy.eq('joint')].sort_values('sample_id').reset_index(drop=True)
                b=selected[selected.policy.eq(control)].sort_values('sample_id').reset_index(drop=True)
                assert a.sample_id.tolist()==b.sample_id.tolist()
                assert a.retakes.sum()==b.retakes.sum() and a.reader_calls.sum()==b.reader_calls.sum()
                delta=(a.call!=a.label).astype(int).to_numpy()-(b.call!=b.label).astype(int).to_numpy()
                paired.append(dict(domain=domain,source=name,control=control,errors_delta=int(delta.sum()),
                    **paired_difference(delta,a.related_group.to_numpy(),2000,20261202)))
    summary=dict(status='complete',images=6217,sources=18,state_count=35,records=aggregate,retention=retained_aggregate,
        paired=paired,primary_budget=dict(retakes=.6,reader_calls=.6),
        shared_diagnosis='fixed primary/pair plus out-of-fold-trained convex retention gate',
        training_used_evaluation=False)
    (OUT/'evaluation-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps([r for r in aggregate if r['retake_capacity']==.6 and r['read_capacity']==.6],indent=2),flush=True)


if __name__=='__main__':main()
