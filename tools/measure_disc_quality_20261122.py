"""Independent geometry acceptance followed by image-only regional measurement."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from PIL import Image
import torch
from training.data import sha256
from training.disc_locator import FrozenDiscLocator
from training.disc_quality import location_from_mask,to_model
from training.disc_regions import measure_regions,square,inside
from tools.audit_justraigs_disc_20261122 import write_json


def summarize_geometry(rows):
    valid=[r for r in rows if r['localization_status']=='ok']
    covered=sum(r['crop_in_bounds'] and r['expert_coverage']>=.95 for r in rows)
    error=float(np.percentile([r['normalized_center_error'] for r in valid],90)) if valid else None
    return dict(images=len(rows),localized=len(valid),localized_fraction=len(valid)/len(rows),
                crops_covering_95pct_expert=covered,coverage_fraction=covered/len(rows),normalized_center_error_p90=error,
                failed_statuses=dict(Counter(r['localization_status'] for r in rows if r['localization_status']!='ok')),
                cut_crops=sum(not r['crop_in_bounds'] for r in rows))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--config',default='configs/disc_quality_20261122/protocol.json')
    args=parser.parse_args();config_path=ROOT/args.config;config=json.loads(config_path.read_text())
    root=ROOT/config['run_dir'];out=root/'completion';out.mkdir(parents=True,exist_ok=True)
    assert json.loads((root/'protocol-binding.json').read_text())['sha256']==sha256(config_path)
    summary=json.loads((root/'locator/run_summary.json').read_text());checkpoint=root/'locator/epoch20.pt'
    torch.set_num_threads(4);torch.backends.cudnn.benchmark=False;torch.backends.cudnn.deterministic=True
    locator=FrozenDiscLocator(checkpoint,summary['checkpoint_sha256'])
    geometry=[]
    geometry_manifest=out/'geometry_manifest.csv'
    frame=pd.read_csv(geometry_manifest,keep_default_na=False)
    frame=frame.loc[frame.association_status.eq('eligible_after_image_audit')]
    assert len(frame)>=config['geometry']['minimum_images']
    for i,row in enumerate(frame.to_dict('records')):
        path=ROOT/row['path'];mask_path=ROOT/row['mask_path']
        assert sha256(path)==row['sha256'] and sha256(mask_path)==row['mask_sha256']
        with Image.open(path) as im:rgb=np.asarray(im.convert('RGB')).copy()
        with Image.open(mask_path) as im:expert=location_from_mask(np.asarray(im)>0)
        predicted=locator.locate_disc(rgb)
        box=square(predicted.center_xy,int(round(2*predicted.diameter_px))) if predicted.status=='ok' else (0,0,0,0)
        valid_box=predicted.status=='ok' and inside(box,row['width'],row['height'])
        x1,y1,x2,y2=box
        coverage=float(expert.mask[max(0,y1):min(row['height'],y2),max(0,x1):min(row['width'],x2)].sum()/expert.mask.sum()) if predicted.status=='ok' else 0.
        error=float(np.linalg.norm(np.array(predicted.center_xy)-expert.center_xy)/expert.diameter_px) if predicted.status=='ok' else None
        geometry.append(dict(sample_id=row['sample_id'],camera=row['camera'],localization_status=predicted.status,
                             crop_in_bounds=bool(valid_box),expert_coverage=coverage,normalized_center_error=error,
                             expert_diameter_px=expert.diameter_px,predicted_diameter_px=predicted.diameter_px if predicted.status=='ok' else None))
        if (i+1)%50==0:print(f'Independent geometry {i+1}/{len(frame)}',flush=True)
    pd.DataFrame(geometry).to_csv(out/'localization_validation_rows.csv',index=False)
    total=summarize_geometry(geometry)
    passed=total['localized_fraction']>=.9 and total['coverage_fraction']>=.9 and total['normalized_center_error_p90'] is not None and total['normalized_center_error_p90']<=.5
    validation=dict(status='complete',accepted=passed,overall=total,
                    per_camera={c:summarize_geometry([r for r in geometry if r['camera']==c]) for c in sorted(frame.camera.unique())},
                    reference='audited Chaksu official Test, official Disc/Majority contours',checkpoint_sha256=sha256(checkpoint),
                    protocol_sha256=sha256(config_path),association_manifest_sha256=sha256(geometry_manifest),
                    rows_sha256=sha256(out/'localization_validation_rows.csv'),protected_disease_test_inference=0)
    write_json(out/'localization_validation.json',validation)
    print(json.dumps(validation,indent=2),flush=True)
    manifest=pd.read_csv(ROOT/config['manifest'],keep_default_na=False)
    assert sha256(ROOT/config['manifest'])==config['manifest_sha256']
    images=manifest.loc[manifest.source.eq(config['source']) & manifest.split.isin(config['roles'])].sort_values('sample_id')
    assert len(images)==1540
    features=[];masks=out/'disc_masks';masks.mkdir(exist_ok=True)
    started=time.time()
    for i,row in enumerate(images.to_dict('records')):
        path=ROOT/'data'/row['path'];assert sha256(path)==row['sha256']
        with Image.open(path) as im:rgb=np.asarray(im.convert('RGB')).copy()
        location=locator.locate_disc(rgb)
        values=measure_regions(rgb,location)
        record={key:row[key] for key in ('sample_id','split','related_group','path','sha256')}
        record.update(localization_status=location.status,center_x=location.center_xy[0],center_y=location.center_xy[1],
                      diameter_px=location.diameter_px,diameter_model_px=location.diameter_px*320/max(rgb.shape[:2]),
                      image_width=rgb.shape[1],image_height=rgb.shape[0],**values)
        for key in ('disc_box','off_disc_box'):record[key]=json.dumps(record[key])
        Image.fromarray(location.mask.astype(np.uint8)*255).save(masks/(row['sample_id'].replace(':','_')+'.png'))
        features.append(record)
        if (i+1)%200==0:print(f'Image-only regional measurements {i+1}/1540, {time.time()-started:.1f}s',flush=True)
    output=pd.DataFrame(features)
    assert output.sample_id.is_unique and output.groupby('split').size().to_dict()==config['roles']
    output.to_csv(out/'disc_features.csv',index=False)
    write_json(out/'measurement-verification.json',dict(status='complete',images=len(output),roles=config['roles'],
               region_statuses=output.region_status.value_counts().to_dict(),localization_statuses=output.localization_status.value_counts().to_dict(),
               geometry_accepted=passed,analysis_interpretation='development analysis' if passed else 'exploratory development; geometric acceptance failed',
               measurements_frozen_before_case_groups_loaded=True,features_sha256=sha256(out/'disc_features.csv'),
               checkpoint_sha256=sha256(checkpoint),implementation_sha256={p:sha256(ROOT/p) for p in ['training/disc_regions.py','training/disc_locator.py','tools/measure_disc_quality_20261122.py']},
               protocol_sha256=sha256(config_path),protected_test_inference=0))
    print('All 1540 regional measurement rows frozen',flush=True)


if __name__=='__main__':main()
