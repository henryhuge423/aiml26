"""Fine-tune all-source disease evidence using paired degraded observations."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS','4')
import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import torch
from torchvision.models import efficientnet_b0
from sklearn.metrics import roc_auc_score
from training.data import sha256

RUN = ROOT/'runs/robust_backbone_20261202'


class PairedPhotos(torch.utils.data.Dataset):
    def __init__(self, rows, train):
        self.rows = rows.reset_index(drop=True)
        self.train = train
        self.rng = None

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows.iloc[index]
        with Image.open(ROOT/'data'/row.path) as photo:
            rgb = ImageOps.pad(photo.convert('RGB'),(max(photo.size),)*2,color=0)
            clean = np.asarray(rgb.resize((320,320),Image.Resampling.BILINEAR)).copy()
        if self.train:
            if self.rng is None:
                self.rng = np.random.default_rng(torch.initial_seed())
            rng = self.rng
            if rng.random()<.5:
                clean = clean[:,::-1].copy()
            # A distinct second observation combines removable and persistent defects.
            degraded = clean.astype(np.float32)/255
            field = clean.max(2)>8
            sigma = rng.uniform(.6,3.0)
            degraded = cv2.GaussianBlur(degraded,(0,0),sigma)
            yy,xx = np.mgrid[:320,:320]
            cx,cy = rng.uniform(0,320,2)
            light = .45+.55*np.exp(-((xx-cx)**2+(yy-cy)**2)/(2*rng.uniform(110,230)**2))
            degraded = degraded*light[...,None]*rng.uniform(.65,1.25)
            if rng.random()<.5:
                haze = rng.uniform(.1,.45)
                degraded = (1-haze)*degraded+haze*np.array([.7,.63,.48])
            if rng.random()<.3:
                cx,cy = rng.uniform(60,260,2)
                spot = rng.uniform(.2,.65)*np.exp(-((xx-cx)**2+(yy-cy)**2)/(2*rng.uniform(8,32)**2))
                degraded = (1-spot[...,None])*degraded+spot[...,None]
            degraded[~field] = 0
            degraded = np.rint(degraded.clip(0,1)*255).astype(np.uint8)
        else:
            degraded = clean
        return torch.from_numpy(np.stack([clean,degraded])).permute(0,3,1,2), int(row.label), index


def write(name, value):
    (RUN/name).write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')


def main():
    global RUN
    parser = argparse.ArgumentParser()
    parser.add_argument('--updates',type=int,default=1200)
    parser.add_argument('--seed',type=int,default=20261202)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--smoke',action='store_true')
    args = parser.parse_args()
    if args.smoke:
        RUN = ROOT/'.build/robust_backbone_20261202/smoke'
        args.updates = 2
    RUN.mkdir(parents=True,exist_ok=True)
    torch.manual_seed(args.seed)
    torch.set_num_threads(4)
    cv2.setNumThreads(1)
    manifest = ROOT/'data/prepared/expanded_20261113/manifest.csv'
    all_rows = pd.read_csv(manifest,keep_default_na=False)
    train = all_rows[all_rows['split'].eq('train')].reset_index(drop=True)
    val = all_rows[all_rows['split'].eq('val')].reset_index(drop=True)
    if args.smoke:
        train = train.sample(n=32,random_state=args.seed).reset_index(drop=True)
        val = val.sample(n=32,random_state=args.seed).reset_index(drop=True)
    app = json.loads((ROOT/'configs/capture_20261201/app-models.json').read_text())
    artifact = app['artifacts']['disease']
    model = efficientnet_b0(weights=None)
    model.classifier[1] = torch.nn.Linear(1280,1)
    assert sha256(ROOT/artifact['path'])==artifact['sha256']
    model.load_state_dict(torch.load(ROOT/artifact['path'],map_location='cpu',weights_only=True)['model'])
    model.cuda()
    optimizer = torch.optim.AdamW(model.parameters(),lr=3e-5,weight_decay=1e-4)
    scaler = torch.amp.GradScaler('cuda',init_scale=1024)
    start,best,curve = 0,np.inf,[]
    if args.resume:
        checkpoint = torch.load(RUN/'last.pt',map_location='cpu',weights_only=False)
        model.load_state_dict(checkpoint['model'])
        optimizer.load_state_dict(checkpoint['optimizer'])
        scaler.load_state_dict(checkpoint['scaler'])
        start,best,curve = checkpoint['update'],checkpoint['best'],checkpoint['curve']
    # Square-root weighting broadens small-source exposure while retaining large cohorts.
    counts = train.groupby(['source','label']).size().to_dict()
    weights = np.array([1/np.sqrt(counts[(r.source,r.label)]) for r in train.itertuples()])
    sampler = torch.utils.data.WeightedRandomSampler(torch.from_numpy(weights),
        num_samples=8*args.updates,replacement=True,generator=torch.Generator().manual_seed(args.seed))
    loader = torch.utils.data.DataLoader(PairedPhotos(train,True),batch_size=8,sampler=sampler,
        num_workers=2,pin_memory=True,persistent_workers=True)
    validation = torch.utils.data.DataLoader(PairedPhotos(val,False),batch_size=16,num_workers=0,pin_memory=True)
    mean = torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std = torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    binding = dict(manifest_sha256=sha256(manifest),initialization_sha256=artifact['sha256'],
        implementation_sha256=sha256(Path(__file__)),train_images=len(train),validation_images=len(val),
        training_sources=train.source.value_counts().to_dict(),seed=args.seed,additional_updates=args.updates,
        objective='BCE for clean and degraded views + 0.2 paired probability consistency',
        augmentation='full-field blur, nonuniform illumination, reflection and persistent colored haze; local analytic simulation',
        selection='minimum macro source clean validation Brier; no external evaluation inference during training')
    write('protocol-binding.json',binding)
    started = time.time()
    draws = {}
    for update,(pixels,labels,indices) in enumerate(loader,1):
        if update<=start:
            continue
        model.train()
        x = pixels.flatten(0,1).cuda(non_blocking=True).float()/255
        labels = labels.cuda().float()
        with torch.autocast('cuda'):
            logits = model((x-mean)/std).reshape(-1,2)
            supervised = torch.nn.functional.binary_cross_entropy_with_logits(logits,labels[:,None].expand_as(logits))
            agreement = (logits[:,0].sigmoid()-logits[:,1].sigmoid()).square().mean()
            loss = supervised+.2*agreement
        optimizer.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(),5)
        scaler.step(optimizer)
        scaler.update()
        for index in indices.tolist():
            source = train.iloc[index].source
            draws[source] = draws.get(source,0)+1
        if update%50==0:
            state = dict(stage='training',update=update,total_updates=args.updates,loss=float(loss.item()),
                         elapsed_seconds=time.time()-started,source_draws=draws)
            write('status.json',state)
            print(json.dumps(state),flush=True)
        if update%300==0 or update==args.updates:
            model.eval()
            predictions = []
            with torch.inference_mode():
                for views,_,_ in validation:
                    x = views[:,0].cuda().float()/255
                    with torch.autocast('cuda'):
                        score = model((x-mean)/std).flatten().sigmoid()
                    predictions.extend(score.float().cpu().tolist())
            frame = val[['sample_id','source','label','related_group']].copy()
            frame['prediction'] = predictions
            source_metrics = []
            for source,group in frame.groupby('source'):
                source_metrics.append(dict(source=source,images=len(group),brier=float(np.mean((group.prediction-group.label)**2)),
                    auc=float(roc_auc_score(group.label,group.prediction)) if group.label.nunique()==2 else None))
            macro = float(np.mean([entry['brier'] for entry in source_metrics]))
            entry = dict(update=update,macro_brier=macro,sources=source_metrics)
            curve.append(entry)
            frame.to_csv(RUN/f'validation-update-{update:06d}.csv',index=False)
            checkpoint = dict(model=model.state_dict(),optimizer=optimizer.state_dict(),scaler=scaler.state_dict(),
                update=update,best=min(best,macro),curve=curve,binding=binding)
            torch.save(checkpoint,RUN/'last.pt')
            if macro<best:
                best=macro
                torch.save(checkpoint,RUN/'best.pt')
            write('validation-summary.json',dict(curve=curve,best_macro_brier=best))
            print('validation '+json.dumps(entry),flush=True)
    best_checkpoint = torch.load(RUN/'best.pt',map_location='cpu',weights_only=False)
    write('training-summary.json',dict(status='complete',additional_updates=args.updates,
        initial_checkpoint_update=2400,selected_additional_update=best_checkpoint['update'],final_additional_update=args.updates,
        train_images=len(train),validation_images=len(val),source_draws=draws,best_macro_brier=best,
        elapsed_seconds=time.time()-started,best_sha256=sha256(RUN/'best.pt'),external_evaluation_run=False))
    write('status.json',dict(stage='complete',update=args.updates,total_updates=args.updates))


if __name__=='__main__':
    main()
