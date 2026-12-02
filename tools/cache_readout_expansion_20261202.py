"""Expand computational-readout supervision to the entire disease training pool."""
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS','4')
import cv2
import numpy as np
import pandas as pd
from PIL import Image,ImageOps
import torch
from torchvision.models import efficientnet_b0,resnet50
from training.fundus_acquisition import FundusAcquisitionSimulator
from training.active_capture import detail_features,region_masks
from training.pixel_quality import PixelQualityPredictor
from training.disc_segmenter import SegmentedDiscLocator
from training.disc_regions import square
from training.data import sha256

RUN=ROOT/'runs/selective_readout_20261202'
SIM=None


def initialize():
    global SIM
    cv2.setNumThreads(1)
    SIM=FundusAcquisitionSimulator()


def prepare(row):
    with Image.open(ROOT/'data'/row['path']) as photo:
        reference=np.asarray(ImageOps.pad(photo.convert('RGB'),(max(photo.size),)*2,color=0).resize((320,320),Image.Resampling.BILINEAR))
    seed=20261202+int(row['sha256'][:8],16)
    parameters=SIM.parameters(seed)
    action=int(np.random.default_rng(seed+900000).integers(3))
    views=[]
    for domain in ['cofe_partial','arcnet_partial']:
        states=SIM.states(reference,parameters,domain)
        views.extend(states[[0,1<<action]])
    unique=[]
    inverse=[]
    seen={}
    import hashlib
    for view in views:
        key=hashlib.blake2b(view.tobytes()).digest()
        if key not in seen:
            seen[key]=len(unique)
            unique.append(view)
        inverse.append(seen[key])
    return row,reference,np.stack(unique),np.asarray(inverse),action


def main():
    RUN.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(4)
    cv2.setNumThreads(1)
    primary=efficientnet_b0(weights=None)
    primary.classifier[1]=torch.nn.Linear(1280,1)
    primary.load_state_dict(torch.load(ROOT/'runs/robust_backbone_20261202/best.pt',map_location='cpu',weights_only=False)['model'])
    secondary=resnet50(weights=None)
    secondary.fc=torch.nn.Linear(2048,1)
    secondary.load_state_dict(torch.load(ROOT/'runs/research_followup_20261121/seed20261115/resnet50/validation_checkpoints/update_002400.pt',map_location='cpu',weights_only=True)['model'])
    primary.cuda().eval()
    secondary.cuda().eval()
    quality=PixelQualityPredictor(ROOT/'runs/pixel_quality_20261201/best.pt','cuda')
    locator=SegmentedDiscLocator(ROOT/'runs/capture_20261201/segmentation/best.pt','cuda')
    mean=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    manifest=ROOT/'data/prepared/expanded_20261113/manifest.csv'
    table=pd.read_csv(manifest,keep_default_na=False)
    table=table[table['split'].eq('train')].sort_values('sample_id').reset_index(drop=True)
    records=table.to_dict('records')
    for row in records:
        row['cache']=(RUN/'expansion-cache'/(row['sample_id'].replace(':','_')+'.npz')).relative_to(ROOT).as_posix()
    pending=[row for row in records if not (ROOT/row['cache']).exists()]
    started=time.time()
    with ProcessPoolExecutor(max_workers=4,initializer=initialize) as pool:
        futures={}
        submitted=0
        for i,row in enumerate(pending):
            if i not in futures:futures[i]=pool.submit(prepare,row)
            while submitted<min(len(pending),i+8):
                if submitted not in futures:futures[submitted]=pool.submit(prepare,pending[submitted])
                submitted+=1
            metadata,reference,views,inverse,action=futures.pop(i).result()
            location=locator.locate_disc(reference)
            box=square(location.center_xy,max(4,round(2*location.diameter_px))) if location.status=='ok' else (96,96,224,224)
            box=(max(0,box[0]),max(0,box[1]),min(320,box[2]),min(320,box[3]))
            x=torch.from_numpy(views).permute(0,3,1,2).cuda().float()/255
            with torch.inference_mode(),torch.autocast('cuda'):
                encoding=primary.avgpool(primary.features((x-mean)/std)).flatten(1)
                ps=primary.classifier(encoding).flatten().sigmoid().float().cpu().numpy()
                ss=secondary((x-mean)/std).flatten().sigmoid().float().cpu().numpy()
                pixel=quality.model((x-mean)/std).softmax(1).float().cpu().numpy()
            field=reference.max(2)>8
            features=[]
            for view,q in zip(views,pixel):
                crop=np.asarray(Image.fromarray(view).crop(box).resize((128,128),Image.Resampling.BILINEAR))
                global_crop=cv2.resize(view,(128,128),interpolation=cv2.INTER_LINEAR)
                x1,y1,x2,y2=box
                local=np.stack([cv2.resize(v[y1:y2,x1:x2],(128,128)) for v in q])
                parts=[]
                for region in ['superior','inferior','center']:
                    mask=region_masks(128)[region]
                    parts.extend(local[1:,mask].mean(1))
                parts.extend(q[1:,field].mean(1))
                features.append(np.r_[detail_features(crop),detail_features(global_crop),parts])
            path=ROOT/metadata['cache']
            path.parent.mkdir(parents=True,exist_ok=True)
            temporary=path.with_suffix('.tmp.npz')
            np.savez(temporary,features=np.stack(features)[inverse].reshape(2,2,-1).astype(np.float32),
                embeddings=encoding.float().cpu().numpy()[inverse].reshape(2,2,1280).astype(np.float16),
                primary_scores=ps[inverse].reshape(2,2),secondary_scores=ss[inverse].reshape(2,2),camera_action=action,
                identical=np.array([inverse[0]==inverse[1],inverse[2]==inverse[3]]))
            os.replace(temporary,path)
            if (i+1)%100==0 or i+1==len(pending):
                state=dict(stage='caching',completed=len(records)-len(pending)+i+1,total=len(records),elapsed_seconds=time.time()-started)
                (RUN/'expansion-status.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
                print(json.dumps(state),flush=True)
    rows=[]
    for record in records:
        for domain,index in [('cofe_partial',0),('arcnet_partial',1)]:
            rows.append(dict(record,domain=domain,domain_index=index))
    pd.DataFrame(rows).to_csv(RUN/'expansion-index.csv',index=False)
    summary=dict(status='complete',images=len(table),episodes=len(rows),sources=table.source.value_counts().to_dict(),
        manifest_sha256=sha256(manifest),action_assignment='one independent randomized prescribed adjustment per photo, before two-domain replay',
        interpretation='readers frozen; training-source images now supervise computational readout value',code_sha256=sha256(Path(__file__)))
    (RUN/'expansion-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    (RUN/'expansion-status.json').write_text(json.dumps(dict(stage='complete')),encoding='utf-8')


if __name__=='__main__':main()
