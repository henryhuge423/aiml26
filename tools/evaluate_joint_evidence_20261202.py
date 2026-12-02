"""Matched physical/reader budgets, shared outcome functions, and interaction controls."""
import json
import math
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
import torch
from tools.train_joint_evidence_20261202 import RUN,load_data,reader_probabilities
from tools.evaluate_publication_acquisition_20261202 import paired_difference
from training.joint_evidence import observed_inputs,predict_values,allocate_joint,loss_grid,action_targets
from training.data import sha256
from tools.train_joint_interactions_20261202 import predict_heads
from tools.train_pooled_interaction_20261202 import corrected_values
from tools.train_reader_response_20261202 import predict_response


def measures(probability,label):
    calls=probability>.5
    return dict(errors=int((calls!=label).sum()),fn=int(((label==1)&~calls).sum()),fp=int(((label==0)&calls).sum()),
        brier=float(np.mean((probability-label)**2)),risk=float(np.mean((calls!=label)+.1*(probability-label)**2)))


def read_group(group):
    data={key:[] for key in ['embeddings','features','quality','primary_scores','secondary_scores']}
    for cache in group.cache:
        with np.load(ROOT/cache) as values:
            for key in data:
                data[key].append(values[key])
    return {key:np.stack(value).astype(np.float32) for key,value in data.items()}


def main():
    torch.set_num_threads(4)
    started=time.time()
    readers=joblib.load(RUN/'readers.joblib')
    models={name:joblib.load(RUN/f'values-{name}.joblib') for name in ['response','current_only']}
    interaction_model=joblib.load(RUN/'interactions/values.joblib')
    pooled_model=joblib.load(RUN/'pooled_interaction/values.joblib')
    response_model=joblib.load(RUN/'reader_response/values.joblib')
    detail=joblib.load(ROOT/'runs/publication_acquisition_20261201/detail_tree.joblib')
    table=pd.read_csv(RUN/'scenario-index-evaluation.csv',keep_default_na=False)
    budgets=[(r,c) for r in [0,.1,.3,.6,.9] for c in [0,.1,.3,.6,1.0]]
    rows=[]
    decisions=[]
    trajectories=[]
    for (domain,source),group in table.groupby(['domain','source']):
        group=group.reset_index(drop=True)
        data=read_group(group)
        primary,pair,secondary=reader_probabilities(readers['calibrators'],data)
        probability=np.stack([primary,pair],axis=-1).reshape(-1,16)
        inputs=observed_inputs(data,readers['pca'],primary,pair,secondary,True)
        values=predict_values(models['response'],inputs)
        interaction_values=predict_heads(interaction_model,inputs)
        current=predict_values(models['current_only'],observed_inputs(data,readers['pca'],primary,pair,secondary,False))
        pooled=corrected_values(pooled_model['model'],current,inputs,pooled_model['alpha'])
        teacher,forecast=predict_response(response_model,inputs,True)
        flattened=data['features'].reshape(-1,data['features'].shape[-1])
        detail_gain=np.mean([np.column_stack([head.predict(flattened) for head in heads]) for heads in detail['models']],axis=0).reshape(-1,8,3)
        simple=np.zeros_like(values)
        for state in range(16):
            camera=state//2
            simple[:,state,:3]=detail_gain[:,camera]
            simple[:,state,3]=1-np.abs(2*primary[:,camera]-1)
        rng=np.random.default_rng(20261202+int.from_bytes(source.encode()[:4],'little'))
        random_values=rng.random(values.shape)
        target=action_targets(primary,pair,group.label.to_numpy())
        policy_cache=RUN/'policy-cache'
        policy_cache.mkdir(exist_ok=True)
        safe_source=source.replace('/','_').replace(' ','_')
        np.savez(policy_cache/f'{domain}-{safe_source}.npz',probability=probability,
            response=values,current=current,interaction_tree=interaction_values,pooled=pooled,teacher=teacher,simple=simple,
            sample_id=group.sample_id.to_numpy(dtype=str))
        for retake_fraction,read_fraction in budgets:
            r_capacity=int(math.ceil(retake_fraction*len(group)))
            c_capacity=int(math.ceil(read_fraction*len(group)))
            policies={
                'joint_interaction':(values,True,None),
                'additive_bundle':(values,'additive',None),
                'greedy_immediate':(values,False,None),
                'capture_then_reader':(values,False,'capture_then_read'),
                'reader_then_capture':(values,False,'read_then_capture'),
                'joint_current_only':(current,True,None),
                'current_capture_then_reader':(current,False,'capture_then_read'),
                'interaction_tree':(interaction_values,True,None),
                'interaction_tree_additive':(interaction_values,'additive',None),
                'interaction_tree_greedy':(interaction_values,False,None),
                'interaction_tree_stage':(interaction_values,False,'capture_then_read'),
                'pooled_interaction':(pooled,True,None),
                'pooled_additive':(pooled,'additive',None),
                'pooled_greedy':(pooled,False,None),
                'pooled_stage':(pooled,False,'capture_then_read'),
                'teacher_interaction':(teacher,True,None),
                'teacher_additive':(teacher,'additive',None),
                'teacher_greedy':(teacher,False,None),
                'teacher_stage':(teacher,False,'capture_then_read'),
                'quality_uncertainty':(simple,False,'capture_then_read'),
                'random':(random_values,False,'capture_then_read')
            }
            if retake_fraction==.6 and read_fraction==.6:
                policies['oracle']=(target,True,None)
            if read_fraction==0:
                policies['forecast_without_reader']=(teacher,False,None)
            for policy,(scores,joint,order) in policies.items():
                states,r,c,steps=allocate_joint(scores,r_capacity,c_capacity,joint,order)
                p=forecast[np.arange(len(group)),states] if policy=='forecast_without_reader' else probability[np.arange(len(group)),states]
                result=measures(p,group.label.to_numpy())
                rows.append(dict(domain=domain,source=source,policy=policy,retake_fraction=retake_fraction,read_fraction=read_fraction,
                    images=len(group),retakes=int(r.sum()),reader_calls=int(c.sum()),**result,
                    bundles=sum(step[2]==step[3]==1 for step in steps),
                    final_read_images=int((states%2).sum())))
                if retake_fraction==.6 and read_fraction==.6:
                    frame=group[['sample_id','source','domain','related_group','label']].copy()
                    frame['policy']=policy
                    frame['probability']=p
                    frame['call']=p>.5
                    frame['state']=states
                    frame['retakes']=r
                    frame['reader_calls']=c
                    decisions.append(frame)
                    if policy in ['joint_interaction','additive_bundle','greedy_immediate']:
                        for row,action,rr,cc,before,after in steps:
                            trajectories.append(dict(domain=domain,source=source,sample_id=group.iloc[row].sample_id,policy=policy,
                                action=action,retakes=rr,reader_calls=cc,before=before,after=after))
        print(f'joint evaluation {domain} {source}: {len(group)} images',flush=True)
    source_results=pd.DataFrame(rows)
    source_results.to_csv(RUN/'source-budget.csv',index=False)
    decisions=pd.concat(decisions,ignore_index=True)
    decisions.to_csv(RUN/'primary-decisions.csv',index=False)
    pd.DataFrame(trajectories).to_csv(RUN/'primary-trajectories.csv',index=False)
    aggregate=[]
    for (domain,policy,r,c),group in source_results.groupby(['domain','policy','retake_fraction','read_fraction']):
        record=dict(domain=domain,policy=policy,retake_fraction=float(r),read_fraction=float(c))
        for key in ['images','retakes','reader_calls','errors','fn','fp','bundles','final_read_images']:
            record[key]=int(group[key].sum())
        for key in ['brier','risk']:
            record[key]=float(np.average(group[key],weights=group.images))
        aggregate.append(record)
    paired=[]
    for domain,domain_rows in decisions.groupby('domain'):
        for control in ['additive_bundle','greedy_immediate','capture_then_reader','reader_then_capture','joint_current_only','quality_uncertainty','random']:
            for source in ['ALL',*sorted(domain_rows.source.unique())]:
                selected=domain_rows if source=='ALL' else domain_rows[domain_rows.source.eq(source)]
                a=selected[selected.policy.eq('joint_interaction')].sort_values('sample_id').reset_index(drop=True)
                b=selected[selected.policy.eq(control)].sort_values('sample_id').reset_index(drop=True)
                assert a.sample_id.tolist()==b.sample_id.tolist()
                assert a.retakes.sum()==b.retakes.sum() and a.reader_calls.sum()==b.reader_calls.sum()
                delta=(a.call!=a.label).astype(int).to_numpy()-(b.call!=b.label).astype(int).to_numpy()
                paired.append(dict(domain=domain,source=source,candidate='joint_interaction',control=control,
                    errors_delta=int(delta.sum()),**paired_difference(delta,a.related_group.to_numpy(),2000,20261202)))
        for control in ['interaction_tree_additive','interaction_tree_greedy','interaction_tree_stage','current_capture_then_reader','capture_then_reader','quality_uncertainty']:
            for source in ['ALL',*sorted(domain_rows.source.unique())]:
                selected=domain_rows if source=='ALL' else domain_rows[domain_rows.source.eq(source)]
                a=selected[selected.policy.eq('interaction_tree')].sort_values('sample_id').reset_index(drop=True)
                b=selected[selected.policy.eq(control)].sort_values('sample_id').reset_index(drop=True)
                assert a.sample_id.tolist()==b.sample_id.tolist()
                assert a.retakes.sum()==b.retakes.sum() and a.reader_calls.sum()==b.reader_calls.sum()
                delta=(a.call!=a.label).astype(int).to_numpy()-(b.call!=b.label).astype(int).to_numpy()
                paired.append(dict(domain=domain,source=source,candidate='interaction_tree',control=control,
                    errors_delta=int(delta.sum()),**paired_difference(delta,a.related_group.to_numpy(),2000,20261202)))
        for control in ['pooled_additive','pooled_greedy','pooled_stage','current_capture_then_reader','capture_then_reader','quality_uncertainty']:
            for source in ['ALL',*sorted(domain_rows.source.unique())]:
                selected=domain_rows if source=='ALL' else domain_rows[domain_rows.source.eq(source)]
                a=selected[selected.policy.eq('pooled_interaction')].sort_values('sample_id').reset_index(drop=True)
                b=selected[selected.policy.eq(control)].sort_values('sample_id').reset_index(drop=True)
                assert a.sample_id.tolist()==b.sample_id.tolist()
                assert a.retakes.sum()==b.retakes.sum() and a.reader_calls.sum()==b.reader_calls.sum()
                delta=(a.call!=a.label).astype(int).to_numpy()-(b.call!=b.label).astype(int).to_numpy()
                paired.append(dict(domain=domain,source=source,candidate='pooled_interaction',control=control,
                    errors_delta=int(delta.sum()),**paired_difference(delta,a.related_group.to_numpy(),2000,20261202)))
        for control in ['teacher_additive','teacher_greedy','teacher_stage','current_capture_then_reader','capture_then_reader','quality_uncertainty']:
            for source in ['ALL',*sorted(domain_rows.source.unique())]:
                selected=domain_rows if source=='ALL' else domain_rows[domain_rows.source.eq(source)]
                a=selected[selected.policy.eq('teacher_interaction')].sort_values('sample_id').reset_index(drop=True)
                b=selected[selected.policy.eq(control)].sort_values('sample_id').reset_index(drop=True)
                assert a.sample_id.tolist()==b.sample_id.tolist()
                assert a.retakes.sum()==b.retakes.sum() and a.reader_calls.sum()==b.reader_calls.sum()
                delta=(a.call!=a.label).astype(int).to_numpy()-(b.call!=b.label).astype(int).to_numpy()
                paired.append(dict(domain=domain,source=source,candidate='teacher_interaction',control=control,
                    errors_delta=int(delta.sum()),**paired_difference(delta,a.related_group.to_numpy(),2000,20261202)))
    summary=dict(status='complete',evaluation_images=int(table.sample_id.nunique()),evaluation_sources=int(table.source.nunique()),
        scope='existing cross-source simulator cohort; new shared two-reader outcome functions fitted only on policy training',
        primary_retakes=.6,primary_reader_calls=.6,records=aggregate,paired_primary_budget=paired,
        action_semantics='a new photograph resets additional-reader status; camera+reader bundles reserve both resources',
        bundle_price='gain per sum of consumed remaining-budget fractions; identical for direct and additive bundles',
        elapsed_seconds=time.time()-started,artifacts={name:sha256(RUN/name) for name in ['readers.joblib','values-response.joblib','values-current_only.joblib']} )
    (RUN/'evaluation-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps([r for r in aggregate if r['retake_fraction']==.6 and r['read_fraction']==.6],indent=2),flush=True)


if __name__=='__main__':
    main()
