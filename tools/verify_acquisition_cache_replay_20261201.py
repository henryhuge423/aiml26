"""Check unchanged author-state endpoints after computation optimizations."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from PIL import Image,ImageOps
from training.fundus_acquisition import FundusAcquisitionSimulator


def main():
    table=pd.read_csv(ROOT/'data/prepared/publication_acquisition_20261201/manifest.csv').set_index('sample_id')
    simulator=FundusAcquisitionSimulator();count=0
    for path in list((ROOT/'runs/publication_acquisition_20261201/cache/policy_train').rglob('*.npz'))[:12]:
        sample=path.parent.name.replace('_',':',1);row=table.loc[sample]
        with Image.open(ROOT/'data'/row.path) as image:
            image=image.convert('RGB')
            rgb=np.asarray(ImageOps.pad(image,(max(image.size),)*2,color=0).resize((320,320),Image.Resampling.BILINEAR))
        with np.load(path) as cache:
            parameters=json.loads(str(cache['parameters']))
            replay=simulator.states(rgb,parameters,path.stem)
            assert np.array_equal(replay[[0,7]],cache['views']),str(path)
        count+=1
    print(json.dumps(dict(status='passed',cached_episodes=count,endpoint_pixels_identical=True)))


if __name__=='__main__':main()
