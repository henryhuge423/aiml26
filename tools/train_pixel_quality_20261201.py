"""Train a real pixel-quality auxiliary model from 100 FunPiQ/EyeQ annotations."""
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from PIL import Image,ImageOps
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import roc_auc_score
import torch
from training.data import sha256
from training.pixel_quality import PixelQualityNet

RUN=ROOT/'runs/pixel_quality_20261201'


def confusion(model,x,y,mean,std):
    matrix=np.zeros((4,4),dtype=np.int64)
    image_metrics=[]
    model.eval()
    with torch.inference_mode():
        for index in range(len(x)):
            probabilities=model((x[index:index+1].cuda().float()/255-mean)/std).softmax(1).cpu().numpy()[0]
            truth=y[index].numpy();prediction=probabilities.argmax(0)
            foreground=truth>0
            matrix+=np.bincount((4*truth[foreground]+prediction[foreground]).ravel(),minlength=16).reshape(4,4)
            binary=truth[foreground]==3
            auc=roc_auc_score(binary,probabilities[3][foreground]) if len(np.unique(binary))==2 else None
            image_metrics.append(dict(index=index,bad_pixel_auc=auc,bad_fraction=float(binary.mean()),predicted_bad_fraction=float(probabilities[3][foreground].mean())))
    iou=np.diag(matrix)/(matrix.sum(0)+matrix.sum(1)-np.diag(matrix)).clip(1)
    return dict(confusion=matrix.tolist(),iou=iou.tolist(),foreground_mean_iou=float(iou[1:].mean()),
        mean_image_bad_auc=float(np.mean([m['bad_pixel_auc'] for m in image_metrics if m['bad_pixel_auc'] is not None])),images=image_metrics)


def main():
    RUN.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(4);torch.manual_seed(20261201)
    cache=RUN/'images.npz'
    if not cache.exists():
        records=[];images=[];masks=[]
        for path in sorted((ROOT/'data/external_quality/funpiq/FunPiQ_v1/EyeQ').glob('*.png')):
            original=Path('D:/datasets/EyeQ_20261110/originals/test')/(path.stem+'.jpeg')
            with Image.open(original) as image,Image.open(path) as mask:
                assert image.size==mask.size
                side=max(image.size)
                rgb=np.asarray(ImageOps.pad(image.convert('RGB'),(side,side),color=0).resize((320,320),Image.Resampling.BILINEAR))
                target=np.asarray(ImageOps.pad(mask,(side,side),color=0).resize((320,320),Image.Resampling.NEAREST))
            assert set(np.unique(target)).issubset({0,1,2,3})
            images.append(rgb);masks.append(target)
            records.append(dict(image_id=path.stem,group=path.stem.split('_')[0],image_path=str(original),mask_path=str(path.relative_to(ROOT)),
                image_sha256=sha256(original),mask_sha256=sha256(path),official_image_split='EyeQ test'))
        table=pd.DataFrame(records)
        split=GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261201)
        train,val=next(split.split(table,groups=table.group))
        table['role']='train';table.loc[val,'role']='validation'
        table.to_csv(RUN/'manifest.csv',index=False)
        np.savez_compressed(cache,images=np.stack(images),masks=np.stack(masks))
    table=pd.read_csv(RUN/'manifest.csv')
    assert set(table[table.role.eq('train')].group).isdisjoint(set(table[table.role.eq('validation')].group))
    with np.load(cache) as values:
        x=torch.from_numpy(values['images'].copy()).permute(0,3,1,2)
        y=torch.from_numpy(values['masks'].copy()).long()
    train=np.flatnonzero(table.role.eq('train'));val=np.flatnonzero(table.role.eq('validation'))
    network=PixelQualityNet().cuda()
    initialization=torch.load(ROOT/'models/checkpoints/efficientnet_b0_rwightman-7f5810bc.pth',map_location='cpu',weights_only=True)
    encoder={key.removeprefix('features.'):value for key,value in initialization.items() if key.startswith('features.')}
    network.encoder.load_state_dict(encoder)
    counts=torch.bincount(y[train].flatten(),minlength=4).float()
    weights=(counts[1:].sum()/counts.clamp_min(1)).sqrt();weights[0]=0;weights[1:]/=weights[1:].mean()
    criterion=torch.nn.CrossEntropyLoss(weight=weights.cuda(),ignore_index=0)
    optimizer=torch.optim.AdamW(network.parameters(),lr=2e-4,weight_decay=1e-4)
    mean=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    curve=[];best=-1;started=time.time();updates=0
    for epoch in range(1,31):
        network.train();rng=np.random.default_rng(20261201+epoch);losses=[]
        indices=rng.permutation(train)
        for start in range(0,len(indices),4):
            batch=indices[start:start+4]
            image=x[batch].cuda().float()/255;label=y[batch].cuda()
            if rng.random()<.5:image=image.flip(-1);label=label.flip(-1)
            turns=int(rng.integers(4));image=image.rot90(turns,(-2,-1));label=label.rot90(turns,(-2,-1))
            optimizer.zero_grad(set_to_none=True)
            loss=criterion(network((image-mean)/std),label)
            loss.backward();torch.nn.utils.clip_grad_norm_(network.parameters(),5);optimizer.step()
            losses.append(loss.item());updates+=1
        metrics=confusion(network,x[val],y[val],mean,std)
        entry=dict(epoch=epoch,updates=updates,loss=float(np.mean(losses)),foreground_mean_iou=metrics['foreground_mean_iou'],mean_image_bad_auc=metrics['mean_image_bad_auc'])
        curve.append(entry)
        state=dict(model=network.state_dict(),image_size=320,epoch=epoch,updates=updates,labels=['background','good','usable','bad'])
        torch.save(state,RUN/'last.pt')
        if metrics['foreground_mean_iou']>best:
            best=metrics['foreground_mean_iou'];torch.save(state,RUN/'best.pt');selected=dict(epoch=epoch,metrics=metrics)
        (RUN/'status.json').write_text(json.dumps(dict(stage='training',epoch=epoch,total_epochs=30,updates=updates),indent=2))
        print(json.dumps(entry),flush=True)
    summary=dict(status='complete',images=len(table),training_images=len(train),validation_images=len(val),group_overlap=0,
        selected_epoch=selected['epoch'],final_epoch=30,updates=updates,selected_metrics=selected['metrics'],final_metrics=metrics,curve=curve,
        best_sha256=sha256(RUN/'best.pt'),last_sha256=sha256(RUN/'last.pt'),elapsed_seconds=time.time()-started,
        data='FunPiQ EyeQ:100 real indexed quality masks; group split within these annotations; original photos are EyeQ official test',
        mask_classes={0:'background',1:'good',2:'usable',3:'bad'},training_implementation_sha256=sha256(Path(__file__)))
    (RUN/'training-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    (RUN/'status.json').write_text(json.dumps(dict(stage='complete',epochs=30,updates=updates),indent=2))
    print(json.dumps({k:v for k,v in summary.items() if k not in ['curve','selected_metrics','final_metrics']},indent=2),flush=True)


if __name__=='__main__':main()
