"""Compare corrected localization, local risk ranking and real same-eye selection."""
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import joblib
import numpy as np
import pandas as pd
from PIL import Image
import torch
from sklearn.metrics import roc_auc_score
from training.data import sha256
from training.disc_segmenter import SegmentedDiscLocator
from training.disc_regions import measure_regions
from training.disc_analysis import rank_errors,stable_order,METRICS
from training.disc_quality import split_guard
from training.capture_quality import assess_capture,select_capture
from tools.analyze_expansion_results_20261113 import group_weights,weighted_metrics

OUT=ROOT/'runs/capture_20261201'
OLD=ROOT/'runs/disc_quality_20261122'


def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')


def main():
    torch.set_num_threads(4)
    locator=SegmentedDiscLocator(OUT/'segmentation/best.pt','cuda' if torch.cuda.is_available() else 'cpu')
    features_path=OUT/'disc-features.csv'
    if not features_path.exists():
        original=pd.read_csv(OLD/'completion/disc_features.csv')
        split_guard(original)
        features=[]
        start=time.time()
        for i,row in enumerate(original.itertuples()):
            path=ROOT/'data'/row.path
            assert sha256(path)==row.sha256
            with Image.open(path) as image:rgb=np.asarray(image.convert('RGB'))
            location=locator.locate_disc(rgb)
            values=measure_regions(rgb,location)
            for key in ('disc_box','off_disc_box'):
                values[key]=json.dumps(values[key])
            features.append(dict(sample_id=row.sample_id,related_group=row.related_group,split=row.split,
                localization_status=location.status,center_x=location.center_xy[0],center_y=location.center_xy[1],
                diameter_px=location.diameter_px,**values))
            if (i+1)%200==0:print(f'New regional measurements {i+1}/1540; {time.time()-start:.1f}s',flush=True)
        pd.DataFrame(features).to_csv(features_path,index=False)
    features=pd.read_csv(features_path)
    split_guard(features)
    assert len(features)==1540
    columns=['sample_id','related_group','split']+[f'{r}_{m}' for r in ('whole','disc','off_disc') for m in METRICS]
    records,changes,auc_changes,all_scores=[],[],[],[]
    for seed in (20261115,20261116,20261117):
        val=pd.read_csv(OLD/f'baseline_{seed}_val.csv').sort_values('sample_id').reset_index(drop=True)
        dev=pd.read_csv(OLD/f'baseline_{seed}_boundary.csv').sort_values('sample_id').reset_index(drop=True)
        scores,fits=rank_errors(val,dev,features[columns])
        cutoff=float(np.quantile(val.loc[val.label.eq(0),'e'],.95,method='higher'))
        error=((dev.e>cutoff)!=dev.label).to_numpy()
        w=group_weights(dev.related_group.to_numpy(),2000,20261201)
        picks={}
        for method in ('disease','q','disc','off_disc','q_and_disc'):
            risk=scores[method]
            assert risk is not None
            chosen=stable_order(risk,dev.sample_id)[:78]
            reviewed=np.zeros(len(dev),dtype=bool);reviewed[chosen]=True
            misses=(dev.label.eq(1)&dev.e.le(cutoff)).to_numpy()
            false=(dev.label.eq(0)&dev.e.gt(cutoff)).to_numpy()
            records.append(dict(seed=seed,method=method,error_auc=roc_auc_score(error,risk),
                reviewed=78,captured_misses=int((reviewed&misses).sum()),captured_false_positives=int((reviewed&false).sum()),
                remaining_errors=int((error&~reviewed).sum())))
            picks[method]=reviewed
            all_scores.extend(dict(seed=seed,method=method,sample_id=identity,risk=float(score)) for identity,score in zip(dev.sample_id,risk))
        # Additional historical misses found by local measurements compared with disease + whole q.
        delta=(picks['q_and_disc'].astype(int)-picks['q'].astype(int))*misses
        changes.append(w@delta)
        auc_changes.append(weighted_metrics(error.astype(int),scores['q_and_disc'],w)['auc']-
                           weighted_metrics(error.astype(int),scores['q'],w)['auc'])
        write(f'risk-fits-{seed}.json',fits)
    pd.DataFrame(records).to_csv(OUT/'risk-by-seed.csv',index=False)
    pd.DataFrame(all_scores).to_csv(OUT/'risk-scores.csv',index=False)
    table=pd.DataFrame(records)
    effect=np.mean(changes,axis=0)
    auc_effect=np.mean(auc_changes,axis=0)
    write('risk-summary.json',dict(images=773,validation_images=767,source='AIROGS-light-v2',
        positives=380,negatives=393,capacity=78,seeds=3,mean_metrics=table.groupby('method').mean(numeric_only=True).drop(columns='seed').to_dict('index'),
        additional_misses_vs_q=float(table[table.method.eq('q_and_disc')].captured_misses.mean()-table[table.method.eq('q')].captured_misses.mean()),
        additional_misses_95pct=np.percentile(effect,[2.5,97.5]).tolist(),error_auc_increment_95pct=np.percentile(auc_effect,[2.5,97.5]).tolist(),
        association_groups=int(dev.related_group.nunique()),bootstrap_repeats=2000,fit_role='val only',evaluation_role='previously examined boundary development',
        features_sha256=sha256(features_path),protected_disease_test_inference=0))
    print('Risk comparison completed; scoring 156 real paired photographs',flush=True)
    defects=joblib.load(OUT/'defect_classifier.joblib')
    key=pd.read_csv(ROOT/'runs/capture_disc_20261130/coordinator-key.csv',dtype={'pair_id':str})
    qualities={}
    for row in key.itertuples():
        with Image.open(ROOT/'data/review/capture-disc-20261130/images'/(row.image_id+'.png')) as image:
            rgb=np.asarray(image.convert('RGB'))
        location=locator.locate_disc(rgb)
        qualities[row.image_id]=assess_capture(rgb,location,defects)
    pair_results=[]
    old_pairs=pd.read_csv(ROOT/'docs/progress/2026-11-30/capture-disc-pairs.csv',dtype={'pair_id':str}).set_index(['source','pair_id'])
    for (source,identity),group in key.groupby(['source','pair_id']):
        low=group.loc[group.reference_grade.eq('low'),'image_id'].iat[0]
        high=group.loc[group.reference_grade.eq('high'),'image_id'].iat[0]
        a,b=qualities[low],qualities[high]
        index=select_capture([dict(quality=a),dict(quality=b)])
        both_local = a['local_sharpness'] is not None and b['local_sharpness'] is not None
        fallback = not (both_local and a['localization']=='ok' and b['localization']=='ok' and
                        a['coverage'] is not None and b['coverage'] is not None and min(a['coverage'],b['coverage'])>=.9)
        old=old_pairs.loc[(source,identity)]
        pair_results.append(dict(source=source,pair_id=identity,local_high_selected=both_local and b['local_sharpness']>a['local_sharpness'],
            selected_high_with_fallback=index==1,global_fallback=fallback,both_local_measured=both_local,
            low_localization=a['localization'],high_localization=b['localization'],
            low_hints='+'.join(a['reasons']),high_hints='+'.join(b['reasons']),
            global_high_selected=bool(old.global_correct),old_local_high_selected=bool(old.local_correct),q_high_selected=bool(old.q_correct)))
    pairs=pd.DataFrame(pair_results)
    pairs.to_csv(OUT/'real-pair-selection.csv',index=False)
    write('pairs-summary.json',dict(pair_images=len(key),pairs=len(pairs),
        by_source={source:dict(pairs=len(group),new_local_selected_high=int(group.local_high_selected.sum()),
            selected_high_with_fallback=int(group.selected_high_with_fallback.sum()),global_fallback_pairs=int(group.global_fallback.sum()),
            both_local_measured=int(group.both_local_measured.sum()),global_selected_high=int(group.global_high_selected.sum()),
            previous_local_selected_high=int(group.old_local_high_selected.sum()),q_selected_high=int(group.q_high_selected.sum()),
            low_with_hints=int(group.low_hints.ne('').sum()),high_with_hints=int(group.high_hints.ne('').sum())) for source,group in pairs.groupby('source')},
        label='reference lower/higher quality; not actual first/retake order',clinical_diagnoses_available=False,
        reader_ratings_available=False,retake_success_probability_estimable=False))
    print('Real-pair selection complete',flush=True)


if __name__=='__main__':main()
