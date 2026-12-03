"""Summarize independent blinded ratings; never fill missing clinical observations."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import cohen_kappa_score

FIELDS=['disc_complete','superior_rim_gradable','inferior_rim_gradable','cup_boundary_gradable']


def analyze(reader_path,key):
    rows=pd.read_csv(reader_path,keep_default_na=False,dtype=str)
    if not rows.image_id.is_unique or set(rows.image_id)!=set(key.image_id):
        raise ValueError('Reader identities must exactly match the 156 blinded photographs')
    for field in FIELDS:
        if not set(rows[field]).issubset({'','Y','N','U'}):
            raise ValueError(f'Invalid rating in {field}')
    rows['complete']=rows[FIELDS].ne('').all(axis=1)
    # Primary endpoint: superior and inferior rim both Y; U and N are failures.
    rows['primary_complete']=rows[['superior_rim_gradable','inferior_rim_gradable']].ne('').all(axis=1)
    rows['gradable']=rows[['superior_rim_gradable','inferior_rim_gradable']].eq('Y').all(axis=1)
    joined=rows.merge(key,on='image_id',validate='one_to_one')
    results={}
    for source,group in joined.groupby('source'):
        complete=group.pivot(index='pair_id',columns='reference_grade',values='primary_complete')
        gradable=group.pivot(index='pair_id',columns='reference_grade',values='gradable')
        valid=complete.all(axis=1)
        paired=gradable.loc[valid]
        recovered=int((~paired.low & paired.high).sum())
        lost=int((paired.low & ~paired.high).sum())
        n=len(paired)
        rng=np.random.default_rng(20261201)
        delta=paired.high.to_numpy().astype(int)-paired.low.to_numpy().astype(int)
        interval=np.percentile(delta[rng.integers(0,n,(2000,n))].mean(axis=1),[2.5,97.5]).tolist() if n else None
        results[source]=dict(planned_pairs=len(complete),complete_pairs=n,missing_pairs=int((~valid).sum()),
            recovered=recovered,lost=lost,net_recovery_rate=float(delta.mean()) if n else None,
            paired_95pct=interval,mcnemar_exact_p=binomtest(recovered,recovered+lost,.5).pvalue if recovered+lost else None)
    return rows,dict(images=len(rows),fully_rated=int(rows.complete.sum()),sources=results)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--reader-a',default='data/review/capture-disc-20261130/ratings-A.csv')
    parser.add_argument('--reader-b',default='data/review/capture-disc-20261130/ratings-B.csv')
    parser.add_argument('--output',default='runs/capture_20261201/reader-summary.json')
    args=parser.parse_args()
    key=pd.read_csv(ROOT/'runs/capture_disc_20261130/coordinator-key.csv',dtype={'pair_id':str})
    a,summary_a=analyze(ROOT/args.reader_a,key)
    b,summary_b=analyze(ROOT/args.reader_b,key)
    merged=a.merge(b,on='image_id',suffixes=('_a','_b'),validate='one_to_one')
    agreement={}
    for field in FIELDS:
        valid=merged[field+'_a'].ne('')&merged[field+'_b'].ne('')
        x,y=merged.loc[valid,field+'_a'],merged.loc[valid,field+'_b']
        kappa=float(cohen_kappa_score(x,y)) if len(x) and len(set(x)|set(y))>1 else None
        agreement[field]=dict(jointly_rated=int(valid.sum()),agreement=float(x.eq(y).mean()) if len(x) else None,
                              kappa=kappa if kappa is not None and np.isfinite(kappa) else None)
    result=dict(status='pending' if not summary_a['fully_rated'] and not summary_b['fully_rated'] else 'partial' if min(summary_a['fully_rated'],summary_b['fully_rated'])<156 else 'complete',
        primary_endpoint='superior and inferior rim both Y; N/U failure; blank excluded and counted',
        reader_a=summary_a,reader_b=summary_b,agreement=agreement,
        interpretation='reference quality pair direction; not a measured guided-retake effect or onsite success probability')
    path=ROOT/args.output;path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
