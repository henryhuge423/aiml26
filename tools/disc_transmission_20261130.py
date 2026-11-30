"""Paired development replay of whole-frame and two-part JPEG transmissions."""
import argparse
import io
import json
from pathlib import Path
import struct
import sys
from zipfile import ZipFile

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.analyze_matched_backbones_20261118 import checked_checkpoint
from tools.analyze_research_followup_20261121 import directory
from tools.stress_disc_20261122 import predict_uint8
from training.data import sha256
from training.disc_locator import FrozenDiscLocator
from training.disc_quality import location_from_mask, split_guard
from training.disc_regions import measure_regions, square
from training.models import create_model

OLD = ROOT / 'runs/disc_quality_20261122'
OUT = ROOT / 'docs/progress/2026-11-30'
BUDGET = 8192
HEADER = struct.Struct('>4H2I')  # patch corners and two stream lengths
LINEAR = Image.Resampling.BILINEAR
SEEDS = (20261115, 20261116, 20261117)


def jpeg(image, limit):
    """Binary search JPEG quality 1..95 for a payload below the byte ceiling."""
    low, high = 1, 95
    best = None
    while low <= high:
        quality = (low + high) // 2
        stream = io.BytesIO()
        image.save(stream, 'JPEG', quality=quality, subsampling=2)
        payload = stream.getvalue()
        if len(payload) <= limit:
            best = payload
            low = quality + 1
        else:
            high = quality - 1
    if best is None:
        raise ValueError('JPEG at minimum quality exceeded its byte allocation')
    return best


def transmit(canvas, box=None):
    """Encode, serialize, and decode only the bytes available to the receiver."""
    available = BUDGET - HEADER.size
    patch = b''
    if box is None:
        box = (0, 0, 0, 0)
        side = 320
    else:
        assert 0 <= box[0] < box[2] <= 512 and 0 <= box[1] < box[3] <= 512
        patch = jpeg(canvas.crop(box), int(.4 * available))
        side = 192
    base = jpeg(canvas.resize((side, side), LINEAR), available - len(patch))
    packet = HEADER.pack(*box, len(base), len(patch)) + base + patch
    assert len(packet) <= BUDGET
    x1, y1, x2, y2, nbase, npatch = HEADER.unpack_from(packet)
    start = HEADER.size
    thumb = Image.open(io.BytesIO(packet[start:start+nbase])).convert('RGB')
    restored = thumb.resize((512, 512), LINEAR)
    thumb_view = np.asarray(restored.resize((320,320), LINEAR)) if npatch else np.asarray(thumb)
    if npatch:
        tile = Image.open(io.BytesIO(packet[start+nbase:])).convert('RGB')
        assert tile.size == (x2-x1, y2-y1)
        restored.paste(tile, (x1, y1))
    # The single-stream receiver already has the required 320-pixel image.
    model_view = restored.resize((320, 320), LINEAR) if npatch else thumb
    return restored, np.asarray(model_view), len(packet), thumb_view, HEADER.size+nbase


def geometry():
    manifest = pd.read_csv(OLD / 'completion/geometry_manifest.csv')
    eligible = manifest[manifest.association_status.eq('eligible_after_image_audit')]
    summary = json.loads((OLD / 'locator/run_summary.json').read_text())
    locator = FrozenDiscLocator(OLD / 'locator/epoch20.pt', summary['checkpoint_sha256'])
    results = []
    for row in eligible.itertuples():
        path, maskpath = ROOT / row.path, ROOT / row.mask_path
        assert sha256(path) == row.sha256 and sha256(maskpath) == row.mask_sha256
        with Image.open(path) as source, Image.open(maskpath) as expert:
            rgb = source.convert('RGB')
            side = max(rgb.size)
            canvas = ImageOps.pad(rgb, (side, side), color=0).resize((512, 512), LINEAR)
            mask = ImageOps.pad(expert.convert('L'), (side, side), color=0).resize(
                (512, 512), Image.Resampling.NEAREST)
            predicted = locator.locate_disc(np.asarray(rgb))
        ref = np.asarray(mask) > 0
        truth = location_from_mask(ref)
        base = np.asarray(canvas, dtype=float)
        field = (base.max(axis=2) > 8) & ~ref
        for name, location in [('uniform', None), ('expert', truth), ('predicted', predicted)]:
            box = None
            if location is not None and location.status == 'ok':
                center = np.asarray(location.center_xy)
                diameter = location.diameter_px
                if name == 'predicted':
                    center = (center + np.rint([(side-rgb.width)/2, (side-rgb.height)/2])) * 512/side
                    diameter *= 512/side
                box = tuple(np.clip(square(center, round(2*diameter)), 0, 512))
            restored, _, size, _, _ = transmit(canvas, box)
            diff = np.abs(np.asarray(restored, dtype=float) - base)
            results.append(dict(sample_id=row.sample_id, camera=row.camera, method=name,
                                bytes=size, disc_mae=diff[ref].mean(), field_outside_disc_mae=diff[field].mean()))
    assert len(results) == 229*3
    pd.DataFrame(results).to_csv(OUT / 'geometry-fidelity.csv', index=False)


def capture_pairs():
    pairs = pd.read_csv(OUT.parent/'2026-11-29/paired-replay.csv', dtype={'pair_id':str})
    pairs = pairs[pairs.role.isin(['within_source_replay','cross_source_replay'])]
    assert len(pairs) == 78
    summary = json.loads((OLD/'locator/run_summary.json').read_text())
    locator = FrozenDiscLocator(OLD/'locator/epoch20.pt', summary['checkpoint_sha256'])
    records = []
    with ZipFile(ROOT/'data/external/real_fundus/Real_Fundus.zip') as archive:
        for row in pairs.itertuples():
            rec = dict(source=row.source, pair_id=row.pair_id)
            for grade in ('low','high'):
                image_name = getattr(row, grade+'_image')
                source = (archive.open(image_name) if row.source=='Real Fundus' else
                          (ROOT/'data/external_quality/hrf_same_eye_quality_pairs'/image_name).open('rb'))
                with source, Image.open(source) as photo:
                    canvas = np.asarray(ImageOps.pad(photo.convert('RGB'), (768,768), method=LINEAR))
                metrics = measure_regions(canvas, locator.locate_disc(canvas))
                rec['local_'+grade] = metrics['disc_log_laplacian_variance']
                rec['status_'+grade] = metrics['region_status']
                rec['global_'+grade] = getattr(row,'green_laplacian_variance_'+grade)
                rec['q_'+grade] = getattr(row,'q_'+grade)
            rec['local_available'] = np.isfinite([rec['local_low'],rec['local_high']]).all()
            for name in ('global','local','q'):
                key = 'global' if name=='local' and not rec['local_available'] else name
                rec[name+'_correct'] = rec[key+'_high'] > rec[key+'_low']
                assert rec[key+'_high'] != rec[key+'_low']
            records.append(rec)
    pd.DataFrame(records).to_csv(OUT/'capture-disc-pairs.csv',index=False)


def disease():
    features = pd.read_csv(OLD / 'completion/disc_features.csv')
    split_guard(features)
    assert features.groupby('split').size().to_dict() == {'boundary':773, 'val':767}
    models = {}
    for seed in SEEDS:
        run = directory(seed, 'e')
        _, payload = checked_checkpoint(run, json.loads((run/'config.json').read_text()), 2400)
        model = create_model('efficientnet_b0', ROOT/'models/checkpoints').cuda()
        model.load_state_dict(payload['model'], strict=True)
        models[seed] = model.eval()
    results = []
    for start in range(0, len(features), 32):
        batch = features.iloc[start:start+32]
        methods = ('original', 'uniform', 'disc', 'off_disc', 'base_only')
        views = {m: [] for m in methods}
        records = []
        for row in batch.itertuples():
            path = ROOT/'data'/row.path
            assert sha256(path) == row.sha256
            with Image.open(path) as image:
                canvas = image.convert('RGB')
            assert canvas.size == (512, 512)
            views['original'].append(np.asarray(canvas.resize((320,320), LINEAR)))
            records.append(dict(sample_id=row.sample_id, split=row.split, related_group=row.related_group,
                                paired_roi=row.region_status=='ok'))
            _, uniform, size, _, _ = transmit(canvas)
            views['uniform'].append(uniform)
            records[-1]['uniform_bytes'] = size
            for m in ('disc', 'off_disc'):
                if row.region_status == 'ok':
                    _, rgb, size, preview, preview_size = transmit(canvas, tuple(json.loads(getattr(row, m+'_box'))))
                else:
                    rgb, size = uniform, records[-1]['uniform_bytes']
                    preview, preview_size = rgb, size
                views[m].append(rgb)
                records[-1][m+'_bytes'] = size
                if m == 'disc':
                    views['base_only'].append(preview)
                    records[-1]['base_only_bytes'] = preview_size
        for m, arrays in views.items():
            data = np.stack(arrays)
            for seed, model in models.items():
                for rec, score in zip(records, predict_uint8(model, data)):
                    rec[f'{m}_{seed}'] = score
        results.extend(records)
    pd.DataFrame(results).to_csv(OUT / 'transmission-predictions.csv', index=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    tasks = {'geometry':geometry, 'disease':disease, 'pairs':capture_pairs}
    parser.add_argument('task', choices=tasks)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    torch.set_num_threads(4)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.allow_tf32 = True
    tasks[args.task]()
