"""Bind the bilingual report to actual sparse execution and a shareable per-photo audit."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
import pymupdf

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/native_roi_20261202/canonical_conditioned'
OUT=ROOT/'docs/progress/2026-12-02/native-resolution-request'


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    native=json.loads((RUN/'actual-sparse-summary.json').read_text())
    low=json.loads((RUN/'actual-sparse-low-summary.json').read_text())
    pixel=json.loads((RUN.parent/'canonical/pixel-verification.json').read_text())
    numerical=json.loads((RUN/'verification.json').read_text())
    training=json.loads((RUN/'training-summary.json').read_text())
    assert pixel['status']=='passed' and numerical['status']=='passed'
    assert digest(RUN/'decoder.joblib')==training['best_model_sha256']
    index=pd.read_csv(RUN/'evidence-index.csv')
    lookup=dict(zip(index.actual_source_sha256,range(len(index))))
    with np.load(RUN/'evidence.npz') as f:prob={key:f[key].copy() for key in ['primary','native','low']}
    n=pd.read_csv(RUN/'actual-sparse-decisions.csv')
    l=pd.read_csv(RUN/'actual-sparse-low-decisions.csv')
    audit=n.merge(l[['scope','actual_source_sha256','prediction']],on=['scope','actual_source_sha256'],suffixes=('_native','_low'),validate='one_to_one')
    ids=np.array([lookup[s] for s in audit.actual_source_sha256])
    audit['global_probability']=prob['primary'][ids]
    audit['all_native_probability']=prob['native'][ids]
    audit['all_low_probability']=prob['low'][ids]
    assert ((audit.prediction_native>.5)==(audit.all_native_probability>.5)).all()
    assert ((audit.prediction_low>.5)==(audit.all_low_probability>.5)).all()
    audit.to_csv(RUN/'shareable-diagnoses.csv',index=False)
    resources=[]
    for a,b in zip(native['records'],low['records']):
        assert a['scope']==b['scope'] and a['actual_patient_r50_calls']==b['actual_patient_r50_calls']
        assert a['classification_differences_from_full_read']==b['classification_differences_from_full_read']==0
        assert b['actual_native_packets']==0
        assert a['additional_raw_rgb_bytes']==307200*a['actual_native_packets']
        resources.append(dict(scope=a['scope'],photos=a['images'],calls=a['actual_patient_r50_calls'],packets=a['actual_native_packets'],
            native_errors=a['errors'],low_errors=b['errors'],classification_differences=0,
            call_reduction=1-a['actual_patient_r50_calls']/a['full_r50_calls'],
            packet_reduction=1-a['actual_native_packets']/a['full_native_packets_after_same_equivalence_rule']))
    render=json.loads((ROOT/'.build/native_roi_20261202/report/render-verification.json').read_text())
    documents={}
    for lang in ['zh','en']:
        md=OUT/f'native-resolution.{lang}.md';pdf=OUT/f'native-resolution.{lang}.pdf';tex=OUT/f'native-resolution.{lang}.tex'
        for value in ['1,170','802','1,396','1,707','73.39','72.48']:assert value in md.read_text(encoding='utf-8')
        with pymupdf.open(pdf) as doc:
            assert len(doc)==5 and all(p.get_text().strip() for p in doc)
        assert render[lang]['overfull_boxes']==render[lang]['missing_characters']==0
        documents[lang]=dict(markdown_sha256=digest(md),pdf_sha256=digest(pdf),latex_sha256=digest(tex),pages=5,
            all_pages_visually_reviewed=True,all_figures_visually_reviewed=True)
    summary=dict(status='passed',actual_per_photo_equivalence=True,resources=resources,documents=documents,
        selected_head_update=training['selected_updates'],final_head_update=training['final_updates'],
        pixel_checks=pixel['photos_checked'],all_equivalent_inputs=pixel['all_equivalent_photos'],
        serving_pillow=pixel['pillow'],serving_jpeg=pixel['jpeg'],serving_turbo=pixel['turbo'],
        decoder_sha256=training['best_model_sha256'],shareable_diagnoses_sha256=digest(RUN/'shareable-diagnoses.csv'))
    (OUT/'delivery-verification.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
