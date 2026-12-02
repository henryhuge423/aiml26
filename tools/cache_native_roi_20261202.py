"""Freeze same-photo whole-image and two-resolution local-reader evidence."""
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
from torchvision.models import resnet50,efficientnet_b0
from training.active_capture import detail_features
from training.native_roi import cheap_geometry
from training.pixel_quality import PixelQualityPredictor
from training.eyeq_quality import QualityModel
from training.data import sha256

RUN=ROOT/'runs/native_roi_20261202'


class Photos(torch.utils.data.Dataset):
    def __init__(self,rows):self.rows=rows.reset_index(drop=True)
    def __len__(self):return len(self.rows)
    def __getitem__(self,i):
        row=self.rows.iloc[i]
        pixels=[]
        for key in ['global_path','native_path','low_path']:
            with Image.open(ROOT/row[key]) as im:pixels.append(np.asarray(im.convert('RGB')).copy())
        geometry=cheap_geometry(row.original_width,row.original_height,row.disc_diameter_320,
            json.loads(row.box_320),str(row.locator_fallback).lower()=='true')
        features=np.r_[detail_features(cv2.resize(pixels[2],(128,128))),
            detail_features(cv2.resize(pixels[0],(128,128))),geometry].astype(np.float32)
        return torch.from_numpy(np.stack(pixels)).permute(0,3,1,2),features,i


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--wait-for-training',action='store_true')
    args=parser.parse_args()
    if args.wait_for_training:
        while not (RUN/'reader/training-summary.json').exists():time.sleep(5)
    torch.set_num_threads(4)
    cv2.setNumThreads(1)
    table=pd.read_csv(ROOT/'data/prepared/native_roi_20261202/manifest.csv',keep_default_na=False)
    rows=table.drop_duplicates('sha256').reset_index(drop=True)
    primary=efficientnet_b0(weights=None)
    primary.classifier[1]=torch.nn.Linear(1280,1)
    primary.load_state_dict(torch.load(ROOT/'runs/robust_backbone_20261202/best.pt',map_location='cpu',weights_only=False)['model'])
    local=resnet50(weights=None)
    local.fc=torch.nn.Linear(2048,1)
    local.load_state_dict(torch.load(RUN/'reader/best.pt',map_location='cpu',weights_only=False)['model'])
    global_secondary=resnet50(weights=None)
    global_secondary.fc=torch.nn.Linear(2048,1)
    global_secondary.load_state_dict(torch.load(ROOT/'runs/research_followup_20261121/seed20261115/resnet50/validation_checkpoints/update_002400.pt',map_location='cpu',weights_only=True)['model'])
    primary.cuda().eval()
    local.cuda().eval()
    global_secondary.cuda().eval()
    quality=PixelQualityPredictor(ROOT/'runs/pixel_quality_20261201/best.pt','cuda')
    quality_teachers=[]
    for path in ['runs/formal_v3/quality_student/best.pt','runs/eyeq_quality_v1/quality_student/best.pt']:
        student=efficientnet_b0(weights=None)
        student.classifier[1]=torch.nn.Linear(1280,1)
        payload=torch.load(ROOT/path,map_location='cpu',weights_only=False)
        if path.startswith('runs/eyeq'):
            teacher=QualityModel(student)
        else:teacher=student
        teacher.load_state_dict(payload['model'])
        quality_teachers.append(teacher.cuda().eval())
    mean=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    loader=torch.utils.data.DataLoader(Photos(rows),batch_size=8,num_workers=2,pin_memory=True)
    data={key:[] for key in ['embeddings','primary','native','low','global_secondary','features','quality','global_quality']}
    started=time.time()
    for pixels,features,indices in loader:
        x=pixels.cuda().float()/255
        with torch.inference_mode(),torch.autocast('cuda'):
            global_x=(x[:,0]-mean)/std
            embedding=primary.avgpool(primary.features(global_x)).flatten(1)
            p=primary.classifier(embedding).flatten().sigmoid()
            scores=local((x[:,1:].flatten(0,1)-mean)/std).reshape(-1,2).sigmoid()
            global_score=global_secondary(global_x).flatten().sigmoid()
            q=quality.model(global_x).softmax(1).float().cpu().numpy()
            quality_x=torch.nn.functional.interpolate(x[:,0],(384,384),mode='bilinear',align_corners=False)
            teacher_values=[]
            for teacher in quality_teachers:
                output=teacher((quality_x-mean)/std)
                if isinstance(output,tuple):output=output[0]
                teacher_values.append(output.flatten().float().cpu().numpy())
        quality_features=[]
        for i,probs,photo in zip(indices.tolist(),q,pixels[:,0].permute(0,2,3,1).numpy()):
            box=json.loads(rows.iloc[i].box_320)
            x1,y1,x2,y2=box
            roi=probs[1:,max(0,y1):min(320,y2),max(0,x1):min(320,x2)]
            field=photo.max(2)>8
            quality_features.append(np.r_[probs[1:,field].mean(1) if field.any() else np.zeros(3),
                roi.mean((1,2)) if roi.size else np.zeros(3)])
        data['embeddings'].append(embedding.float().cpu().numpy().astype(np.float16))
        data['primary'].append(p.float().cpu().numpy())
        data['native'].append(scores[:,0].float().cpu().numpy())
        data['low'].append(scores[:,1].float().cpu().numpy())
        data['global_secondary'].append(global_score.float().cpu().numpy())
        data['features'].append(features.numpy())
        data['quality'].append(np.stack(quality_features).astype(np.float32))
        data['global_quality'].append(np.column_stack(teacher_values))
        done=int(indices[-1])+1
        if done%256==0 or done==len(rows):
            state=dict(stage='caching',completed=done,total=len(rows),elapsed_seconds=time.time()-started)
            (RUN/'cache-status.json').write_text(json.dumps(state),encoding='utf-8')
            print(json.dumps(state),flush=True)
    np.savez(RUN/'evidence.npz',**{key:np.concatenate(value) for key,value in data.items()})
    rows[['sha256','actual_source_sha256']].to_csv(RUN/'evidence-index.csv',index=False)
    summary=dict(status='complete',unique_photos=len(rows),primary_sha256=sha256(ROOT/'runs/robust_backbone_20261202/best.pt'),
        local_sha256=sha256(RUN/'reader/best.pt'),quality_sha256=sha256(ROOT/'runs/pixel_quality_20261201/best.pt'),
        manifest_sha256=sha256(ROOT/'data/prepared/native_roi_20261202/manifest.csv'),
        evidence_sha256=sha256(RUN/'evidence.npz'),code_sha256=sha256(Path(__file__)),elapsed_seconds=time.time()-started,
        views='All three views derived from the chosen same native photo; no simulated quality restoration')
    summary['global_quality_teachers']={path:sha256(ROOT/path) for path in ['runs/formal_v3/quality_student/best.pt','runs/eyeq_quality_v1/quality_student/best.pt']}
    (RUN/'cache-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
