"""Acquire all official Chaksu Test photographs and audit associations before geometry."""
from datetime import datetime, timezone
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import cv2
import numpy as np
import pandas as pd
from PIL import Image
from training.data import sha256
from tools.audit_justraigs_disc_20261122 import write_json
from tools.disc_source_io_20261122 import RangeFile


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',default='configs/disc_quality_20261122/protocol.json')
    args=parser.parse_args()
    config_path=ROOT/args.config
    config=json.loads(config_path.read_text())
    out=ROOT/config['run_dir']/'completion'
    out.mkdir(parents=True,exist_ok=True)
    metadata=ROOT/config['run_dir']/'source_metadata'
    if not (out/'execution-protocol.json').exists():
        write_json(out/'execution-protocol.json',dict(protocol_sha256=sha256(config_path),
                   frozen_at_utc=datetime.now(timezone.utc).isoformat(),geometry_sampling='all official Test originals with matching Majority contours; no outcome sampling',
                   association_candidate_radius=6,association_confirmation='existing SIFT/RANSAC compare_pair; confirmed or ambiguous are excluded',
                   foreground_threshold=8,erosion_kernel=5,local_size=128,rounding='nearest integer, ties to even',
                   mask_taper='outer 0.15 D inside radius D, cosine taper',disease_inference_batch=32,
                   missing_measurements='preserved in full role denominator',analysis_role='retrospective development',
                   independent_disease_test_inference=0))
    manifest_path=out/'geometry_manifest.csv'
    if (out/'geometry-association-audit.json').exists():
        audit=json.loads((out/'geometry-association-audit.json').read_text())
        assert sha256(manifest_path)==audit['manifest_sha256']
        print('Reusing completed geometric association audit',flush=True)
        return
    file=RangeFile('https://ndownloader.figshare.com/files/37875687',2704908552,metadata/'chaksu_test_directory.bin')
    originals=ROOT/'data/external/chaksu_test_20261122/originals'
    masks=originals.parent/'masks'
    records=[]
    with zipfile.ZipFile(file) as archive:
        selected=[x for x in archive.infolist() if x.filename.startswith('Test/1.0_Original_Fundus_Images/') and Path(x.filename).suffix.lower() in ('.jpg','.jpeg','.png')]
        for camera in ('Bosch','Forus','Remidio'):
            for kind in ('original','mask'):
                entries=[x for x in (selected if kind=='original' else archive.infolist()) if (f'/{camera}/' in x.filename if kind=='original' else f'/{camera}/Disc/Majority/' in x.filename and x.file_size>0)]
                start=min(x.header_offset for x in entries);end=max(x.header_offset+x.compress_size+300 for x in entries)
                if start<file.start:
                    print(f'Fetching official Test {camera} {kind}: {(end-start)/1e6:.1f} MB',flush=True)
                    file.prefetch(start,end,metadata/f'chaksu-test-{camera}-{kind}.bin')
        for i,entry in enumerate(sorted(selected,key=lambda x:x.filename)):
            camera=Path(entry.filename).parent.name
            path=originals/camera/Path(entry.filename).name
            path.parent.mkdir(parents=True,exist_ok=True)
            raw=archive.read(entry)
            if path.exists():assert path.read_bytes()==raw
            else:path.write_bytes(raw)
            member=f'Test/5.0_OD_OC_Mean_Median_Majority_STAPLE/{camera}/Disc/Majority/{path.stem}.tif'
            if member not in archive.namelist():
                print(f'Missing contour: {entry.filename}',flush=True)
                continue
            mask_path=masks/camera/(path.stem+'.tif');mask_path.parent.mkdir(parents=True,exist_ok=True)
            mask_path.write_bytes(archive.read(member))
            with Image.open(path) as image:width,height=image.size
            with Image.open(mask_path) as image:
                assert image.size==(width,height)
                assert (np.asarray(image)>0).any()
            records.append(dict(sample_id=f'chaksu-official-test:{camera}:{path.stem}',path=path.relative_to(ROOT).as_posix(),
                                sha256=sha256(path),mask_path=mask_path.relative_to(ROOT).as_posix(),mask_sha256=sha256(mask_path),
                                camera=camera,width=width,height=height,official_split='Test',patient_id='',patient_id_status='unknown',
                                archive_member=entry.filename,archive_crc32=entry.CRC,mask_member=member))
            if (i+1)%50==0:print(f'Official Test photographs verified: {i+1}/{len(selected)}',flush=True)
    pd.DataFrame(records).to_csv(out/'geometry-acquisition.csv',index=False)
    print('Auditing exact hashes and all radius-six associations',flush=True)
    from tools import audit_external_overlap_20261113 as association
    A=association.A
    cv2.setNumThreads(1);cv2.setRNGSeed(20261122)
    historical=[]
    input_paths=['data/audit/session_20261110/eyeq_overlap/features.jsonl','data/audit/data_expansion_20261113/local_features.jsonl']
    for name in input_paths:
        with (ROOT/name).open(encoding='utf-8') as stream:
            historical.extend(json.loads(line) for line in stream)
    by_sha={}
    for row in historical:by_sha.setdefault(row['sha256'],row)
    historical=list(by_sha.values())
    index=A.HashIndex([r['hashes'][0] for r in historical])
    candidates=[];excluded=set();features=[]
    for record in records:
        path=ROOT/record['path'];gray=association.thumbnail(str(path))
        hashes=[A.phash(A.orient(gray,o)) for o in range(8)]
        features.append(dict(record,hashes=hashes))
        if record['sha256'] in by_sha:
            excluded.add(record['sample_id'])
            candidates.append(dict(sample_id=record['sample_id'],path_a=str(path),path_b=by_sha[record['sha256']]['path'],decision='exact_file_sha256'))
            continue
        hits={}
        for orientation,value in enumerate(hashes):
            for target,distance in index.query(value,6):
                if target not in hits or distance<hits[target][0]:hits[target]=(distance,orientation)
        for target,(distance,orientation) in hits.items():
            candidates.append(dict(sample_id=record['sample_id'],path_a=str(path),path_b=historical[target]['path'],hash_distance=distance,orientation=orientation))
    write_json(out/'geometry-features.json',features)
    pd.DataFrame(candidates).to_csv(out/'geometry-association-candidates.csv',index=False)
    print(f'Association candidates: {len(candidates)}',flush=True)
    metrics=[]
    # Existing thumbnail cache gives exact historical pixels without touching
    # disease-test photographs or requesting disease-model inference.
    association.load_historical_gray_cache()
    began=time.time()
    for i,candidate in enumerate(candidates):
        if candidate.get('decision'):
            metric=candidate
        else:
            try:metric=association.compare_pair(candidate)
            except (FileNotFoundError,ValueError) as exc:
                metric=dict(candidate,decision='ambiguous_exclude',error=str(exc))
        metrics.append(metric)
        if metric['decision']!='rejected_pHash_collision':excluded.add(metric['sample_id'])
        if (i+1)%100==0:print(f'Association comparisons {i+1}/{len(candidates)}, {time.time()-began:.1f}s',flush=True)
    pd.DataFrame(metrics).to_csv(out/'geometry-association-metrics.csv',index=False)
    for record in records:
        record['association_status']='excluded_confirmed_or_ambiguous' if record['sample_id'] in excluded else 'eligible_after_image_audit'
        record['related_group']=record['sample_id']
    # Guard repeated new photographs too; do not call duplicate photographs
    # independent acceptance observations.
    frame=pd.DataFrame(records)
    duplicate=frame.sha256.duplicated(keep=False)
    frame.loc[duplicate,'association_status']='excluded_within_acceptance_duplicate'
    frame.to_csv(manifest_path,index=False)
    write_json(out/'geometry-association-audit.json',dict(status='complete',official_test_images=len(selected),
               complete_contours=len(frame),eligible_images=int(frame.association_status.eq('eligible_after_image_audit').sum()),
               status_counts=frame.association_status.value_counts().to_dict(),camera_counts=frame.camera.value_counts().to_dict(),
               patient_ids_unknown=int(frame.patient_id.eq('').sum()),historical_unique_hashes=len(historical),candidates=len(candidates),
               candidate_decisions=dict(Counter(x['decision'] for x in metrics)),manifest_sha256=sha256(manifest_path),
               input_sha256={p:sha256(ROOT/p) for p in input_paths},protocol_sha256=sha256(config_path),
               interpretation='known image associations audited; patient identity remains unknown',protected_disease_test_inference=0))
    print('Independent geometry acquisition and association audit complete',flush=True)


if __name__=='__main__':main()
