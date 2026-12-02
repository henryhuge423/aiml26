"""Train one local reader on matched native and thumbnail evidence across all sources."""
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
from PIL import Image,ImageEnhance
import torch
from torchvision.models import resnet50
from sklearn.metrics import roc_auc_score
from training.data import sha256

RUN=ROOT/'runs/native_roi_20261202/reader'
MANIFEST=ROOT/'data/prepared/native_roi_20261202/manifest.csv'
INITIAL=ROOT/'runs/research_followup_20261121/seed20261115/resnet50/validation_checkpoints/update_002400.pt'


class Crops(torch.utils.data.Dataset):
    def __init__(self,rows,train):
        self.rows=rows.reset_index(drop=True)
        self.train=train
        self.rng=None
    def __len__(self):return len(self.rows)
    def __getitem__(self,i):
        row=self.rows.iloc[i]
        if self.rng is None:self.rng=np.random.default_rng(torch.initial_seed())
        keys=['native_path','low_path']
        if self.train:keys=[keys[int(self.rng.integers(2))]]
        views=[]
        for key in keys:
            with Image.open(ROOT/row[key]) as im:
                im=im.convert('RGB')
                if self.train:
                    if self.rng.random()<.5:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    im=im.rotate(float(self.rng.uniform(-15,15)),resample=Image.Resampling.BILINEAR)
                    im=ImageEnhance.Brightness(im).enhance(float(self.rng.uniform(.85,1.15)))
                    im=ImageEnhance.Contrast(im).enhance(float(self.rng.uniform(.9,1.1)))
                views.append(np.asarray(im).copy())
        return torch.from_numpy(np.stack(views)).permute(0,3,1,2),int(row.label),i


def write(name,value):
    (RUN/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def main():
    global RUN,MANIFEST,INITIAL
    parser=argparse.ArgumentParser()
    parser.add_argument('--updates',type=int,default=4000)
    parser.add_argument('--wait-for-preparation',action='store_true')
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--run',default='runs/native_roi_20261202/reader')
    parser.add_argument('--manifest',default='data/prepared/native_roi_20261202/manifest.csv')
    parser.add_argument('--initial',default=INITIAL.relative_to(ROOT).as_posix())
    parser.add_argument('--learning-rate',type=float,default=8e-5)
    parser.add_argument('--batch',type=int,default=4)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--preparation-summary',default='runs/native_roi_20261202/preparation-summary.json')
    args=parser.parse_args()
    RUN,MANIFEST,INITIAL=ROOT/args.run,ROOT/args.manifest,ROOT/args.initial
    RUN.mkdir(parents=True,exist_ok=True)
    if args.wait_for_preparation:
        while not (ROOT/args.preparation_summary).exists():time.sleep(5)
    torch.manual_seed(20261202)
    torch.set_num_threads(4)
    cv2.setNumThreads(1)
    table=pd.read_csv(MANIFEST,keep_default_na=False,low_memory=False)
    train=table[table.role.eq('train')].drop_duplicates('sample_id').reset_index(drop=True)
    val=table[table.role.eq('validation')].drop_duplicates('sample_id').reset_index(drop=True)
    model=resnet50(weights=None)
    model.fc=torch.nn.Linear(2048,1)
    initialization=torch.load(INITIAL,map_location='cpu',weights_only=False)
    model.load_state_dict(initialization['model'])
    model.cuda()
    optimizer=torch.optim.AdamW(model.parameters(),lr=args.learning_rate,weight_decay=1e-4)
    scaler=torch.amp.GradScaler('cuda',init_scale=1024)
    counts=train.groupby(['source','label']).size().to_dict()
    weights=np.array([1/np.sqrt(counts[(r.source,r.label)]) for r in train.itertuples()])
    sampler=torch.utils.data.WeightedRandomSampler(torch.from_numpy(weights),2*args.batch*args.updates,replacement=True,
        generator=torch.Generator().manual_seed(20261202))
    loader=torch.utils.data.DataLoader(Crops(train,True),batch_size=args.batch,sampler=sampler,num_workers=args.workers,
        pin_memory=True,persistent_workers=args.workers>0)
    validation=torch.utils.data.DataLoader(Crops(val,False),batch_size=8,num_workers=args.workers,pin_memory=True,
        persistent_workers=args.workers>0)
    mean=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    binding=dict(train_images=len(train),validation_images=len(val),training_sources=train.source.value_counts().to_dict(),
        manifest_sha256=sha256(MANIFEST),initialization_sha256=sha256(INITIAL),seed=20261202,
        objective='BCE; native and matching low-resolution ROI equally likely at training',
        selection='minimum mean source validation Brier, averaged over native and low-resolution conditions',
        updates=args.updates,batch=args.batch,accumulation=2,learning_rate=args.learning_rate,
        initial_checkpoint_update=initialization.get('update',2400),initial_checkpoint=INITIAL.relative_to(ROOT).as_posix())
    write('protocol-binding.json',binding)
    curve=[]
    best=float('inf')
    start=0
    if args.resume:
        saved=torch.load(RUN/'last.pt',map_location='cpu',weights_only=False)
        model.load_state_dict(saved['model'])
        optimizer.load_state_dict(saved['optimizer'])
        scaler.load_state_dict(saved['scaler'])
        start,best,curve=saved['update'],saved['best'],saved['curve']
    started=time.time()
    draws={}
    loss_sum=0
    optimizer.zero_grad(set_to_none=True)
    for micro,(pixels,labels,indices) in enumerate(loader,1):
        update=(micro+1)//2
        if update<=start:continue
        model.train()
        x=pixels[:,0].cuda(non_blocking=True).float()/255
        y=labels.cuda().float()
        with torch.autocast('cuda'):
            logits=model((x-mean)/std).flatten()
            loss=torch.nn.functional.binary_cross_entropy_with_logits(logits,y)/2
        scaler.scale(loss).backward()
        loss_sum+=float(loss.item())
        for index in indices.tolist():
            source=train.iloc[index].source
            draws[source]=draws.get(source,0)+1
        if micro%2:continue
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(),5)
        scaler.step(optimizer)
        scaler.update()
        optimizer.zero_grad(set_to_none=True)
        if update%50==0:
            state=dict(stage='training',update=update,total_updates=args.updates,loss=loss_sum/50,
                elapsed_seconds=time.time()-started,source_draws=draws)
            write('status.json',state)
            print(json.dumps(state),flush=True)
            loss_sum=0
        if update%500==0 or update==args.updates:
            model.eval()
            predictions=[]
            with torch.inference_mode():
                for views,_,_ in validation:
                    x=views.flatten(0,1).cuda().float()/255
                    with torch.autocast('cuda'):p=model((x-mean)/std).reshape(-1,2).sigmoid()
                    predictions.extend(p.float().cpu().numpy())
            frame=val[['sample_id','source','label','related_group']].copy()
            frame[['native_prediction','low_prediction']]=np.stack(predictions)
            records=[]
            for source,g in frame.groupby('source'):
                for key in ['native','low']:
                    p=g[key+'_prediction']
                    records.append(dict(source=source,resolution=key,images=len(g),
                        brier=float(np.mean((p-g.label)**2)),errors=int(((p>.5)!=g.label).sum()),
                        auc=float(roc_auc_score(g.label,p)) if g.label.nunique()==2 else None))
            macro=float(np.mean([r['brier'] for r in records]))
            entry=dict(update=update,macro_brier=macro,records=records,
                native_errors=int(((frame.native_prediction>.5)!=frame.label).sum()),
                low_errors=int(((frame.low_prediction>.5)!=frame.label).sum()))
            curve.append(entry)
            frame.to_csv(RUN/f'validation-update-{update:06d}.csv',index=False)
            checkpoint=dict(model=model.state_dict(),optimizer=optimizer.state_dict(),scaler=scaler.state_dict(),
                update=update,best=min(best,macro),curve=curve,binding=binding)
            torch.save(checkpoint,RUN/'last.pt')
            if macro<best:
                best=macro
                torch.save(checkpoint,RUN/'best.pt')
            write('validation-summary.json',dict(curve=curve,best_macro_brier=best))
            print('validation '+json.dumps({k:v for k,v in entry.items() if k!='records'}),flush=True)
    selected=torch.load(RUN/'best.pt',map_location='cpu',weights_only=False)['update']
    write('training-summary.json',dict(status='complete',selected_update=selected,final_update=args.updates,
        initial_global_update=2400,initial_checkpoint=INITIAL.relative_to(ROOT).as_posix(),
        initial_checkpoint_update=initialization.get('update',2400),train_images=len(train),validation_images=len(val),source_draws=draws,
        best_macro_brier=best,elapsed_seconds=time.time()-started,best_sha256=sha256(RUN/'best.pt')))
    write('status.json',dict(stage='complete',selected_update=selected,final_update=args.updates))


if __name__=='__main__':main()
