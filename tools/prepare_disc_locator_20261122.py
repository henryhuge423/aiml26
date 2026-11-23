"""Prepare the already-released Chaksu training subset with official disc masks."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import BytesIO
import argparse
import json
import math
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import torch
from training.data import sha256
from training.disc_quality import location_from_mask, to_model, split_guard
from tools.disc_source_io_20261122 import RangeFile
from tools.audit_justraigs_disc_20261122 import write_json


def training_guard(training, full):
    split_guard(training,allowed=('train',))
    protected=full.loc[~full.split.eq('train')]
    if set(training.related_group) & set(protected.related_group):
        raise ValueError('locator training group in protected role')
    if set(training.sha256) & set(protected.sha256):
        raise ValueError('locator training photograph in protected role')
    if not training.source.eq('chaksu').all():
        raise ValueError('unexpected locator training source')
    if not training.official_split.eq('train').all():
        raise ValueError('locator data not official training')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',default='configs/disc_quality_20261122/protocol.json')
    args=parser.parse_args()
    config_path=ROOT/args.config
    config=json.loads(config_path.read_text())
    out=ROOT/config['run_dir']
    assert json.loads((out/'protocol-binding.json').read_text())['sha256']==sha256(config_path)
    assert sha256(ROOT/config['manifest'])==config['manifest_sha256']
    full=pd.read_csv(ROOT/config['manifest'],keep_default_na=False)
    training=full.loc[full.source.eq('chaksu') & full.split.eq('train')].sort_values('sample_id').copy()
    training_guard(training,full)
    assert len(training)==517
    audit_path=out/'locator-data-audit.json'
    if audit_path.exists():
        previous=json.loads(audit_path.read_text())
        assert previous['protocol_sha256']==sha256(config_path)
        for path,digest in previous['outputs_sha256'].items():
            assert sha256(ROOT/path)==digest
        print('Reusing bound locator dataset',flush=True)
        return
    cache=out/'source_metadata'
    file=RangeFile('https://ndownloader.figshare.com/files/37875672',8629271653,cache/'chaksu_train_directory.bin')
    masks_dir=ROOT/'data/prepared/disc_locator_20261122/masks'
    masks_dir.mkdir(parents=True,exist_ok=True)
    prepared=[]
    with zipfile.ZipFile(file) as archive:
        for camera in ('Bosch','Forus','Remidio'):
            entries=[x for x in archive.infolist() if f'/{camera}/Disc/Majority/' in x.filename and x.file_size>0]
            start=min(x.header_offset for x in entries)
            end=max(x.header_offset+x.compress_size+300 for x in entries)
            if start < file.start:
                file.prefetch(start,end,cache/f'chaksu-disc-majority-{camera}.bin')
        for i,row in enumerate(training.to_dict('records')):
            path=ROOT/'data'/row['path']
            camera=path.parent.name
            member=f'Train/5.0_OD_OC_Mean_Median_Majority_STAPLE/{camera}/Disc/Majority/{path.stem}.tif'
            raw=archive.read(member)  # ZipFile verifies each decompressed member's CRC.
            mask=np.asarray(Image.open(BytesIO(raw)))>0
            location=location_from_mask(mask)
            with Image.open(path) as image:
                width,height=image.size
            if mask.shape!=(height,width):
                raise ValueError(f'annotation/image dimension mismatch: {member}')
            if location.status!='ok':
                raise ValueError(f'invalid training geometry: {member}, {location.status}')
            center,diameter=to_model(location.center_xy,location.diameter_px,width,height)
            mask_path=masks_dir/f'{camera}-{path.stem}.png'
            Image.fromarray(mask.astype(np.uint8)*255).save(mask_path)
            prepared.append(dict(sample_id=row['sample_id'],path=row['path'],sha256=row['sha256'],
                                 source='chaksu',split='train',official_split='train',related_group=row['related_group'],
                                 patient_id=row['patient_id'],camera=camera,width=width,height=height,
                                 mask_path=mask_path.relative_to(ROOT).as_posix(),mask_sha256=sha256(mask_path),
                                 archive_member=member,archive_member_crc32=archive.getinfo(member).CRC,
                                 center_x=location.center_xy[0],center_y=location.center_xy[1],diameter_px=location.diameter_px,
                                 target_x=center[0]/320,target_y=center[1]/320,target_log_diameter=math.log(diameter/320)))
            if (i+1)%100==0:
                print(f'Official masks verified: {i+1}/{len(training)}',flush=True)
    frame=pd.DataFrame(prepared)
    destination=ROOT/'data/prepared/disc_locator_20261122/train_manifest.csv'
    frame.to_csv(destination,index=False)

    def load(row):
        path=ROOT/'data'/row['path']
        if sha256(path)!=row['sha256']:
            raise ValueError(f'training photo changed: {path}')
        with Image.open(path) as image:
            image=image.convert('RGB')
            image=ImageOps.pad(image,(max(image.size),)*2,color=0)
            image=image.resize((320,320),Image.Resampling.BILINEAR)
            return np.asarray(image).copy()
    print('Preparing 320 x 320 image cache from training photographs only',flush=True)
    with ThreadPoolExecutor(4) as pool:
        images=np.stack(list(pool.map(load,prepared)))
    cache_path=destination.with_name('train320.pt')
    torch.save(dict(images=torch.from_numpy(images),targets=torch.tensor(frame[['target_x','target_y','target_log_diameter']].to_numpy(),dtype=torch.float32),
                    sample_ids=frame.sample_id.to_list(),protocol_sha256=sha256(config_path),manifest_sha256=sha256(destination)),cache_path)
    audit=dict(status='ready',executed_at_utc=datetime.now(timezone.utc).isoformat(),command=sys.argv,
               protocol_sha256=sha256(config_path),project_manifest_sha256=config['manifest_sha256'],
               training_images=len(frame),training_related_groups=frame.related_group.nunique(),
               camera_counts=frame.camera.value_counts().to_dict(),patient_id_unknown=int(frame.patient_id.eq('').sum()),
               training_role='project train and official Train',validation_or_development_training_images=0,
               protected_test_training_images=0,protected_test_inference=0,
               annotation_source='https://doi.org/10.6084/m9.figshare.20123135.v2',
               reference='official Disc/Majority consensus mask, foreground > 0',
               source_archive_size=8629271653,source_archive_verification='exact HTTP ranges and ZIP member CRC32; per-output SHA256',
               prior_association_audit_sha256={p:sha256(ROOT/p) for p in ['data/audit/data_expansion_20261113/local_decisions.csv','data/audit/data_expansion_20261113/local_summary.json','data/audit/data_expansion_20261113/final_confirmed_edges.csv']},
               approximate_overlap_policy='only previously admitted frozen project training rows; existing ambiguous associations excluded by release',
               geometric_acceptance='pending independent official Test acquisition and association audit',
               outputs_sha256={p.relative_to(ROOT).as_posix():sha256(p) for p in (destination,cache_path)})
    write_json(audit_path,audit)
    print(json.dumps(audit,indent=2),flush=True)


if __name__=='__main__':
    main()
