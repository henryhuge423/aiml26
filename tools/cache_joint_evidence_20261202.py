"""Cache two fixed readers on the same author-code acquisition interventions."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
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
from training.data import sha256
from training.fundus_acquisition import FundusAcquisitionSimulator

RUN=ROOT/'runs/joint_evidence_20261202'
PRIMARY=ROOT/'runs/robust_backbone_20261202/best.pt'
SECONDARY=ROOT/'runs/research_followup_20261121/seed20261115/resnet50/validation_checkpoints/update_002400.pt'
SIMULATOR=None


def initialize_worker():
    global SIMULATOR
    cv2.setNumThreads(1)
    SIMULATOR=FundusAcquisitionSimulator()


def render(row):
    with np.load(ROOT/row['cache']) as cached:
        parameters=json.loads(str(cached['parameters'].item()))
        old_views=cached['views']
        features=cached['features']
        quality=cached['quality']
    with Image.open(ROOT/'data'/row['path']) as image:
        reference=np.asarray(ImageOps.pad(image.convert('RGB'),(max(image.size),)*2,color=0).resize((320,320),Image.Resampling.BILINEAR))
    views=SIMULATOR.states(reference,parameters,row['domain'])
    assert np.array_equal(views[[0,7]],old_views),'Reconstructed intervention differs from the existing replay'
    unique=[]
    inverse=[]
    seen={}
    for view in views:
        key=hashlib.blake2b(view.tobytes()).digest()
        if key not in seen:
            seen[key]=len(unique)
            unique.append(view)
        inverse.append(seen[key])
    return row,np.stack(unique),np.asarray(inverse),features,quality


def write(name,value):
    (RUN/name).write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')


def main():
    global RUN
    parser=argparse.ArgumentParser()
    parser.add_argument('--role',choices=['policy_train','evaluation','all'],default='all')
    parser.add_argument('--limit',type=int)
    parser.add_argument('--workers',type=int,default=2)
    args=parser.parse_args()
    if args.limit:
        RUN=RUN/'smoke'
    RUN.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(4)
    primary=efficientnet_b0(weights=None)
    primary.classifier[1]=torch.nn.Linear(1280,1)
    primary.load_state_dict(torch.load(PRIMARY,map_location='cpu',weights_only=False)['model'])
    secondary=resnet50(weights=None)
    secondary.fc=torch.nn.Linear(2048,1)
    secondary.load_state_dict(torch.load(SECONDARY,map_location='cpu',weights_only=True)['model'])
    primary.cuda().eval()
    secondary.cuda().eval()
    mean=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    timings={}
    with torch.inference_mode(),torch.autocast('cuda'):
        dummy=torch.rand(8,3,320,320,device='cuda')
        for name,model in [('primary',primary),('secondary',secondary)]:
            for _ in range(3):model(dummy)
            torch.cuda.synchronize()
            started=time.perf_counter()
            for _ in range(10):model(dummy)
            torch.cuda.synchronize()
            timings[name]=(time.perf_counter()-started)/80
    write('binding.json',dict(primary_sha256=sha256(PRIMARY),secondary_sha256=sha256(SECONDARY),
        primary_checkpoint='additional update 600, initialized at update 2400',secondary_checkpoint='ResNet-50 update 2400 seed 20261115',
        code_sha256=sha256(Path(__file__)),simulator_code_sha256=sha256(ROOT/'training/fundus_acquisition.py'),
        image_size=320,measured_batch8_seconds_per_image=timings,scope='same previously evaluated simulator photographs; no new disease training'))
    roles=['policy_train','evaluation'] if args.role=='all' else [args.role]
    started=time.time()
    for role in roles:
        table=pd.read_csv(ROOT/f'runs/publication_acquisition_20261201/scenario-index-{role}.csv',keep_default_na=False)
        table=table[table.domain.isin(['cofe_partial','arcnet_partial'])].reset_index(drop=True)
        if args.limit:
            table=table.groupby('domain',group_keys=False).head(args.limit).reset_index(drop=True)
        rows=table.to_dict('records')
        for row in rows:
            row['new_cache']=(RUN/'cache'/role/row['sample_id'].replace(':','_')/(row['domain']+'.npz')).relative_to(ROOT).as_posix()
        todo=[row for row in rows if not (ROOT/row['new_cache']).exists()]
        with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize_worker) as pool:
            futures={}
            submitted=0
            for i,row in enumerate(todo):
                if i not in futures:
                    futures[i]=pool.submit(render,row)
                while submitted<min(len(todo),i+6):
                    if submitted not in futures:
                        futures[submitted]=pool.submit(render,todo[submitted])
                    submitted+=1
                metadata,views,inverse,features,quality=futures.pop(i).result()
                tensors=torch.from_numpy(views).permute(0,3,1,2).cuda().float()/255
                scores=[]
                second=[]
                embeddings=[]
                with torch.inference_mode(),torch.autocast('cuda'):
                    for start in range(0,len(tensors),16):
                        x=(tensors[start:start+16]-mean)/std
                        encoding=primary.avgpool(primary.features(x)).flatten(1)
                        embeddings.append(encoding.cpu().numpy())
                        scores.append(primary.classifier(encoding).flatten().sigmoid().float().cpu().numpy())
                        second.append(secondary(x).flatten().sigmoid().float().cpu().numpy())
                path=ROOT/metadata['new_cache']
                path.parent.mkdir(parents=True,exist_ok=True)
                np.savez(path,features=features,quality=quality,embeddings=np.concatenate(embeddings)[inverse].astype(np.float16),
                    primary_scores=np.concatenate(scores)[inverse],secondary_scores=np.concatenate(second)[inverse])
                if (i+1)%50==0 or i+1==len(todo):
                    state=dict(stage='caching',role=role,completed=len(rows)-len(todo)+i+1,total=len(rows),elapsed_seconds=time.time()-started)
                    write('cache-status.json',state)
                    print(json.dumps(state),flush=True)
        result=pd.DataFrame(rows)
        result['prior_cache']=result['cache']
        result['cache']=result['new_cache']
        result.drop(columns='new_cache').to_csv(RUN/f'scenario-index-{role}.csv',index=False)
        print(f'cache complete: {role}, {len(rows)} episodes',flush=True)
    write('cache-status.json',dict(stage='complete',roles=roles,limited_smoke=args.limit,elapsed_seconds=time.time()-started))


if __name__=='__main__':
    main()
