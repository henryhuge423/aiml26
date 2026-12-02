"""Prepare matched native/thumbnail optic-disc requests without filtering photos."""
from concurrent.futures import ThreadPoolExecutor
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
from training.disc_segmenter import SegmentedDiscLocator
from training.disc_quality import location_from_mask
from training.disc_regions import square
from training.native_roi import thumbnail, matched_crops
from training.data import sha256

RUN=ROOT/'runs/native_roi_20261202'
OUT=ROOT/'data/prepared/native_roi_20261202'


def read_metadata(path):
    try:return json.loads(path.read_text())
    except (ValueError,OSError):return None


def read(row):
    path=ROOT/'data'/row.get('original_path',row['path'])
    if not path.is_file():path=ROOT/'data'/row['path']
    # Several MSHF originals are TIFF payloads under .jpg names. The existing
    # pipeline provides lossless, full-resolution PNG conversions of those photos.
    if row['path'].startswith('external_quality/mshf/lossless_png_for_training/'):
        path=ROOT/'data'/row['path']
    with Image.open(path) as im:
        size=im.size
        pixels=np.asarray(thumbnail(im)).copy()
    actual_hash=sha256(path)
    expected=row.get('original_sha256','') if str(path.relative_to(ROOT/'data')).replace('\\','/')==row.get('original_path','') else row['sha256']
    if not isinstance(expected,str) or not expected:expected=row['sha256']
    if expected and actual_hash!=expected:raise ValueError('Actual source hash differs from the manifest: '+row['sample_id'])
    return row,path,size,pixels,actual_hash


def save(record):
    row,path,size,pixels,actual_hash,location=record
    fallback=location.status!='ok'
    diameter=location.diameter_px if not fallback else 64.
    box=square(location.center_xy, max(8,round(2*diameter))) if not fallback else (96,96,224,224)
    with Image.open(path) as photo:
        high,low,preview,native_box=matched_crops(photo,box)
    directory=OUT/'crops'/row['sha256'][:2]
    directory.mkdir(parents=True,exist_ok=True)
    paths={key:directory/(row['sha256']+'-'+key+'.png') for key in ('native','low','global')}
    for key,im in zip(paths,(high,low,preview)):
        im.save(paths[key],compress_level=1)
    result=dict(sha256=row['sha256'],mapping_version=2,actual_source_path=path.relative_to(ROOT).as_posix(),
        actual_source_sha256=actual_hash,source_fallback=path.relative_to(ROOT/'data').as_posix()!=row.get('original_path',''),
        original_width=size[0],original_height=size[1],
        locator_status=location.status,locator_fallback=fallback,disc_diameter_320=diameter,
        disc_diameter_native=diameter*max(size)/320,box_320=list(box),native_box=list(native_box),
        crop_side_native=(box[2]-box[0])*max(size)/320,
        native_bytes=paths['native'].stat().st_size,low_bytes=paths['low'].stat().st_size,
        original_bytes=path.stat().st_size,
        **{key+'_path':p.relative_to(ROOT).as_posix() for key,p in paths.items()})
    (directory/(row['sha256']+'.json')).write_text(json.dumps(result),encoding='utf-8')
    return result


def main():
    torch.set_num_threads(4)
    cv2.setNumThreads(1)
    RUN.mkdir(parents=True,exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    disease=pd.read_csv(ROOT/'data/prepared/expanded_20261113/manifest.csv',keep_default_na=False)
    disease=disease[disease['split'].isin(['train','val','boundary','test','external_acrima','external_hygd'])].copy()
    disease['role']=disease['split'].map({'train':'train','val':'validation'}).fillna('disease_evaluation')
    publication=pd.read_csv(ROOT/'data/prepared/publication_acquisition_20261201/manifest.csv',keep_default_na=False)
    publication['original_path']=publication['path']
    publication['split']=publication['original_split']
    publication['role']=publication['role'].map({'policy_train':'policy_validation','evaluation':'publication_evaluation'})
    rows=pd.concat([disease,publication],ignore_index=True)
    unique=rows.drop_duplicates('sha256').to_dict('records')
    print('scanning available crop metadata',flush=True)
    markers=list((OUT/'crops').glob('*/*.json'))
    with ThreadPoolExecutor(max_workers=8) as pool:
        metadata_cache={value['sha256']:value for value in pool.map(read_metadata,markers) if value is not None and value.get('mapping_version')==2}
    pending=[row for row in unique if row['sha256'] not in metadata_cache]
    print('loaded manifest; pending '+str(len(pending)),flush=True)
    locator=SegmentedDiscLocator(ROOT/'runs/capture_20261201/segmentation/best.pt','cuda')
    print('loaded locator',flush=True)
    started=time.time()
    with ThreadPoolExecutor(max_workers=4) as pool:
        for start in range(0,len(pending),16):
            loaded=list(pool.map(read,pending[start:start+16]))
            pixels=np.stack([entry[3] for entry in loaded])
            x=torch.from_numpy(pixels).permute(0,3,1,2).cuda().float()/255
            if locator.size!=320:
                x=torch.nn.functional.interpolate(x,(locator.size,locator.size),mode='bilinear',align_corners=False)
            with torch.inference_mode(),torch.autocast('cuda'):
                probability=locator.model((x-locator.mean)/locator.std).sigmoid().float().cpu().numpy()[:,0]
            records=[]
            for item,p in zip(loaded,probability):
                mask=(p>=.5).astype(np.uint8)
                count,labels,stats,_=cv2.connectedComponentsWithStats(mask,8)
                if count>1:mask=(labels==1+np.argmax(stats[1:,cv2.CC_STAT_AREA])).astype(np.uint8)
                mask=cv2.resize(mask,(320,320),interpolation=cv2.INTER_NEAREST)
                location=location_from_mask(mask)
                if location.status=='ok' and not .001<mask.mean()<.12:location.status='implausible_disc_area'
                records.append((*item,location))
            for value in pool.map(save,records):metadata_cache[value['sha256']]=value
            done=min(start+16,len(pending))
            if done%256==0 or done==len(pending):
                state=dict(stage='preparing',completed=len(unique)-len(pending)+done,total=len(unique),elapsed_seconds=time.time()-started)
                (RUN/'preparation-status.json').write_text(json.dumps(state),encoding='utf-8')
                print(json.dumps(state),flush=True)
    metadata=pd.DataFrame([metadata_cache[r['sha256']] for r in unique])
    for key in ['box_320','native_box']:metadata[key]=metadata[key].map(json.dumps)
    joined=rows.merge(metadata,on='sha256',validate='many_to_one')
    joined.to_csv(OUT/'manifest.csv',index=False)
    train_hashes=set(joined.loc[joined.role.eq('train'),'actual_source_sha256'])
    identity=dict(train_unique_actual_photos=len(train_hashes),role_unique_actual_photos=joined.groupby('role').actual_source_sha256.nunique().to_dict(),
        train_overlap_by_role={role:int(g.actual_source_sha256.isin(train_hashes).sum()) for role,g in joined[~joined.role.eq('train')].groupby('role')})
    summary=dict(status='complete',unique_photos=len(unique),records=len(rows),roles=rows.role.value_counts().to_dict(),
        fallback=int(metadata.locator_fallback.sum()),resolution_by_source=rows[['sha256','source','role']].merge(metadata,on='sha256').groupby(['role','source']).agg(
        photos=('sha256','size'),median_native_disc_diameter=('disc_diameter_native','median'),median_thumbnail_disc_diameter=('disc_diameter_320','median')).reset_index().to_dict('records'),
        mapping='predicted from 320 thumbnail; identical physical EXTENT for native and thumbnail crops',
        identity=identity,
        locator_sha256=sha256(ROOT/'runs/capture_20261201/segmentation/best.pt'),code_sha256=sha256(Path(__file__)))
    (RUN/'preparation-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    (RUN/'preparation-status.json').write_text(json.dumps(dict(stage='complete')),encoding='utf-8')


if __name__=='__main__':main()
