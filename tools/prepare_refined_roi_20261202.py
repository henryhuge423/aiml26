"""Test tighter anatomical requests and full-field fallback without altering base crops."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pandas as pd
from PIL import Image
from training.native_roi import matched_antialiased_crops
from training.disc_regions import square

OUT=ROOT/'data/prepared/native_roi_refined_20261202'
RUN=ROOT/'runs/native_roi_20261202/refined'


def prepare(row):
    fallback=str(row['locator_fallback']).lower()=='true'
    old=json.loads(row['box_320'])
    center=((old[0]+old[2])/2,(old[1]+old[3])/2)
    box=(0,0,320,320) if fallback else square(center,max(8,round(1.25*row['disc_diameter_320'])))
    with Image.open(ROOT/row['actual_source_path']) as im:high,low,_,physical=matched_antialiased_crops(im,box)
    directory=OUT/'crops'/row['sha256'][:2]
    directory.mkdir(parents=True,exist_ok=True)
    native=directory/(row['sha256']+'-native.png')
    lowpath=directory/(row['sha256']+'-low.png')
    high.save(native,compress_level=1)
    low.save(lowpath,compress_level=1)
    return dict(sha256=row['sha256'],box_320=json.dumps(box),native_box=json.dumps(physical),
        crop_side_native=(box[2]-box[0])*max(row['original_width'],row['original_height'])/320,
        native_path=native.relative_to(ROOT).as_posix(),low_path=lowpath.relative_to(ROOT).as_posix(),
        native_bytes=native.stat().st_size,low_bytes=lowpath.stat().st_size)


def main():
    RUN.mkdir(parents=True,exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    table=pd.read_csv(ROOT/'data/prepared/native_roi_20261202/manifest.csv',keep_default_na=False,low_memory=False)
    unique=table.drop_duplicates('sha256').to_dict('records')
    records=[]
    started=time.time()
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i,value in enumerate(pool.map(prepare,unique),1):
            records.append(value)
            if i%256==0 or i==len(unique):
                state=dict(stage='preparing',completed=i,total=len(unique),elapsed_seconds=time.time()-started)
                (RUN/'preparation-status.json').write_text(json.dumps(state),encoding='utf-8')
                print(json.dumps(state),flush=True)
    updates=pd.DataFrame(records).set_index('sha256')
    for key in updates:table[key]=table.sha256.map(updates[key])
    table['mapping_version']=3
    table.to_csv(OUT/'manifest.csv',index=False)
    summary=dict(status='complete',photos=len(unique),records=len(table),
        crop='1.25 predicted disc diameters; full-field fallback retains all available anatomy',
        resampling='antialiased PIL bilinear resize with matching fractional physical extents',
        rationale='Increase delivered native disc sampling to about 256 pixels; preserve already-cropped inputs and localization failures',
        base='data/prepared/native_roi_20261202/manifest.csv',elapsed_seconds=time.time()-started)
    (RUN/'preparation-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':main()
