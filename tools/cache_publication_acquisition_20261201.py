"""Cache full-field author-code acquisition states, current observations and task outcomes."""
import argparse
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
from torchvision.models import efficientnet_b0
from training.active_capture import detail_features,detail_retention,region_masks
from training.fundus_acquisition import FundusAcquisitionSimulator,COFE,ARC
from training.pixel_quality import PixelQualityPredictor
from training.disc_segmenter import SegmentedDiscLocator
from training.disc_quality import to_model
from training.disc_regions import square
from training.data import sha256

PROTOCOL=ROOT/'configs/publication_acquisition_20261201/protocol.json'
CFG=json.loads(PROTOCOL.read_text())
RUN=ROOT/CFG['run_dir']


def write(name,value):
    (RUN/name).write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--limit',type=int)
    parser.add_argument('--role',choices=['policy_train','evaluation','all'],default='all')
    args=parser.parse_args()
    torch.set_num_threads(4);cv2.setNumThreads(1)
    RUN.mkdir(parents=True,exist_ok=True)
    app=json.loads((ROOT/CFG['disease_checkpoint']).read_text())
    artifact=app['artifacts']['disease']
    assert sha256(ROOT/artifact['path'])==artifact['sha256']
    net=efficientnet_b0(weights=None)
    net.classifier[1]=torch.nn.Linear(net.classifier[1].in_features,1)
    net.load_state_dict(torch.load(ROOT/artifact['path'],map_location='cpu',weights_only=True)['model'])
    net.to('cuda').eval()
    locator=SegmentedDiscLocator(ROOT/app['artifacts']['locator']['path'],'cuda')
    quality=PixelQualityPredictor(ROOT/CFG['quality_checkpoint'],'cuda')
    simulator=FundusAcquisitionSimulator()
    mean=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    frame=pd.read_csv(ROOT/CFG['manifest'],keep_default_na=False)
    started=time.time();records=[]
    roles=['policy_train','evaluation'] if args.role=='all' else [args.role]
    for role in roles:
        selected=frame[frame.role.eq(role)].reset_index(drop=True)
        if args.limit:selected=selected.iloc[:args.limit]
        domains=CFG['training_domains'] if role=='policy_train' else CFG['evaluation_domains']
        for i,row in enumerate(selected.itertuples()):
            photo_cache=RUN/'cache'/role/row.sample_id.replace(':','_')
            photo_cache.mkdir(parents=True,exist_ok=True)
            paths=[photo_cache/(domain+'.npz') for domain in domains]
            if any(not p.exists() for p in paths):
                original_path=ROOT/'data'/row.path
                assert sha256(original_path)==row.sha256
                with Image.open(original_path) as image:
                    original=np.asarray(image.convert('RGB'))
                    reference=np.asarray(ImageOps.pad(image.convert('RGB'),(max(image.size),)*2,color=0).resize((320,320),Image.Resampling.BILINEAR))
                location=locator.locate_disc(original)
                if location.status=='ok':
                    center,diameter=to_model(location.center_xy,location.diameter_px,original.shape[1],original.shape[0])
                    box=square(center,max(4,round(2*diameter)))
                    box=(max(0,box[0]),max(0,box[1]),min(320,box[2]),min(320,box[3]))
                else:box=(96,96,224,224)
                reference_crop=np.asarray(Image.fromarray(reference).crop(box).resize((128,128),Image.Resampling.BILINEAR))
                seed=CFG['seed']+int(row.sha256[:8],16)
                parameters=simulator.parameters(seed)
                for domain,path in zip(domains,paths):
                    if path.exists():continue
                    views=simulator.states(reference,parameters,domain)
                    unique=[];inverse=[];seen={}
                    for view in views:
                        digest=hashlib.blake2b(view.tobytes()).digest()
                        if digest not in seen:seen[digest]=len(unique);unique.append(view)
                        inverse.append(seen[digest])
                    tensors=torch.from_numpy(np.stack(unique)).permute(0,3,1,2).to('cuda').float()/255
                    embeddings=[];scores=[];probabilities=[]
                    with torch.inference_mode():
                        for start in range(0,len(tensors),8):
                            tensor=(tensors[start:start+8]-mean)/std
                            encoding=net.avgpool(net.features(tensor)).flatten(1)
                            embeddings.extend(encoding.cpu().numpy())
                            scores.extend(net.classifier(encoding).flatten().sigmoid().cpu().numpy())
                            probabilities.extend(quality.model(tensor).softmax(1).cpu().numpy())
                        clean=torch.from_numpy(reference.copy()).permute(2,0,1)[None].to('cuda').float()/255
                        clean_score=float(net((clean-mean)/std).sigmoid().item())
                    scores=np.asarray(scores)[inverse]
                    embeddings=np.asarray(embeddings)[inverse]
                    features=[];ssim=[];local_parts=[]
                    field=reference.max(2)>8
                    for view,probability in zip(unique,probabilities):
                        crop=np.asarray(Image.fromarray(view).crop(box).resize((128,128),Image.Resampling.BILINEAR))
                        global_crop=np.asarray(Image.fromarray(view).resize((128,128),Image.Resampling.BILINEAR))
                        x1,y1,x2,y2=box
                        probability_crop=np.stack([cv2.resize(p[y1:y2,x1:x2],(128,128),interpolation=cv2.INTER_LINEAR) for p in probability])
                        real_quality=[]
                        for key in ['superior','inferior','center']:
                            mask=region_masks(128)[key]
                            real_quality.extend(probability_crop[1:,mask].mean(1))
                        real_quality.extend(probability[1:,field].mean(1))
                        features.append(np.r_[detail_features(crop),detail_features(global_crop),real_quality])
                        parts,q=detail_retention(reference_crop,crop);ssim.append(q);local_parts.append(parts)
                    np.savez(path,features=np.stack(features)[inverse].astype(np.float32),embeddings=embeddings.astype(np.float16),
                        scores=scores.astype(np.float32),quality=np.asarray(ssim,dtype=np.float32)[inverse],parts=np.stack(local_parts)[inverse].astype(np.float32),
                        clean_score=np.asarray(clean_score),views=views[[0,7]],box=np.asarray(box),parameters=np.asarray(json.dumps(parameters)))
            for domain,path in zip(domains,paths):
                records.append(dict(sample_id=row.sample_id,source=row.source,label=int(row.label),related_group=row.related_group,
                    role=role,domain=domain,path=row.path,cache=path.relative_to(ROOT).as_posix(),patient_id=row.patient_id,
                    target_definition=row.target_definition))
            if (i+1)%100==0 or i+1==len(selected):
                print(f'{role} {i+1}/{len(selected)} images; {len(records)} episodes; {time.time()-started:.0f}s',flush=True)
                write('cache-status.json',dict(stage='preparing',role=role,images_completed=i+1,images_total=len(selected),episodes=len(records),elapsed_seconds=time.time()-started))
                pd.DataFrame(records).to_csv(RUN/('scenario-index.csv' if args.role=='all' else f'scenario-index-{role}.csv'),index=False)
        pd.DataFrame([r for r in records if r['role']==role]).to_csv(RUN/f'scenario-index-{role}.csv',index=False)
    implementation=['tools/cache_publication_acquisition_20261201.py','training/fundus_acquisition.py','training/pixel_quality.py']
    write('cache-binding.json',dict(protocol_sha256=sha256(PROTOCOL),manifest_sha256=sha256(ROOT/CFG['manifest']),disease_sha256=artifact['sha256'],
        quality_sha256=sha256(ROOT/CFG['quality_checkpoint']),author_cofe_sha256=sha256(COFE/'degrad_de.py'),author_arcnet_sha256=sha256(ARC),
        implementation_sha256={p:sha256(ROOT/p) for p in implementation},limited_smoke=args.limit,elapsed_seconds=time.time()-started))
    write('cache-status.json',dict(stage='complete',episodes=len(records),limited_smoke=args.limit))


if __name__=='__main__':main()
