"""Canonicalize every view with the serving Pillow/JPEG codec while preserving prior runs."""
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
import PIL
from PIL import Image,features as pillow_features
import torch
from torchvision.models import resnet50
from training.native_roi import matched_antialiased_crops
from training.active_capture import detail_features
from training.data import sha256

BASE=ROOT/'runs/native_roi_20261202'
RUN=BASE/'canonical'


class Photos(torch.utils.data.Dataset):
    def __init__(self,rows):self.rows=rows.reset_index(drop=True)
    def __len__(self):return len(self.rows)
    def __getitem__(self,i):
        row=self.rows.iloc[i]
        with Image.open(ROOT/row.actual_source_path) as im:
            high,low,preview,_=matched_antialiased_crops(im,json.loads(row.box_320))
        pixels=np.stack([np.asarray(high),np.asarray(low)])
        local_features=detail_features(cv2.resize(np.asarray(low),(128,128)))
        return torch.from_numpy(pixels.copy()).permute(0,3,1,2),local_features,i


def main():
    torch.set_num_threads(4);cv2.setNumThreads(1)
    RUN.mkdir(parents=True,exist_ok=True)
    table=pd.read_csv(ROOT/'data/prepared/native_roi_refined_20261202/manifest.csv',keep_default_na=False,low_memory=False)
    unique=table.drop_duplicates('sha256').reset_index(drop=True)
    index=pd.read_csv(BASE/'refined/evidence-index.csv',keep_default_na=False)
    assert unique.sha256.tolist()==index.sha256.tolist()
    # Base global descriptors were generated in this same serving environment.
    with np.load(BASE/'evidence.npz') as f:data={key:f[key] for key in f.files}
    with np.load(BASE/'refined/evidence.npz') as f:data['features']=f['features'].copy()
    data['local_embeddings']=np.empty((len(unique),2,2048),dtype=np.float16)
    model=resnet50(weights=None);model.fc=torch.nn.Linear(2048,1)
    model.load_state_dict(torch.load(BASE/'refined/reader/best.pt',map_location='cpu',weights_only=False)['model'])
    model.cuda().eval();encoder=torch.nn.Sequential(*list(model.children())[:-1]).eval()
    mean=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    loader=torch.utils.data.DataLoader(Photos(unique),batch_size=16,num_workers=2,pin_memory=True)
    started=time.time()
    for pixels,local_features,indices in loader:
        x=pixels.flatten(0,1).cuda().float()/255
        with torch.inference_mode(),torch.autocast('cuda'):
            embedding=encoder((x-mean)/std).flatten(1)
            p=model.fc(embedding).reshape(-1,2).sigmoid().float().cpu().numpy()
        ids=indices.numpy()
        data['native'][ids]=p[:,0];data['low'][ids]=p[:,1]
        data['local_embeddings'][ids]=embedding.float().cpu().numpy().reshape(-1,2,2048).astype(np.float16)
        data['features'][ids,:28]=local_features.numpy()
        done=int(ids[-1])+1
        if done%256==0 or done==len(unique):
            state=dict(stage='caching',completed=done,total=len(unique),elapsed_seconds=time.time()-started)
            (RUN/'cache-status.json').write_text(json.dumps(state),encoding='utf-8');print(json.dumps(state),flush=True)
    np.savez(RUN/'evidence.npz',**data)
    index.to_csv(RUN/'evidence-index.csv',index=False)
    table['mapping_version']=4
    table['native_path']='';table['low_path']=''
    table['pixel_provider']='canonical serving Pillow on demand'
    table['pillow_version']=PIL.__version__
    out=ROOT/'data/prepared/native_roi_canonical_20261202'
    out.mkdir(parents=True,exist_ok=True);table.to_csv(out/'manifest.csv',index=False)
    summary=dict(status='complete',unique_photos=len(unique),manifest_path=(out/'manifest.csv').relative_to(ROOT).as_posix(),
        pillow_version=PIL.__version__,jpeg_version=pillow_features.version('jpg'),libjpeg_turbo_version=pillow_features.version('libjpeg_turbo'),
        local_encoder_sha256=sha256(BASE/'refined/reader/best.pt'),global_evidence='unchanged serving-environment base thumbnail descriptors',
        crop='1.25 disc diameters; full-field fallback; same antialiased canonical decoder for native and low views',
        evidence_sha256=sha256(RUN/'evidence.npz'),manifest_sha256=sha256(out/'manifest.csv'),elapsed_seconds=time.time()-started)
    (RUN/'cache-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
