"""Package real model outputs and image previews into a portable static website."""
import json
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from PIL import Image,ImageOps
from app.inference import Inference


def main():
    engine=Inference(ROOT/'configs/active_capture_20261201/app-models.json')
    key=pd.read_csv(ROOT/'runs/capture_disc_20261130/coordinator-key.csv',dtype={'pair_id':str})
    static=ROOT/'app/static'
    assets=static/'demo-assets';assets.mkdir(exist_ok=True)
    cases=[]
    for source,pair_id in [('Real Fundus','00002'),('Real Fundus','00001'),('HRF same-eye','11')]:
        group=key.loc[key.source.eq(source)&key.pair_id.eq(pair_id)]
        if len(group)!=2:
            if source=='Real Fundus':
                ids=sorted(key.loc[key.source.eq(source),'pair_id'].unique())
                group=key.loc[key.source.eq(source)&key.pair_id.eq(ids[1])];pair_id=ids[1]
            else:raise ValueError('Demo pair unavailable')
        entry=dict(source=source,pair_id=pair_id,title=f'{source} · {pair_id}')
        for grade,name in [('low','first'),('high','second')]:
            identity=group.loc[group.reference_grade.eq(grade),'image_id'].iat[0]
            with Image.open(ROOT/'data/review/capture-disc-20261130/images'/(identity+'.png')) as image:
                image=image.convert('RGB');rgb=np.asarray(image)
                result=engine.analyze(rgb)
                preview=ImageOps.pad(image,(max(image.size),)*2,color=0).resize((640,640),Image.Resampling.LANCZOS)
                filename=f'{len(cases)}-{name}.jpg';preview.save(assets/filename,quality=90)
                box=result['active_quality'].get('disc_box')
                side=max(image.size);left=(side-image.width)//2;top=(side-image.height)//2
                result['preview_box']=[(box[0]+left)/side,(box[1]+top)/side,(box[2]+left)/side,(box[3]+top)/side] if box else None
                result['image']='demo-assets/'+filename
                entry[name]=result
        cases.append(entry)
    training=json.loads((ROOT/'runs/active_capture_20261201/training-summary.json').read_text())
    budget=json.loads((ROOT/'runs/active_capture_20261201/equal-budget-summary.json').read_text())
    match=next(row for row in budget['records'] if row['fraction']==.6 and row['method']=='learned_gain')
    payload=dict(cases=cases,summary=dict(validation_scenarios=training['validation_scenarios'],
        matched_retakes=match['retakes'],matched_advantage=budget['learned_minus_defect']['0.6']['mean']),
        provenance='real same-eye paired photographs; outputs computed from frozen local models',
        expert_confirmation_required=False)
    js='window.EYE_SENTINEL_DEMO = '+json.dumps(payload,ensure_ascii=False,allow_nan=False)+';\n'
    (static/'demo-data.js').write_text(js,encoding='utf-8')
    site=ROOT/'site';site.mkdir(exist_ok=True)
    landing=(static/'landing.html').read_text(encoding='utf-8').replace('href="/capture"','href="http://127.0.0.1:8000/capture"')
    (site/'index.html').write_text(landing,encoding='utf-8')
    for name in ('website.css','website.js','locale.js','locale.css','demo-data.js'):shutil.copyfile(static/name,site/name)
    shutil.copytree(assets,site/'demo-assets',dirs_exist_ok=True)
    (ROOT/'runs/active_capture_20261201/website-data.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Portable website: '+str(site/'index.html'))


if __name__=='__main__':main()
