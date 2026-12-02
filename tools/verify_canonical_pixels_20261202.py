"""Verify every free-packet full-field case and representative local crops."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
import PIL
from PIL import Image,features
from training.native_roi import matched_antialiased_crops,_resize_extent


def check(row):
    box=json.loads(row['box_320'])
    with Image.open(ROOT/row['actual_source_path']) as original:
        high,low,preview,physical=matched_antialiased_crops(original,box)
    with Image.open(ROOT/row['global_path']) as image:actual=image.convert('RGB')
    np.testing.assert_array_equal(np.asarray(preview),np.asarray(actual))
    direct_low=_resize_extent(actual,box,320)
    np.testing.assert_array_equal(np.asarray(low),np.asarray(direct_low))
    if box==[0,0,320,320]:np.testing.assert_array_equal(np.asarray(high),np.asarray(low))
    np.testing.assert_allclose(physical,json.loads(row['native_box']),atol=1e-8)
    return row['sha256']


def main():
    run=ROOT/'runs/native_roi_20261202/canonical'
    binding=json.loads((run/'cache-summary.json').read_text())
    rows=pd.read_csv(ROOT/binding['manifest_path'],keep_default_na=False,low_memory=False).drop_duplicates('sha256')
    equivalent=rows.box_320.map(json.loads).map(lambda b:b==[0,0,320,320])
    chosen=pd.concat([rows[equivalent],rows.groupby('source').head(2)]).drop_duplicates('sha256')
    with ThreadPoolExecutor(max_workers=4) as pool:checked=list(pool.map(check,chosen.to_dict('records')))
    summary=dict(status='passed',photos_checked=len(checked),all_equivalent_photos=int(equivalent.sum()),
        all_free_packet_inputs_verified=True,global_preview_exact=True,low_from_received_global_exact=True,
        pillow=PIL.__version__,jpeg=features.version('jpg'),turbo=features.version('libjpeg_turbo'))
    (run/'pixel-verification.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
