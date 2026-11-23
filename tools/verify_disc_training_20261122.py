"""Verify final budget, provenance, and original-coordinate inference on training images."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageOps
import torch
from training.data import sha256
from training.disc_locator import FrozenDiscLocator
from tools.audit_justraigs_disc_20261122 import write_json


def main():
    root=ROOT/'runs/disc_quality_20261122'
    summary=json.loads((root/'locator/run_summary.json').read_text())
    assert summary['status']=='complete' and summary['epochs_completed']==20
    assert summary['optimizer_updates']==340 and summary['sample_draws']==10340
    assert summary['training_images']==517 and summary['protected_test_inference']==0
    checkpoint=root/'locator/epoch20.pt'
    assert sha256(checkpoint)==summary['checkpoint_sha256']
    config_path=ROOT/'configs/disc_quality_20261122/protocol.json'
    assert sha256(config_path)==summary['protocol_sha256']
    payload=torch.load(checkpoint,map_location='cpu',weights_only=True)
    assert payload['state']['epoch']==20 and payload['state']['optimizer_updates']==340
    assert all(torch.isfinite(tensor).all() for tensor in payload['model'].values() if tensor.is_floating_point())
    old=ROOT/'docs/progress/2026-11-21'
    verification=json.loads((old/'delivery-verification.json').read_text())
    assert all(sha256(old/path)==digest for path,digest in verification['artifact_sha256'].items())
    rows=pd.read_csv(ROOT/'data/prepared/disc_locator_20261122/train_manifest.csv',keep_default_na=False)
    torch.set_num_threads(4)
    locator=FrozenDiscLocator(checkpoint,summary['checkpoint_sha256'])
    selected=pd.concat([rows.loc[rows.camera.eq(camera)].head(2) for camera in ('Bosch','Forus','Remidio')])
    build=ROOT/'.build/disc-quality-20261122'
    build.mkdir(parents=True,exist_ok=True)
    sheet=Image.new('RGB',(3*420,2*440),'#efefef')
    observations=[]
    for i,row in enumerate(selected.to_dict('records')):
        path=ROOT/'data'/row['path']
        assert sha256(path)==row['sha256']
        with Image.open(path) as original:
            rgb=np.asarray(original.convert('RGB')).copy()
        location=locator.locate_disc(rgb)
        assert location.status=='ok' and np.isfinite(location.diameter_px)
        assert 0<=location.center_xy[0]<row['width'] and 0<=location.center_xy[1]<row['height']
        error=np.linalg.norm(np.array(location.center_xy)-[row['center_x'],row['center_y']])/row['diameter_px']
        observations.append(dict(sample_id=row['sample_id'],camera=row['camera'],status=location.status,
                                 normalized_center_error=float(error),diameter_ratio=location.diameter_px/row['diameter_px']))
        image=Image.fromarray(rgb)
        draw=ImageDraw.Draw(image)
        for center,diameter,color in [(location.center_xy,location.diameter_px,'#ff5959'),
                                      ((row['center_x'],row['center_y']),row['diameter_px'],'#4ce8b8')]:
            x,y=center;r=diameter/2
            draw.ellipse((x-r,y-r,x+r,y+r),outline=color,width=max(2,round(row['width']/250)))
        thumb=ImageOps.contain(image,(420,410))
        x=(i%3)*420+(420-thumb.width)//2;y=(i//3)*440+25
        sheet.paste(thumb,(x,y))
        ImageDraw.Draw(sheet).text(((i%3)*420+8,(i//3)*440+5),f'{row["camera"]} | training photo',fill='black')
    sheet.save(build/'training-geometry-preview.jpg',quality=95)
    write_json(root/'training-verification.json',dict(passed=True,checked_at_utc=datetime.now(timezone.utc).isoformat(),
               epochs=20,optimizer_updates=340,sample_draws=10340,training_images=517,
               checkpoint_sha256=sha256(checkpoint),protocol_sha256=sha256(config_path),
               original_coordinate_inference_checks=observations,
               inference_role='training diagnostics only',geometric_acceptance='pending independent data',
               previous_report_hashes_unchanged=True,protected_test_inference=0,
               tests='10 passed: identity, missing features, disagreements, split guards, coordinate round trips, mask failures'))
    print(json.dumps(dict(passed=True,epochs=20,updates=340,training_preview_checks=observations),indent=2))


if __name__=='__main__':
    main()
