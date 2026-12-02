"""Actually run R50 only on selected cases and acquire native pixels only when missing."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS','4')
import joblib
import numpy as np
import pandas as pd
import PIL
from PIL import Image
from PIL import features as pillow_features
import torch
from torchvision.models import resnet50
from training.conditioned_fundus import ConditionedFundus
from training.native_roi import matched_antialiased_crops,_resize_extent
from tools.evaluate_native_roi_20261202 import feature_inputs,logits,metrics
from training.data import sha256

RUN=ROOT/'runs/native_roi_20261202/conditioned'


def main():
    global RUN
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',default='runs/native_roi_20261202/canonical_conditioned')
    parser.add_argument('--mode',choices=['native','low'],default='native')
    args=parser.parse_args()
    RUN=ROOT/args.run
    torch.set_num_threads(4)
    decoder=joblib.load(RUN/'decoder.joblib')
    binding=json.loads((RUN/'request-training-summary.json').read_text())
    manifest=pd.read_csv(ROOT/binding['manifest_path'],keep_default_na=False,low_memory=False)
    index=pd.read_csv(RUN/'evidence-index.csv',keep_default_na=False)
    manifest['evidence_index']=manifest.sha256.map(dict(zip(index.sha256,range(len(index)))))
    # Only initial, low-cost descriptors are loaded before selection.
    with np.load(RUN/'evidence.npz') as f:
        initial=dict(features=f['features'],embeddings=f['embeddings'],primary=f['original_primary'])
    global_x=feature_inputs(initial,decoder['parent_global_pca'],decoder['parent_quality_head']).astype(np.float32)
    global_x=((global_x-decoder['global_mean'])/decoder['global_scale']).astype(np.float32)
    raw=logits(initial['primary']).astype(np.float32)
    local_dims=len(decoder['local_mean'])
    head=ConditionedFundus(global_x.shape[1],local_dims).eval()
    head.load_state_dict(decoder['state'])
    with torch.inference_mode():
        # This expression does not construct or compute an unrequested local input.
        primary=(torch.from_numpy(raw)+head.global_head(torch.from_numpy(global_x)).flatten()).sigmoid().numpy()
    local=resnet50(weights=None);local.fc=torch.nn.Linear(2048,1)
    local.load_state_dict(torch.load(ROOT/'runs/native_roi_20261202/refined/reader/best.pt',map_location='cpu',weights_only=False)['model'])
    local.cuda().eval()
    encoder=torch.nn.Sequential(*list(local.children())[:-1]).eval()
    mean=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    used=set(manifest.loc[manifest.role.isin(['train','validation']),'actual_source_sha256'])
    result=[];decisions=[]
    for scope in ['publication_evaluation','disease_evaluation']:
        rows=manifest[manifest.role.eq(scope)&~manifest.actual_source_sha256.isin(used)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
        ids=rows.evidence_index.to_numpy()
        p0=primary[ids]
        choices=np.argsort(np.abs(p0-.5),kind='stable')[:int(np.ceil(.3*len(rows)))]
        probability=p0.copy()
        packets=0
        started=time.time()
        selected_equivalent=0
        for start in range(0,len(choices),32):
            selected=choices[start:start+32]
            images=[]
            for case in selected:
                row=rows.iloc[case]
                box=json.loads(row.box_320)
                equivalent=int(row.mapping_version)>=3 and box==[0,0,320,320]
                if args.mode=='low':
                    with Image.open(ROOT/row.global_path) as im:rgb=_resize_extent(im.convert('RGB'),box,320)
                elif equivalent:
                    # Full-field native processing equals the already-received thumbnail.
                    with Image.open(ROOT/row.global_path) as im:rgb=im.convert('RGB').copy()
                    selected_equivalent+=1
                else:
                    with Image.open(ROOT/row.actual_source_path) as im:rgb=matched_antialiased_crops(im,box)[0]
                    packets+=1
                images.append(np.asarray(rgb).copy())
            # The final padded batch has the same convolution dimensions as the cache;
            # empty slots are not patient calls and acquire no data.
            padded=np.zeros((32,320,320,3),dtype=np.uint8)
            padded[:len(images)]=np.stack(images)
            x=torch.from_numpy(padded).permute(0,3,1,2).contiguous().cuda().float()/255
            with torch.inference_mode(),torch.autocast('cuda'):
                encoding=encoder((x-mean)/std).flatten(1)
                score=local.fc(encoding).flatten().sigmoid().float().cpu().numpy()[:len(images)]
            embeddings=encoding.float().cpu().numpy()[:len(images)].astype(np.float16).astype(np.float32)
            local_x=np.c_[decoder['local_pca'].transform(embeddings),logits(score)]
            local_x=((local_x-decoder['local_mean'])/decoder['local_scale']).astype(np.float32)
            selected_ids=ids[selected]
            with torch.inference_mode():
                probability[selected]=head(torch.from_numpy(global_x[selected_ids]),torch.from_numpy(local_x),
                    torch.from_numpy(raw[selected_ids]),torch.ones(len(selected))).sigmoid().numpy()
        full_equivalent=rows.box_320.map(json.loads).map(lambda box:box==[0,0,320,320]).to_numpy()
        record=dict(scope=scope,images=len(rows),actual_patient_r50_calls=len(choices),actual_native_packets=packets,
            mode=args.mode,
            selected_existing_thumbnail_reads=selected_equivalent,full_r50_calls=len(rows),
            full_native_packets_after_same_equivalence_rule=int((~full_equivalent).sum()),
            additional_raw_rgb_bytes=packets*307200,elapsed_seconds=time.time()-started,
            **metrics(probability,rows.label.to_numpy()))
        with np.load(RUN/'evidence.npz') as f:
            reference=f[args.mode][ids];reference_primary=f['primary'][ids]
        record['initial_probability_max_delta']=float(np.max(np.abs(p0-reference_primary)))
        record['classification_differences_from_full_read']=int(((probability>.5)!=(reference>.5)).sum())
        record['selected_probability_max_delta']=float(np.max(np.abs(probability[choices]-reference[choices])))
        result.append(record)
        for row,p,chosen in zip(rows.itertuples(),probability,np.isin(np.arange(len(rows)),choices)):
            decisions.append(dict(scope=scope,sample_id=row.sample_id,actual_source_sha256=row.actual_source_sha256,
                prediction=float(p),local_called=bool(chosen),label=int(row.label)))
        print(json.dumps(record),flush=True)
    suffix='' if args.mode=='native' else '-low'
    pd.DataFrame(decisions).to_csv(RUN/f'actual-sparse{suffix}-decisions.csv',index=False)
    summary=dict(status='complete',records=result,code_sha256=sha256(Path(__file__)),
        pillow_version=PIL.__version__,jpeg_version=pillow_features.version('jpg'),libjpeg_turbo_version=pillow_features.version('libjpeg_turbo'),
        tensor_layout='contiguous NCHW',precision='CUDA autocast float16',batch_size=32,
        encoder_sha256=sha256(ROOT/'runs/native_roi_20261202/refined/reader/best.pt'),decoder_sha256=sha256(RUN/'decoder.joblib'),
        execution='initial cached global descriptors only; actual R50 inference on selected cases; original files read only for non-equivalent native requests',
        cost_rule='same full-field equivalence reuse is applied to sparse and all-native processing')
    (RUN/f'actual-sparse{suffix}-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
