"""Check app preprocessing against archived disease and whole-quality scores."""
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from PIL import Image
from app.inference import Inference
from training.data import ImageRows
from torchvision import transforms as T
import torch


def main():
    engine=Inference()
    engine.load()
    val=pd.read_csv(ROOT/'runs/disc_quality_20261122/baseline_20261115_val.csv').sort_values('sample_id').head(8)
    records=[]
    dataset=ImageRows(val.to_dict('records'),ROOT/'data',320,'glaucoma')
    transform=T.Compose([T.Resize((320,320)),T.ToTensor(),T.Normalize([.485,.456,.406],[.229,.224,.225])])
    for index,row in enumerate(val.itertuples()):
        with Image.open(ROOT/'data'/row.path) as image:
            rgb=np.asarray(image.convert('RGB'))
        from PIL import ImageOps
        padded=ImageOps.pad(Image.fromarray(rgb),(max(rgb.shape[:2]),)*2,color=0)
        expected,_,_=dataset[index]
        input_difference=float((transform(padded)-expected).abs().max())
        assert input_difference==0
        start=time.perf_counter()
        result=engine.analyze(rgb)
        records.append(dict(sample_id=row.sample_id,disease_abs_difference=abs(result['disease']['score']-row.e),
            input_tensor_abs_difference=input_difference,changed_call=result['disease']['positive']!=(row.e>result['disease']['threshold']),
            cpu_seconds=time.perf_counter()-start,localization=result['quality']['localization']))
    maximum=max(row['disease_abs_difference'] for row in records)
    # CPU convolutions and archived GPU TF32 convolutions differ in rounding.
    # Exact input tensors and unchanged decisions are checked separately.
    assert maximum<1e-3 and not any(row['changed_call'] for row in records),maximum
    key=pd.read_csv(ROOT/'runs/capture_disc_20261130/coordinator-key.csv',dtype={'pair_id':str})
    paired=pd.read_csv(ROOT/'runs/degradation_pilot_20261111/real_pairs_quality.csv',dtype={'pair_id':str})
    q_records=[]
    for row in key.loc[key.source.eq('Real Fundus')].head(4).itertuples():
        with Image.open(ROOT/'data/review/capture-disc-20261130/images'/(row.image_id+'.png')) as image:
            score=engine.score(image.convert('RGB'),'quality')
        reference=paired.loc[paired.source.eq(row.source)&paired.pair_id.eq(row.pair_id),'q_'+row.reference_grade].iat[0]
        q_records.append(dict(image_id=row.image_id,abs_difference=abs(score-reference)))
    q_max=max(row['abs_difference'] for row in q_records)
    assert q_max<1e-3,q_max
    out=dict(status='passed',disease_max_abs_difference=maximum,whole_q_max_abs_difference=q_max,
        input_tensors_exactly_equal=True,changed_disease_calls=0,numerical_comparison='CPU float32 versus archived GPU convolution arithmetic',
        disease_images=records,quality_images=q_records,cpu_mean_seconds=float(np.mean([row['cpu_seconds'] for row in records])),
        device='CPU',timing_includes_locator_quality_and_disease_excludes_cold_load=True,
        data='8 AIROGS validation photographs, 4 Real Fundus replay photographs',protected_disease_test_inference=0)
    (ROOT/'runs/capture_20261201/inference-verification.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
    print(json.dumps(out,indent=2))


if __name__=='__main__':main()
