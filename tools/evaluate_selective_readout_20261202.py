"""Separate case allocation and frame choice with a shared symmetric decoder."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import joblib
import numpy as np
import pandas as pd
import torch
from training.selective_readout import decode,risk_inputs,select_reads
from tools.train_selective_readout_20261202 import pairs_from_states,pair_information,forecast
from tools.evaluate_joint_evidence_20261202 import read_group,measures
from tools.evaluate_publication_acquisition_20261202 import paired_difference

RUN=ROOT/'runs/selective_readout_20261202/prototype'


def main():
    global RUN
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',default='runs/selective_readout_20261202/prototype')
    args=parser.parse_args()
    RUN=ROOT/args.run
    torch.set_num_threads(4)
    model=joblib.load(RUN/'models.joblib')
    table=pd.read_csv(ROOT/'runs/joint_evidence_20261202/scenario-index-evaluation.csv',keep_default_na=False)
    metrics=[]
    records=[]
    for (domain,source),rows in table.groupby(['domain','source']):
        rows=rows.reset_index(drop=True)
        data=read_group(rows)
        pairs,action=pairs_from_states(rows,data)
        views,primary,secondary=pair_information(model['readers'],pairs)
        probability=decode(model['decoder'],views,primary,secondary)
        risk=forecast(model['risk'],risk_inputs(views,primary))
        identical=np.all(views[:,0]==views[:,1],axis=1)&(primary[:,0]==primary[:,1])
        n=len(rows)
        rng=np.random.default_rng(20261202)
        random=rng.random(n)
        local_quality=pairs['features'][:,:,56:65].reshape(n,2,3,3)
        quality=-(local_quality[:,:,:,2]+.5*local_quality[:,:,:,1]).mean(-1)
        for fraction in [0,.1,.3,.6,1]:
            capacity=int(np.ceil(n*fraction))
            learned,choice,gain=select_reads(risk,capacity)
            selected=np.flatnonzero(learned)
            policies={'learned':learned}
            for name,frame in [('first',np.zeros(n,int)),('latest',np.ones(n,int)),
                ('quality',np.argmax(quality,axis=1)),('random',rng.integers(2,size=n))]:
                state=np.zeros(n,int)
                state[selected]=frame[selected]+1
                policies['same_cases_'+name]=state
            latest,_,_=select_reads(risk,capacity,'latest')
            policies['latest_risk_allocation']=latest
            for name,rank in [('uncertainty',np.abs(probability[:,0]-.5)),('random',random),('quality',quality[:,1])]:
                state=np.zeros(n,int)
                state[np.argsort(rank,kind='stable')[:capacity]]=2
                policies['latest_'+name+'_allocation']=state
            for name,state in policies.items():
                p=probability[np.arange(n),state]
                metrics.append(dict(domain=domain,source=source,policy=name,read_fraction=fraction,
                    images=n,reader_calls=int((state>0).sum()),retakes=n,**measures(p,rows.label.to_numpy())))
                if fraction==.6:
                    for row,score,s in zip(rows.itertuples(),p,state):
                        records.append(dict(domain=domain,source=source,sample_id=row.sample_id,related_group=row.related_group,
                            label=int(row.label),policy=name,prediction=float(score),reader_state=int(s)))
        for name,state,calls in [('cheap_only',0,0),('all_first',1,n),('all_latest',2,n),
            ('all_distinct_readers',3,n+int((~identical).sum()))]:
            metrics.append(dict(domain=domain,source=source,policy=name,read_fraction=None,images=n,reader_calls=calls,
                retakes=n,**measures(probability[:,state],rows.label.to_numpy())))
        print(domain,source,'complete',flush=True)
    frame=pd.DataFrame(metrics)
    frame.to_csv(RUN/'evaluation-metrics.csv',index=False)
    decisions=pd.DataFrame(records)
    decisions.to_csv(RUN/'evaluation-decisions.csv',index=False)
    totals=[]
    for (domain,policy,fraction),g in frame.groupby(['domain','policy','read_fraction'],dropna=False):
        totals.append(dict(domain=domain,policy=policy,read_fraction=None if pd.isna(fraction) else float(fraction),
            images=int(g.images.sum()),errors=int(g.errors.sum()),reader_calls=int(g.reader_calls.sum()),
            retakes=int(g.retakes.sum()),brier=float(np.average(g.brier,weights=g.images))))
    paired=[]
    for domain,g in decisions.groupby('domain'):
        base=g[g.policy.eq('learned')].set_index('sample_id')
        for name,c in g.groupby('policy'):
            c=c.set_index('sample_id').loc[base.index]
            delta=((base.prediction>.5)!=base.label).astype(int)-((c.prediction>.5)!=c.label).astype(int)
            paired.append(dict(domain=domain,comparison=name,errors_delta=int(delta.sum()),
                **paired_difference(delta.to_numpy(),base.related_group.to_numpy(),2000,20261202)))
    summary=dict(status='complete',scope='exploratory replay; both cheap photos already acquired; one prescribed retake per photo',
        images=int(table.sample_id.nunique()),sources=int(table.source.nunique()),totals=totals,paired=paired,
        allocation_unit='separate source and degradation condition; ceil(fraction * photos)',
        shared_decoder='permutation invariant convex readout; duplicated frames deduplicated')
    (RUN/'evaluation-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
