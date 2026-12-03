"""Record source roles and focused literature context for the new acquisition experiment."""
import json
from pathlib import Path
import urllib.parse
import urllib.request
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT/'runs/multiview_acquisition_20261202'


def main():
    disease = pd.read_csv(ROOT/'data/prepared/expanded_20261113/manifest.csv',keep_default_na=False)
    policy = pd.read_csv(ROOT/'data/prepared/publication_acquisition_20261201/manifest.csv',keep_default_na=False)
    rows = []
    for source,group in disease.groupby('source'):
        counts = group['split'].value_counts().to_dict()
        rows.append(dict(source=source,train=counts.get('train',0),validation=counts.get('val',0),
            development=counts.get('boundary',0),original_test=counts.get('test',0)+counts.get('external_acrima',0)+counts.get('external_hygd',0),
            acquisition_train=int((policy.source.eq(source)&policy.role.eq('policy_train')).sum()),
            acquisition_evaluation=int((policy.source.eq(source)&policy.role.eq('evaluation')).sum()),
            label_definitions='; '.join(sorted(group.target_definition.unique()))))
    for source in sorted(set(policy.source)-set(disease.source)):
        rows.append(dict(source=source,train=0,validation=0,development=0,original_test=0,
            acquisition_train=0,acquisition_evaluation=int((policy.source.eq(source)&policy.role.eq('evaluation')).sum()),
            label_definitions='; '.join(sorted(policy[policy.source.eq(source)].target_definition.unique()))))
    pd.DataFrame(rows).to_csv(RUN/'dataset-roles.csv',index=False)
    supplementary = [
        dict(dataset='FIQS',role='historical image-quality model training; human quality scores',raw_images=2246),
        dict(dataset='EyeQ',role='historical quality-model training; raw archive includes train and test',raw_images=28792),
        dict(dataset='FunPiQ',role='frozen pixel-quality features used by new fusion model',annotated_images=100),
        dict(dataset='Chaksu disc contours',role='frozen segmentation locator; auxiliary new disease training and separate original disease test',locator_train_images=414,locator_selection_images=103,geometry_evaluation_images=229),
        dict(dataset='Real Fundus',role='existing 60-pair quality ranking calibration; provides real-image direction of quality change',pairs=60),
        dict(dataset='HRF quality pairs',role='existing cross-source quality ranking replay',pairs=18),
        dict(dataset='JustRAIGS',role='available structural feature annotations for matched images; no new disease labels assigned',reliably_matched_images=8)
    ]
    supplementary.extend([
        dict(dataset='GFID / Harvard copy',role='same files as official KEH; used under official KEH labels and source identity',alias_of='keh'),
        dict(dataset='AIROGS original 5000-image candidate pool',role='original-domain pool; 163 RG audited previously; unique retained RG photographs enter airogs_original_rg',raw_images=5000,retained_training_rg=3)
    ])
    (RUN/'supplementary-data-roles.json').write_text(json.dumps(supplementary,indent=2),encoding='utf-8')
    queries = ['TITLE_ABS:("fundus" AND "quality" AND "feedback")',
               'TITLE_ABS:("glaucoma" AND "multi-view")',
               'TITLE_ABS:("dynamic feature acquisition" OR "active feature acquisition")']
    literature = []
    if (RUN/'literature-context.json').exists():
        print('Dataset roles updated; existing focused literature record retained.')
        return
    for query in queries:
        url = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urllib.parse.urlencode(dict(query=query,format='json',pageSize=6))
        try:
            with urllib.request.urlopen(url,timeout=25) as response:
                value = json.load(response)
            entries = [{key:item.get(key) for key in ['title','authorString','pubYear','journalTitle','doi','id','source']}
                       for item in value['resultList']['result']]
            literature.append(dict(query=query,hit_count=value['hitCount'],results=entries))
        except Exception as error:
            literature.append(dict(query=query,error=str(error)))
    (RUN/'literature-context.json').write_text(json.dumps(literature,indent=2,ensure_ascii=False),encoding='utf-8')
    print(pd.DataFrame(rows)[['source','train','validation','acquisition_train','acquisition_evaluation']].to_string(index=False))
    print(json.dumps(literature,ensure_ascii=True,indent=2))


if __name__=='__main__':
    main()
