"""Freeze protocol and audit existing predictions plus conservative label matches."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from training.data import sha256
from training.disc_quality import join_features, split_guard


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf-8')
    temporary.replace(path)


def freeze(path, run_dir='runs/disc_quality_20261122'):
    if path.exists():
        raise FileExistsError('protocol is already frozen; use a new directory for changes')
    if (ROOT/run_dir/'protocol-binding.json').exists():
        raise FileExistsError('run directory already has a frozen protocol; select a new --run-dir')
    manifest = 'data/prepared/expanded_20261113/manifest.csv'
    release = 'data/prepared/expanded_20261113/release.json'
    config = dict(version='disc-quality-v1', frozen_at_utc=datetime.now(timezone.utc).isoformat(),
                  run_dir=run_dir, manifest=manifest, release=release,
                  manifest_sha256=sha256(ROOT/manifest), release_sha256=sha256(ROOT/release),
                  source='airogs-light-v2', roles={'val':767, 'boundary':773}, expected_boundary_positives=380,
                  model_seeds=[20261115,20261116,20261117], analysis_seed=20261122,
                  disease_update=2400, threshold_quantile=.95, threshold_method='higher', positive_rule='p > t',
                  quality='q_eyeq', bootstrap_repeats=2000, bootstrap_percentiles=[2.5,97.5],
                  labels='data/external/justraigs_labels_20261122/JustRAIGS_Train_labels.csv',
                  labels_md5='0d01181f067f57ece1e7e1f07167a78e',
                  label_policy='all RG graders agreeing with final label must agree on each feature; NRG features missing',
                  join_policy='complete normalized source ID; no numeric suffix inference',
                  locator=dict(architecture='efficientnet_b0', source='chaksu_project_train_only',
                               seed=20261122, epochs=20, batch_size=32, microbatch_size=8,
                               learning_rate=1e-4, weight_decay=1e-4, loss='SmoothL1',
                               input_size=320, target='normalized padded cx, cy, log(D/320)',
                               checkpoint='epoch20', reference='official Disc/Majority masks',
                               augmentation='none', amp=False,
                               amendment='AutoMorph exact training roster unavailable; REFUGE Download and REFUGE2018 endpoints returned HTTP 403. Use only already-audited Chaksu rows assigned project train; keep geometry acceptance independent.'),
                  geometry=dict(reference='audited Chaksu official Test', minimum_images=100,
                                minimum_localized_fraction=.9, minimum_coverage_fraction=.9,
                                expert_area_coverage=.95, normalized_center_error_p90_max=.5,
                                crop_side_in_diameters=2, local_measure_size=128, foreground_coverage=.9,
                                control_offsets=[2.25,3], control_angles_degrees=list(range(0,360,45))),
                  stress=dict(sigma_model_pixels=[1,2], primary_sigma=2, radius_in_diameters=1,
                              taper_width_in_diameters=.15, reproduction_images=16, max_original_difference=1e-4,
                              logit_clip=[1e-6,1-1e-6]),
                  ranking=dict(capacity=78, fraction=.1, C=1, fit_role='val', evaluation_role='boundary',
                               primary='disc features minus disease score',
                               schemes=['disease','q','whole','disc','off_disc','q_and_disc'],
                               minimum_mean_additional_misses=2, minimum_ci_lower=0,
                               require_no_seed_loss=True, maximum_mean_false_positive_loss=1),
                  feature_stratum_minimum_groups=20, protected_test_inference=0,
                  disease_retraining_gate='geometric acceptance plus ranking gate or paired real/stress directional intervals')
    write_json(path, config)
    write_json(ROOT/config['run_dir']/'protocol-binding.json', dict(config=path.relative_to(ROOT).as_posix(),
                                                               sha256=sha256(path), frozen_at_utc=config['frozen_at_utc']))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config', default='configs/disc_quality_20261122/protocol.json')
    parser.add_argument('--freeze', action='store_true')
    parser.add_argument('--run-dir', default='runs/disc_quality_20261122', help='Used only when freezing a new protocol')
    args=parser.parse_args()
    config_path=ROOT/args.config
    if args.freeze:
        freeze(config_path,args.run_dir)
    config=json.loads(config_path.read_text(encoding='utf-8'))
    out=ROOT/config['run_dir']
    binding=json.loads((out/'protocol-binding.json').read_text())
    assert binding['sha256']==sha256(config_path)
    assert config['manifest_sha256']==sha256(ROOT/config['manifest'])
    assert config['release_sha256']==sha256(ROOT/config['release'])
    from tools.rehearse_proposal_review_20261116 import data_for_analysis
    from tools.analyze_research_followup_20261121 import load_seed
    val, dev, _=data_for_analysis()
    evidence=[]
    for seed in config['model_seeds']:
        v,d,updates=load_seed(seed,'budget_end',val,dev)
        assert updates=={'e':2400,'r':2400}
        v,d=[frame.loc[frame.source.eq(config['source'])].copy() for frame in (v,d)]
        assert len(v)==767 and len(d)==773 and int(d.label.sum())==380
        v['split'],d['split']='val','boundary'
        split_guard(pd.concat([v,d]))
        thresholds={model:float(np.quantile(v.loc[v.label.eq(0),model],.95,method='higher')) for model in ('e','r')}
        for role, frame in [('val',v),('boundary',d)]:
            frame.to_csv(out/f'baseline_{seed}_{role}.csv',index=False)
        evidence.append(dict(seed=seed,updates=updates,thresholds=thresholds,
                             output_sha256={r:sha256(out/f'baseline_{seed}_{r}.csv') for r in ('val','boundary')}))
    manifest=pd.read_csv(ROOT/config['manifest'],keep_default_na=False)
    project=manifest.loc[manifest.source.eq(config['source']) & manifest.split.isin(config['roles'])].copy()
    project['source_identifier']=project.path
    label_path=ROOT/config['labels']
    if label_path.exists():
        assert hashlib.md5(label_path.read_bytes()).hexdigest()==config['labels_md5']
        labels=pd.read_csv(label_path,sep=';',keep_default_na=False,dtype=str)
        joined,audit=join_features(project,labels,dict(project_id='source_identifier',label_id='Eye ID'))
        audit.update(status='available',csv_sha256=sha256(label_path),csv_md5=config['labels_md5'],
                     columns=list(labels),column_values={c:sorted(labels[c].unique().tolist()) for c in labels if c!='Eye ID' and c!='Fellow Eye ID' and c!='Age'},
                     final_labels=labels['Final Label'].value_counts().to_dict(),
                     mapping_limitation='Local EyePACS-TRAIN-RG/NRG-* names have no verified crosswalk to official TRAINxxxxxx IDs. Numeric tails are not used.')
    else:
        labels=pd.DataFrame(columns=['Eye ID','Final Label'])
        joined,audit=join_features(project,labels,dict(project_id='source_identifier',label_id='Eye ID'))
        audit['status']='unavailable'
    joined.to_csv(out/'justraigs_join.csv',index=False)
    audit.update(protocol_sha256=sha256(config_path),join_sha256=sha256(out/'justraigs_join.csv'),
                 baseline_evidence=evidence,roles=config['roles'],protected_test_inference=0,
                 executed_at_utc=datetime.now(timezone.utc).isoformat(),command=sys.argv)
    write_json(out/'justraigs_audit.json',audit)
    print(json.dumps({k:audit[k] for k in ('status','project_images','match_counts','feature_available','final_labels')},indent=2))


if __name__=='__main__':
    main()
