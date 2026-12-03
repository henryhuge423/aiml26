"""Evaluate the new backbone on first observations in the existing replay cohort."""
import argparse
import json
from pathlib import Path
import sys
import time
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
import torch
from torchvision.models import efficientnet_b0
from sklearn.metrics import roc_auc_score
from training.data import sha256
from tools.evaluate_publication_acquisition_20261202 import paired_difference

RUN=ROOT/'runs/robust_backbone_20261202'


def read_observation(row):
    with np.load(ROOT/row.cache) as values:
        return values['views'][0],float(values['scores'][0])


def metrics(probability,label,threshold):
    calls=probability>threshold
    return dict(errors=int((calls!=label).sum()),fn=int(((label==1)&~calls).sum()),
        fp=int(((label==0)&calls).sum()),brier=float(np.mean((probability-label)**2)),
        auc=float(roc_auc_score(label,probability)) if len(np.unique(label))==2 else None)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--wait-for-training',action='store_true')
    args=parser.parse_args()
    if args.wait_for_training:
        while not (RUN/'training-summary.json').exists():
            time.sleep(5)
    torch.set_num_threads(4)
    checkpoint=torch.load(RUN/'best.pt',map_location='cpu',weights_only=False)
    selected=checkpoint['update']
    val=pd.read_csv(RUN/f'validation-update-{selected:06d}.csv')
    calibration=val[val.source.eq('airogs-light-v2')&val.label.eq(0)]
    threshold=float(np.quantile(calibration.prediction,.95))
    model=efficientnet_b0(weights=None)
    model.classifier[1]=torch.nn.Linear(1280,1)
    model.load_state_dict(checkpoint['model'])
    model.cuda().eval()
    mean=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    episodes=pd.read_csv(ROOT/'runs/publication_acquisition_20261201/scenario-index-evaluation.csv',keep_default_na=False)
    records=[]
    started=time.time()
    pool=ThreadPoolExecutor(max_workers=8)
    for start in range(0,len(episodes),16):
        batch=episodes.iloc[start:start+16]
        loaded=list(pool.map(read_observation,batch.itertuples()))
        pixels,old=zip(*loaded)
        tensor=torch.from_numpy(np.stack(pixels)).permute(0,3,1,2).cuda().float()/255
        with torch.inference_mode(),torch.autocast('cuda'):
            prediction=model((tensor-mean)/std).flatten().sigmoid().float().cpu().numpy()
        for row,p,q in zip(batch.itertuples(),prediction,old):
            records.append(dict(sample_id=row.sample_id,source=row.source,domain=row.domain,
                related_group=row.related_group,label=int(row.label),prediction=float(p),old_prediction=q))
        if len(records)%512==0 or len(records)==len(episodes):
            state=dict(stage='evaluating',episodes=len(records),episodes_total=len(episodes),elapsed_seconds=time.time()-started)
            (RUN/'evaluation-status.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
            print(json.dumps(state),flush=True)
    pool.shutdown()
    frame=pd.DataFrame(records)
    frame.to_csv(RUN/'first-observation-predictions.csv',index=False)
    sources,pooled,paired=[],[],[]
    for domain,domain_rows in frame.groupby('domain'):
        for source in ['ALL',*sorted(domain_rows.source.unique())]:
            group=domain_rows if source=='ALL' else domain_rows[domain_rows.source.eq(source)]
            for policy,score,cut in [('old_05','old_prediction',.5),('robust_05','prediction',.5),
                ('old_calibrated','old_prediction',.5991034507751465),('robust_calibrated','prediction',threshold)]:
                item=dict(domain=domain,source=source,policy=policy,images=len(group),threshold=cut,
                    **metrics(group[score].to_numpy(),group.label.to_numpy(),cut))
                (pooled if source=='ALL' else sources).append(item)
            for calibrated in [False,True]:
                old_cut=.5991034507751465 if calibrated else .5
                new_cut=threshold if calibrated else .5
                delta=((group.prediction>new_cut)!=group.label).astype(int).to_numpy()-((group.old_prediction>old_cut)!=group.label).astype(int).to_numpy()
                paired.append(dict(domain=domain,source=source,calibrated=calibrated,errors_delta=int(delta.sum()),
                    **paired_difference(delta,group.related_group.to_numpy(),2000,20261202)))
    summary=dict(status='complete',images=int(frame.sample_id.nunique()),sources=int(frame.source.nunique()),
        scope='zero-retake first-observation inference on the existing held-out simulator cohort; exploratory followup',
        selected_additional_update=selected,model_sha256=sha256(RUN/'best.pt'),threshold=threshold,
        calibration='95th percentile of negative scores on original AIROGS validation, no evaluation threshold fitting',
        records=pooled,source_records=sources,paired=paired,elapsed_seconds=time.time()-started,
        code_sha256=sha256(Path(__file__)))
    (RUN/'evaluation-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(pooled,indent=2),flush=True)


if __name__=='__main__':
    main()
