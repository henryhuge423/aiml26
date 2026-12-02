"""Generate a report example using the exact serving image decoder and received thumbnail."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from PIL import Image
from training.native_roi import matched_antialiased_crops,_resize_extent

RUN=ROOT/'runs/native_roi_20261202/canonical_conditioned'
OUT=ROOT/'docs/progress/2026-12-02/native-resolution-request'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    binding=json.loads((RUN/'request-training-summary.json').read_text())
    manifest=pd.read_csv(ROOT/binding['manifest_path'],keep_default_na=False,low_memory=False)
    d=pd.read_csv(RUN/'request-decisions.csv')
    d=d[d.scope.eq('publication_evaluation')&d.fraction.eq(1)]
    p=d.pivot(index='actual_source_sha256',columns='policy',values='prediction')
    y=d.drop_duplicates('actual_source_sha256').set_index('actual_source_sha256').label.reindex(p.index)
    corrected=((p.low_same_cases>.5)!=y)&((p.native_task_value>.5)==y)
    candidates=manifest[manifest.actual_source_sha256.isin(p.index[corrected])&~manifest.locator_fallback.astype(bool)]
    candidates=candidates[~candidates.source.eq('glaucoma_third_party_mirror')]
    candidates=candidates.sort_values('disc_diameter_native',ascending=False)
    row=candidates.iloc[0]
    box=json.loads(row.box_320)
    with Image.open(ROOT/row.actual_source_path) as photo:high,low,preview,_=matched_antialiased_crops(photo,box)
    with Image.open(ROOT/row.global_path) as photo:received=photo.convert('RGB')
    np.testing.assert_array_equal(np.asarray(received),np.asarray(preview))
    np.testing.assert_array_equal(np.asarray(_resize_extent(received,box,320)),np.asarray(low))
    received.save(OUT/'example-global.png');low.save(OUT/'example-low.png');high.save(OUT/'example-native.png')
    info=dict(sample_id=row.sample_id,source=row.source,label=int(row.label),original_width=int(row.original_width),
        original_height=int(row.original_height),disc_native=float(row.disc_diameter_native),disc_thumbnail=float(row.disc_diameter_320),
        native_prediction=float(p.loc[row.actual_source_sha256,'native_task_value']),low_prediction=float(p.loc[row.actual_source_sha256,'low_same_cases']))
    (OUT/'figure-example.json').write_text(json.dumps(info,indent=2),encoding='utf-8')


if __name__=='__main__':main()
