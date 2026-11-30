"""Prepare shuffled, pixel-preserving reader material from the two replay cohorts."""
import csv
from pathlib import Path
import shutil
from zipfile import ZipFile

import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'data/review/capture-disc-20261130'
INFO = ROOT/'runs/capture_disc_20261130'
FIELDS = ['image_id','disc_complete','superior_rim_gradable','inferior_rim_gradable',
          'cup_boundary_gradable','suspected_artifacts','notes']


def main():
    pairs = pd.read_csv(ROOT/'docs/progress/2026-11-29/paired-replay.csv', dtype={'pair_id':str})
    pairs = pairs[pairs.role.isin(['within_source_replay','cross_source_replay'])]
    rng = np.random.default_rng(20261130)
    identifiers = iter(rng.permutation(np.arange(1,157)))
    images = OUT/'images'
    images.mkdir(parents=True,exist_ok=True)
    INFO.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/'docs/progress/2026-11-30/reader-instructions.md',OUT/'instructions.md')
    key = []
    with ZipFile(ROOT/'data/external/real_fundus/Real_Fundus.zip') as archive:
        for row in pairs.itertuples():
            for grade in ('low','high'):
                source_name = getattr(row,grade+'_image')
                source = (archive.open(source_name) if row.source=='Real Fundus' else
                          (ROOT/'data/external_quality/hrf_same_eye_quality_pairs'/source_name).open('rb'))
                identity = f'F{next(identifiers):03d}'
                target = images/(identity+'.png')
                with source, Image.open(source) as photo:
                    pixels = np.asarray(photo.convert('RGB'))
                    if not target.exists():
                        Image.fromarray(pixels).save(target, compress_level=1)
                    with Image.open(target) as decoded:
                        assert np.array_equal(np.asarray(decoded),pixels) and not decoded.info
                key.append(dict(image_id=identity,source=row.source,pair_id=row.pair_id,reference_grade=grade))
    assert len(key)==len(list(images.glob('*.png')))==156
    pd.DataFrame(key).to_csv(INFO/'coordinator-key.csv',index=False)
    for reader in ('A','B'):
        order = rng.permutation(sorted(r['image_id'] for r in key))
        target = OUT/f'ratings-{reader}.csv'
        if target.exists():  # preserve any annotations already entered
            assert pd.read_csv(target)['image_id'].tolist()==order.tolist()
        else:
            with target.open('x',newline='',encoding='utf-8-sig') as stream:
                writer = csv.DictWriter(stream,fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows({'image_id':identity} for identity in order)


if __name__ == '__main__':
    main()
