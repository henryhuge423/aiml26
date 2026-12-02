"""Reuse fixed global evidence while measuring the tighter native/low-resolution crops."""
import argparse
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
from PIL import Image
import torch
from torchvision.models import resnet50
from training.active_capture import detail_features
from training.native_roi import cheap_geometry
from training.data import sha256

BASE=ROOT/'runs/native_roi_20261202'
RUN=BASE/'refined'


class Photos(torch.utils.data.Dataset):
    def __init__(self,rows):self.rows=rows.reset_index(drop=True)
    def __len__(self):return len(self.rows)
    def __getitem__(self,i):
        r=self.rows.iloc[i]
        pixels=[]
        for key in ['native_path','low_path']:
            with Image.open(ROOT/r[key]) as im:pixels.append(np.asarray(im.convert('RGB')).copy())
        features=detail_features(cv2.resize(pixels[1],(128,128)))
        geometry=cheap_geometry(r.original_width,r.original_height,r.disc_diameter_320,json.loads(r.box_320),str(r.locator_fallback).lower()=='true')
        return torch.from_numpy(np.stack(pixels)).permute(0,3,1,2),features,geometry,i


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--wait',action='store_true')
    args=parser.parse_args()
    if args.wait:
        while not (BASE/'cache-summary.json').exists() or not (RUN/'reader/training-summary.json').exists():time.sleep(5)
    torch.set_num_threads(4)
    cv2.setNumThreads(1)
    manifest=ROOT/'data/prepared/native_roi_refined_20261202/manifest.csv'
    table=pd.read_csv(manifest,keep_default_na=False,low_memory=False).drop_duplicates('sha256').reset_index(drop=True)
    old_index=pd.read_csv(BASE/'evidence-index.csv',keep_default_na=False)
    assert table.sha256.tolist()==old_index.sha256.tolist()
    with np.load(BASE/'evidence.npz') as f:data={key:f[key] for key in f.files}
    model=resnet50(weights=None)
    model.fc=torch.nn.Linear(2048,1)
    model.load_state_dict(torch.load(RUN/'reader/best.pt',map_location='cpu',weights_only=False)['model'])
    model.cuda().eval()
    encoder=torch.nn.Sequential(*list(model.children())[:-1]).eval()
    data['local_embeddings']=np.empty((len(table),2,2048),dtype=np.float16)
    mean=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    loader=torch.utils.data.DataLoader(Photos(table),batch_size=16,num_workers=2,pin_memory=True)
    started=time.time()
    for pixels,features,geometry,indices in loader:
        x=pixels.flatten(0,1).cuda().float()/255
        with torch.inference_mode(),torch.autocast('cuda'):
            embedding=encoder((x-mean)/std).flatten(1)
            score=model.fc(embedding).reshape(-1,2).sigmoid().float().cpu().numpy()
        ids=indices.numpy()
        data['native'][ids]=score[:,0]
        data['low'][ids]=score[:,1]
        data['local_embeddings'][ids]=embedding.float().cpu().numpy().reshape(-1,2,2048).astype(np.float16)
        data['features'][ids,:28]=features.numpy()
        data['features'][ids,-8:]=geometry.numpy()
        done=int(ids[-1])+1
        if done%256==0 or done==len(table):
            state=dict(stage='caching',completed=done,total=len(table),elapsed_seconds=time.time()-started)
            (RUN/'cache-status.json').write_text(json.dumps(state),encoding='utf-8')
            print(json.dumps(state),flush=True)
    np.savez(RUN/'evidence.npz',**data)
    old_index.to_csv(RUN/'evidence-index.csv',index=False)
    old=json.loads((BASE/'cache-summary.json').read_text())
    summary=dict(status='complete',unique_photos=len(table),local_sha256=sha256(RUN/'reader/best.pt'),
        evidence_sha256=sha256(RUN/'evidence.npz'),manifest_sha256=sha256(manifest),manifest_path=manifest.relative_to(ROOT).as_posix(),
        inherited_global_evidence=old,quality_region='original 2-disc-diameter neighborhood; fixed global quality teacher supervision reused',
        crop='1.25 diameters; full-field fallback; antialiased matching physical boxes',elapsed_seconds=time.time()-started)
    (RUN/'cache-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
