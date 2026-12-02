"""Check per-photo diagnostic agreement with all-native processing, not just error counts."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/native_roi_20261202/conditioned'


def main():
    global RUN
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',default='runs/native_roi_20261202/canonical_conditioned')
    args=parser.parse_args()
    RUN=ROOT/args.run
    decisions=pd.read_csv(RUN/'request-decisions.csv')
    index=pd.read_csv(RUN/'evidence-index.csv')
    lookup=dict(zip(index.actual_source_sha256,range(len(index))))
    with np.load(RUN/'evidence.npz') as values:
        primary=values['primary'].copy();native=values['native'].copy();low=values['low'].copy()
    result=[]
    for scope,group in decisions.groupby('scope'):
        all_read=group[group.fraction.eq(1)&group.policy.eq('native_task_value')].set_index('actual_source_sha256')
        sparse=group[group.fraction.eq(.3)&group.policy.eq('native_uncertainty')].set_index('actual_source_sha256').loc[all_read.index]
        ids=np.array([lookup[s] for s in all_read.index])
        changed=(native[ids]>.5)!=(primary[ids]>.5)
        requested=sparse.requested.to_numpy()
        uncertainty=1-np.abs(2*primary[ids]-1)
        chosen=np.argsort(-uncertainty,kind='stable')[:int(np.ceil(.3*len(ids)))]
        low_sparse=primary[ids].copy();low_sparse[chosen]=low[ids][chosen]
        low_changed=(low[ids]>.5)!=(primary[ids]>.5)
        result.append(dict(scope=scope,photos=len(all_read),calls=int(requested.sum()),
            changed_diagnoses_with_all_native=int(changed.sum()),changed_cases_selected=int((changed&requested).sum()),
            class_differences_from_all_native=int(((all_read.prediction>.5)!=(sparse.prediction>.5)).sum()),
            cheap_errors=int(((primary[ids]>.5)!=all_read.label).sum()),
            all_native_errors=int(((native[ids]>.5)!=all_read.label).sum()),
            sparse_errors=int(((sparse.prediction>.5)!=sparse.label).sum()),
            all_low_errors=int(((low[ids]>.5)!=all_read.label).sum()),
            sparse_low_errors=int(((low_sparse>.5)!=all_read.label).sum()),
            sparse_low_class_differences=int(((low_sparse>.5)!=(low[ids]>.5)).sum()),
            low_changed_diagnoses=int(low_changed.sum())))
    (RUN/'sparse-equivalence-summary.json').write_text(json.dumps(dict(status='complete',records=result),indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
