"""Calibrate within-eye preference with the existing 60-pair Real Fundus split."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import joblib
import numpy as np
import pandas as pd
from PIL import Image
from scipy.optimize import minimize
import torch
from training.active_capture import detail_features
from training.disc_regions import square
from training.disc_segmenter import SegmentedDiscLocator
from training.capture_quality import assess_capture
from training.data import sha256


def main():
    torch.set_num_threads(4)
    out=ROOT/'runs/active_capture_20261201'
    cache=out/'paired-ranker-features.csv'
    if not cache.exists():
        pairs=pd.read_csv(ROOT/'docs/progress/2026-11-29/paired-replay.csv',dtype={'pair_id':str})
        locator=SegmentedDiscLocator(ROOT/'runs/capture_20261201/segmentation/best.pt','cuda')
        results=[]
        with ZipFile(ROOT/'data/external/real_fundus/Real_Fundus.zip') as archive:
            for row in pairs.itertuples():
                for grade in ('low','high'):
                    source=archive.open(getattr(row,grade+'_image')) if row.source=='Real Fundus' else (ROOT/'data/external_quality/hrf_same_eye_quality_pairs'/getattr(row,grade+'_image')).open('rb')
                    with source,Image.open(source) as image:
                        rgb=np.asarray(image.convert('RGB'))
                    location=locator.locate_disc(rgb)
                    quality=assess_capture(rgb,location)
                    if location.status=='ok':
                        crop=np.asarray(Image.fromarray(rgb).crop(square(location.center_xy,round(2*location.diameter_px))).resize((128,128),Image.Resampling.BILINEAR))
                        local=detail_features(crop)[[2,9,16]]
                    else:local=[np.nan]*3
                    results.append(dict(source=row.source,pair_id=row.pair_id,role=row.role,grade=grade,q=getattr(row,'q_'+grade),
                        global_sharp=quality['whole_sharpness'],superior=local[0],inferior=local[1],center=local[2]))
        pd.DataFrame(results).to_csv(cache,index=False)
    table=pd.read_csv(cache,dtype={'pair_id':str})
    columns=['q','global_sharp','superior','inferior','center']
    cal=table[table.role.eq('calibration')]
    assert len(cal)==120 and set(cal.source)=={'Real Fundus'}
    means=cal[columns].mean().to_numpy()
    scale=cal[columns].std().to_numpy().clip(.01)
    differences=[]
    for _,group in cal.groupby('pair_id'):
        values=group.set_index('grade')[columns].fillna(dict(zip(columns,means)))
        differences.append((values.loc['high'].to_numpy()-values.loc['low'].to_numpy())/scale)
    differences=np.asarray(differences)
    def loss(w):
        return np.logaddexp(0,-differences@w).mean()+.05*np.sum(w*w)
    result=minimize(loss,np.full(5,.2),bounds=[(0,None)]*5,method='L-BFGS-B')
    assert result.success,result.message
    payload=dict(mean=means,scale=scale,weights=result.x,local_mean=means[2:],local_scale=scale[2:],
        calibration='60 existing Real Fundus calibration pairs; positive-weight paired logistic preference')
    joblib.dump(payload,out/'capture-ranker.joblib')
    records=[]
    for role,group in table.groupby('role'):
        correct=0
        for _,pair in group.groupby(['source','pair_id']):
            values=pair.set_index('grade')[columns].fillna(dict(zip(columns,means)))
            utility=((values-means)/scale).to_numpy()@result.x
            order=values.index.tolist()
            correct+=int(utility[order.index('high')]>utility[order.index('low')])
        records.append(dict(role=role,pairs=len(group)//2,higher_reference_selected=correct))
    summary=dict(status='complete',training_pairs=60,features=columns,weights=result.x.tolist(),evaluation=records,
        checkpoint_sha256=sha256(out/'capture-ranker.joblib'),labels='existing reference higher/lower quality pairs')
    (out/'ranker-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
