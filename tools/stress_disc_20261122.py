"""Paired local-defocus inference with six frozen disease checkpoints."""
import argparse
import gc
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import torch
from training.data import sha256,load_rows
from training.disc_quality import to_model
from training.disc_regions import apply_local_defocus,stress_pair_eligible,statistics,defocus_mask
from training.models import create_model
from tools.analyze_research_followup_20261121 import directory
from tools.analyze_matched_backbones_20261118 import checked_checkpoint
from tools.audit_justraigs_disc_20261122 import write_json


def predict_uint8(model,images,batch=32):
    output=[]
    # ImageRows normalizes on CPU before transfer. GPU division can change
    # an input by one float32 unit and alter tensor-core rounding downstream.
    mean=torch.tensor([.485,.456,.406])[None,:,None,None]
    std=torch.tensor([.229,.224,.225])[None,:,None,None]
    with torch.inference_mode():
        for start in range(0,len(images),batch):
            tensor=torch.as_tensor(images[start:start+batch]).permute(0,3,1,2).contiguous().to(dtype=torch.float32)/255
            output.extend(model(((tensor-mean)/std).to('cuda')).flatten().sigmoid().cpu().tolist())
    return np.array(output)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--config',default='configs/disc_quality_20261122/protocol.json');parser.add_argument('--smoke',action='store_true')
    args=parser.parse_args();protocol=ROOT/args.config;config=json.loads(protocol.read_text());root=ROOT/config['run_dir'];out=root/'completion'
    proof=json.loads((out/'measurement-verification.json').read_text())
    assert proof['features_sha256']==sha256(out/'disc_features.csv')
    features=pd.read_csv(out/'disc_features.csv',keep_default_na=False)
    selected=features.loc[features.split.eq('boundary')].sort_values('sample_id')
    originals=[];eligible=[];skipped=[]
    for row in selected.to_dict('records'):
        path=ROOT/'data'/row['path'];assert sha256(path)==row['sha256']
        with Image.open(path) as im:
            im=im.convert('RGB');im=ImageOps.pad(im,(max(im.size),)*2,color=0).resize((320,320),Image.Resampling.BILINEAR);rgb=np.asarray(im).copy()
        if row['region_status']!='ok':skipped.append(dict(sample_id=row['sample_id'],related_group=row['related_group'],reason=row['region_status']));continue
        center,diameter=to_model((float(row['center_x']),float(row['center_y'])),float(row['diameter_px']),int(row['image_width']),int(row['image_height']))
        control,_=to_model((float(row['off_disc_center_x']),float(row['off_disc_center_y'])),float(row['diameter_px']),int(row['image_width']),int(row['image_height']))
        valid,reason=stress_pair_eligible(rgb,center,control,diameter)
        if not valid:skipped.append(dict(sample_id=row['sample_id'],related_group=row['related_group'],reason=reason));continue
        eligible.append(dict(row,disc_model_center=center,off_disc_model_center=control,radius_model_px=diameter));originals.append(rgb)
    assert len(eligible)>=16
    anchor=np.sort(np.random.default_rng(config['analysis_seed']).choice(len(eligible),16,replace=False))
    original_array=np.stack(originals)
    anchor_ids=[eligible[i]['sample_id'] for i in anchor]
    archived_rows=load_rows(ROOT/config['manifest'],'glaucoma','boundary',ROOT/config['release'])
    archived_positions={row['sample_id']:i for i,row in enumerate(archived_rows)}
    context_batches=[]
    for start in sorted({(archived_positions[identity]//32)*32 for identity in anchor_ids}):
        batch_rows=archived_rows[start:start+32];batch_images=[]
        for row in batch_rows:
            path=ROOT/'data'/row['path'];assert sha256(path)==row['sha256']
            with Image.open(path) as im:
                im=im.convert('RGB');im=ImageOps.pad(im,(max(im.size),)*2,color=0).resize((320,320),Image.Resampling.BILINEAR)
                batch_images.append(np.asarray(im).copy())
        context_batches.append(([row['sample_id'] for row in batch_rows],np.stack(batch_images)))
    if args.smoke:
        eligible=[eligible[i] for i in anchor];original_array=original_array[anchor];anchor=np.arange(16)
    variants=[];region_metrics=[]
    for row,rgb in zip(eligible,original_array):
        per_image=[]
        for sigma in (1,2):
            for region in ('disc','off_disc'):
                center=row[f'{region}_model_center'];radius=row['radius_model_px']
                changed=apply_local_defocus(rgb,center,radius,sigma);per_image.append(changed)
                mask=defocus_mask(rgb.shape,center,radius)
                before=statistics(rgb,mask>0)['log_laplacian_variance'];after=statistics(changed,mask>0)['log_laplacian_variance']
                region_metrics.append(dict(sample_id=row['sample_id'],related_group=row['related_group'],region=region,sigma=sigma,
                                           sharpness_before=before,sharpness_after=after,sharpness_drop=before-after,
                                           mask_mass=float(mask.sum(dtype=np.float64)),mask_pixels=int((mask>0).sum())))
        variants.append(np.stack(per_image))
    variants=np.stack(variants)
    suffix='-smoke' if args.smoke else ''
    predictions=[];reproduction=[];runtime=[]
    torch.set_num_threads(4);torch.backends.cudnn.benchmark=False;torch.backends.cudnn.deterministic=False
    # Archived inference used PyTorch's default convolution TF32 setting.
    # Match that setting rather than changing arithmetic for the rerun.
    torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=True
    for seed in config['model_seeds']:
        baseline=pd.read_csv(root/f'baseline_{seed}_boundary.csv',float_precision='round_trip').set_index('sample_id')
        validation=pd.read_csv(root/f'baseline_{seed}_val.csv',float_precision='round_trip')
        for key,architecture in [('e','efficientnet_b0'),('r','resnet50')]:
            run=directory(seed,key);model_config=json.loads((run/'config.json').read_text());path,payload=checked_checkpoint(run,model_config,2400)
            model=create_model(architecture,ROOT/'models/checkpoints').to('cuda');model.load_state_dict(payload['model'],strict=True);model.eval()
            # Keep the archived batch membership and size. Tensor-core
            # convolution rounding otherwise changes near-threshold scores.
            anchor_scores={}
            for context_ids,context_images in context_batches:
                anchor_scores.update(zip(context_ids,predict_uint8(model,context_images)))
            reproduced=np.array([anchor_scores[identity] for identity in anchor_ids])
            original_expected=np.array([baseline.loc[identity,key] for identity in anchor_ids])
            delta=float(np.max(np.abs(reproduced-original_expected)))
            reproduction.append(dict(seed=seed,model=key,images=16,context_inference_images=sum(len(x[0]) for x in context_batches),max_abs_difference=delta,checkpoint_sha256=sha256(path)))
            assert delta<=1e-4, reproduction[-1]
            threshold=float(np.quantile(validation.loc[validation.label.eq(0),key],.95,method='higher'))
            began=time.time();scores=predict_uint8(model,variants.reshape(-1,320,320,3)).reshape(len(eligible),4)
            runtime.append(dict(seed=seed,model=key,images=len(eligible),variant_inferences=4*len(eligible),seconds=time.time()-began))
            for row,values in zip(eligible,scores):
                for score,(sigma,region) in zip(values,[(1,'disc'),(1,'off_disc'),(2,'disc'),(2,'off_disc')]):
                    predictions.append(dict(sample_id=row['sample_id'],related_group=row['related_group'],model=key,seed=seed,region=region,sigma=sigma,
                                            score=float(score),called_positive=bool(score>threshold),threshold=threshold,
                                            original_score=float(baseline.loc[row['sample_id'],key]),label=int(baseline.loc[row['sample_id'],'label'])))
            print(f'{"Smoke" if args.smoke else "Full"} seed {seed} {key}: {len(eligible)} pairs, anchor difference {delta:.2g}',flush=True)
            del model,payload;gc.collect();torch.cuda.empty_cache()
    pd.DataFrame(predictions).to_csv(out/f'stress_predictions{suffix}.csv',index=False)
    pd.DataFrame(region_metrics).to_csv(out/f'stress_region_metrics{suffix}.csv',index=False)
    pd.DataFrame(skipped).to_csv(out/f'stress_skipped{suffix}.csv',index=False)
    write_json(out/f'stress_verification{suffix}.json',dict(status='complete',smoke=args.smoke,eligible_images=len(eligible),population_images=773,
               full_cohort_eligible_images=len(originals),skipped_images=len(skipped),original_reproduction=reproduction,runtime=runtime,
               predictions_sha256=sha256(out/f'stress_predictions{suffix}.csv'),region_metrics_sha256=sha256(out/f'stress_region_metrics{suffix}.csv'),
               feature_sha256=sha256(out/'disc_features.csv'),protocol_sha256=sha256(protocol),geometry_accepted=proof['geometry_accepted'],
               execution_settings=dict(input_memory_format='contiguous NCHW, matching ImageRows',normalization='CPU before CUDA transfer, matching ImageRows',convolution_tf32=True,cudnn_benchmark=False,cudnn_deterministic=False),
               interpretation='development sensitivity' if proof['geometry_accepted'] else 'exploratory region sensitivity; geometry acceptance failed',
               inference_role='boundary only',protected_test_inference=0))
    print('Paired local defocus complete',flush=True)


if __name__=='__main__':main()
