"""Recover official identifiers through already-confirmed same-photo evidence."""
from collections import defaultdict
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pandas as pd
from training.data import sha256
from training.disc_quality import join_features,split_guard
from tools.audit_justraigs_disc_20261122 import write_json


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--config',default='configs/disc_quality_20261122/protocol.json')
    args=parser.parse_args();config_path=ROOT/args.config;config=json.loads(config_path.read_text())
    out=ROOT/config['run_dir']/'completion';out.mkdir(parents=True,exist_ok=True)
    parent={}
    def norm(value):return str(value).replace('\\','/').casefold()
    def find(value):
        value=norm(value);parent.setdefault(value,value)
        if parent[value]!=value:parent[value]=find(parent[value])
        return parent[value]
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    inputs=['data/audit/data_expansion_20261113/final_confirmed_edges.csv',
            'data/audit/data_expansion_20261113/local_exact_edges.csv']
    for name in inputs:
        rows=pd.read_csv(ROOT/name,keep_default_na=False)
        for row in rows.to_dict('records'):
            if row['decision'] in ('confirmed_same_photo','exact_file_sha256','exact_decoded_rgb_pixels'):
                union(row['path_a'],row['path_b'])
    full=pd.read_csv(ROOT/config['manifest'],keep_default_na=False)
    for _,group in full.groupby('sha256'):
        paths=[str(ROOT/'data'/p) for p in group.path]
        for path in paths[1:]:union(paths[0],path)
    originals=pd.read_csv(ROOT/'data/external/airogs_candidate_5k/candidate_manifest.csv',keep_default_na=False)
    original_ids=defaultdict(set)
    for row in originals.to_dict('records'):
        original_ids[find(row['path'])].add(Path(row['path'].replace('\\','/')).stem)
    project=full.loc[full.source.eq(config['source']) & full.split.isin(config['roles'])].copy()
    records=[];trusted={};duplicates={}
    for row in project.to_dict('records'):
        ids=original_ids.get(find(ROOT/'data'/row['path']),set())
        if len(ids)==1:
            identity=next(iter(ids))
            source=originals.loc[originals.path.map(lambda p:Path(p.replace('\\','/')).stem).eq(identity)].iloc[0]
            assert sha256(Path(source.path))==source.sha256
            assert sha256(ROOT/'data'/row['path'])==row['sha256']
            trusted[row['sample_id']]=identity
            evidence='confirmed same-photo graph and current file hashes'
        else:
            identity=Path(row['path']).name;evidence='no confirmed official identifier' if not ids else 'multiple official identifiers; isolated'
        records.append(dict(sample_id=row['sample_id'],official_identifier=identity,evidence=evidence,
                            official_identifier_candidates='|'.join(sorted(ids)),path=row['path'],split=row['split'],related_group=row['related_group']))
    mapping=pd.DataFrame(records)
    project['verified_identifier']=project.sample_id.map(mapping.set_index('sample_id').official_identifier)
    labels=pd.read_csv(ROOT/config['labels'],sep=';',keep_default_na=False,dtype=str)
    joined,audit=join_features(project,labels,dict(project_id='verified_identifier',label_id='Eye ID',source='official CSV + previously confirmed image associations'))
    joined=joined.merge(project[['sample_id','label']],on='sample_id',validate='one_to_one')
    # Treat any newly known fellow-eye cross-role association as a failed role
    # audit, rather than declaring unidentified patients independent.
    indexed=labels.set_index('Eye ID');by_official={v:k for k,v in trusted.items()}
    cross=[]
    role_by_sample=project.set_index('sample_id').split.to_dict()
    for sample,identity in trusted.items():
        fellow=indexed.loc[identity,'Fellow Eye ID']
        if fellow in by_official and role_by_sample[sample]!=role_by_sample[by_official[fellow]]:
            cross.append(dict(sample_id=sample,fellow_sample_id=by_official[fellow]))
    assert not cross, cross
    split_guard(joined)
    mapping.to_csv(out/'justraigs_identifier_evidence.csv',index=False)
    joined.to_csv(out/'justraigs_join.csv',index=False)
    audit.update(status='complete',original_direct_join='0 matches; extended only through confirmed same-photo evidence',
                 confirmed_identifier_candidates=len(trusted),cross_role_fellow_eye_links=cross,
                 roles=config['roles'],matched_by_role=joined.loc[joined.match_status.eq('matched')].split.value_counts().to_dict(),
                 input_sha256={p:sha256(ROOT/p) for p in inputs},official_csv_sha256=sha256(ROOT/config['labels']),
                 join_sha256=sha256(out/'justraigs_join.csv'),identifier_evidence_sha256=sha256(out/'justraigs_identifier_evidence.csv'),
                 protected_test_inference=0,protocol_sha256=sha256(config_path))
    write_json(out/'justraigs_audit.json',audit)
    print(json.dumps(audit,indent=2),flush=True)


if __name__=='__main__':main()
