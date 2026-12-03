"""Build a new acquisition cohort while retaining historical training paths."""
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pandas as pd
from training.data import sha256


class Union:
    def __init__(self):self.parents={}
    def find(self,x):
        if x not in self.parents:self.parents[x]=x
        while self.parents[x]!=x:
            self.parents[x]=self.parents[self.parents[x]];x=self.parents[x]
        return x
    def join(self,a,b):
        a,b=self.find(a),self.find(b)
        if a!=b:self.parents[max(a,b)]=min(a,b)


def key(path):return os.path.normcase(os.path.abspath(str(path)))


def main():
    config=json.loads((ROOT/'configs/publication_acquisition_20261201/protocol.json').read_text())
    out=ROOT/'data/prepared/publication_acquisition_20261201';out.mkdir(parents=True,exist_ok=True)
    prior=pd.read_csv(ROOT/'data/prepared/expanded_20261113/manifest.csv',keep_default_na=False)
    union=Union()
    for row in prior.itertuples():
        photo=key(ROOT/'data'/row.path)
        union.join(photo,'group:'+row.related_group)
        union.join(photo,'sha:'+row.sha256)
        if row.original_sha256:union.join(photo,'sha:'+row.original_sha256)
        if row.original_path:
            original=Path(row.original_path)
            union.join(photo,key(original if original.is_absolute() else ROOT/'data'/original))
    audits=ROOT/'data/audit/data_expansion_20261113'
    for name in ['local_confirmed_edges.csv','final_exact_edges.csv','final_confirmed_edges.csv']:
        path=audits/name
        if not path.exists():continue
        with path.open(encoding='utf-8-sig',newline='') as stream:
            for edge in csv.DictReader(stream):
                if 'path_a' in edge and 'path_b' in edge:union.join(key(edge['path_a']),key(edge['path_b']))
    with (audits/'combined_features.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            row=json.loads(line);union.join(key(row['path']),'sha:'+row['sha256'])
    quality_train=pd.read_csv(ROOT/'runs/pixel_quality_20261201/manifest.csv',keep_default_na=False)
    quality_train=quality_train[quality_train.role.eq('train')]
    for row in quality_train.itertuples():
        union.join(key(row.image_path),'sha:'+row.image_sha256)
        union.join(key(row.image_path),'quality-patient:'+str(row.group))
    seen={union.find(key(ROOT/'data'/row.path)) for row in prior[prior['split'].isin(['train','val'])].itertuples()}
    seen.update(union.find(key(row.image_path)) for row in quality_train.itertuples())
    rows=[]
    for row in prior.itertuples():
        role='policy_train' if row.split=='val' and row.source in config['training_sources'] else 'evaluation' if row.split in ['test','external_acrima','external_hygd'] and row.source!='chaksu' else None
        if role is None:continue
        group=union.find(key(ROOT/'data'/row.path))
        if role=='evaluation' and group in seen:continue
        rows.append(dict(sample_id=row.sample_id,path=row.path,sha256=row.sha256,source=row.source,label=int(row.label),
            related_group='publication:'+hashlib.sha256(group.encode()).hexdigest()[:24],role=role,
            original_split=row.split,official_split=row.official_split,patient_id=row.patient_id,
            target_definition=row.target_definition,original_group=row.related_group))
    extras=[];excluded=[];hashes=set();extra_groups=set()
    with (audits/'combined_features.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            row=json.loads(line)
            if row['source'] not in ['rim_one_dl','g1020_partial']:continue
            path=Path(row['path']);group=union.find(key(path))
            reason='confirmed_photo_group_used_for_training_or_policy_fitting' if group in seen else 'duplicate_payload' if row['sha256'] in hashes else 'confirmed_duplicate_photo_in_same_extra_source' if (row['source'],group) in extra_groups else None
            if reason:excluded.append(dict(path=str(path),source=row['source'],reason=reason));continue
            hashes.add(row['sha256'])
            extra_groups.add((row['source'],group))
            extras.append(dict(sample_id='extra:'+row['sha256'][:24],path=path.relative_to(ROOT/'data').as_posix(),sha256=row['sha256'],
                source='rim_one_dl' if row['source']=='rim_one_dl' else 'glaucoma_third_party_mirror',label=int(row['label']),
                related_group='publication:'+hashlib.sha256(group.encode()).hexdigest()[:24],role='evaluation',
                original_split='external',official_split=row.get('official_split',''),patient_id=row.get('patient_id',''),
                target_definition='publisher_glaucoma_diagnosis' if row['source']=='rim_one_dl' else 'mirror_binary_glaucoma_label',original_group=''))
    table=pd.DataFrame(rows+extras).sort_values(['role','source','sample_id']).reset_index(drop=True)
    assert table.sample_id.is_unique
    assert table.groupby('related_group').role.nunique().max()==1
    table.to_csv(out/'manifest.csv',index=False)
    pd.DataFrame(excluded).to_csv(out/'excluded-confirmed-overlap.csv',index=False)
    counts=table.groupby(['role','source','label']).size().unstack(fill_value=0)
    summary=dict(images=len(table),role_counts=table.role.value_counts().to_dict(),counts=[dict(role=role,source=source,negative=int(row.get(0,0)),positive=int(row.get(1,0))) for (role,source),row in counts.iterrows()],
        excluded_extra_images=len(excluded),known_group_overlap=0,manifest_sha256=sha256(out/'manifest.csv'),
        original_manifest_sha256=sha256(ROOT/'data/prepared/expanded_20261113/manifest.csv'),
        extra_data='RIM unique originals and explicitly identified third-party glaucoma mirror; original author split retained',
        date='2026-12-01')
    (out/'cohort-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    run=ROOT/config['run_dir'];run.mkdir(parents=True,exist_ok=True)
    (run/'cohort-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(counts.to_string());print(json.dumps(dict(images=len(table),role_counts=summary['role_counts'],excluded=len(excluded)),indent=2))


if __name__=='__main__':main()
