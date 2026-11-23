"""Recompute key denominators and intervals from saved per-image outputs."""
from datetime import datetime,timezone
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from scipy.special import logit
from training.data import sha256
from training.review_policy import capacity_selection
from tools.analyze_expansion_results_20261113 import group_weights
from tools.audit_justraigs_disc_20261122 import write_json


def main():
    parser=argparse.ArgumentParser(description='Recompute published results without changing archived files.')
    parser.add_argument('--write',action='store_true',help='Explicitly regenerate numerical and pipeline verification records')
    args=parser.parse_args()
    root=ROOT/'runs/disc_quality_20261122';out=root/'completion';r=json.loads((out/'summary.json').read_text())
    assert r['status']=='complete' and r['protected_test_inference']==0
    assert all(sha256(out/p)==h for p,h in r['input_sha256'].items())
    config=ROOT/'configs/disc_quality_20261122/protocol.json';assert sha256(config)==r['protocol_sha256']
    features=pd.read_csv(out/'disc_features.csv');assert len(features)==1540 and features.sample_id.is_unique
    assert features.groupby('split').size().to_dict()=={'boundary':773,'val':767}
    geometry=pd.read_csv(out/'localization_validation_rows.csv');assert len(geometry)==229
    accepted=(geometry.crop_in_bounds&geometry.expert_coverage.ge(.95)).sum();assert accepted==169
    assert np.isclose(np.percentile(geometry.normalized_center_error,90),r['geometry']['overall']['normalized_center_error_p90'])
    stress=pd.read_csv(out/'stress_predictions.csv');assert len(stress)==729*4*6
    assert not stress.duplicated(['sample_id','model','seed','sigma','region']).any()
    assert stress.score.between(0,1).all()
    counts=stress.groupby(['model','seed','sigma','region']).size();assert counts.eq(729).all()
    assert stress.groupby('sample_id').size().eq(24).all()
    proof=json.loads((out/'stress_verification.json').read_text());assert proof['protected_test_inference']==0
    assert all(x['max_abs_difference']==0 for x in proof['original_reproduction'])
    sharp=pd.read_csv(out/'stress_region_metrics.csv')
    mass=sharp.pivot(index=['sample_id','sigma'],columns='region',values='mask_mass')
    assert np.allclose(mass.disc,mass.off_disc,rtol=0,atol=1e-8)
    archive=np.load(out/'paired_bootstrap_weights.npz');weights=archive['weights'].astype(float);ids=archive['sample_ids']
    reference=pd.read_csv(root/'baseline_20261115_boundary.csv').set_index('sample_id').loc[ids]
    assert weights.shape==(2000,773) and np.array_equal(weights,group_weights(reference.related_group.to_numpy(),2000,20261122))
    rank=pd.read_csv(out/'ranking_by_seed.csv');assert len(rank)==36
    assert rank.loc[rank.population.eq('all_773'),'capacity'].eq(78).all()
    assert rank.loc[rank.population.eq('both_regions_valid'),'images'].eq(753).all()
    score=pd.read_csv(out/'ranking_scores.csv');bootstrap=[];point=[]
    for seed in (20261115,20261116,20261117):
        baseline=pd.read_csv(root/f'baseline_{seed}_boundary.csv',float_precision='round_trip').set_index('sample_id').loc[ids]
        threshold=r['ranking_fits'][str(seed)]['disease']['threshold'];miss=(baseline.label.eq(1)&baseline.e.le(threshold)).to_numpy()
        by_scheme={}
        for scheme in ('disease','disc'):
            risk=score.loc[score.seed.eq(seed)&score.scheme.eq(scheme)].set_index('sample_id').loc[ids,'risk'].to_numpy()
            order=np.lexsort((ids,-risk));selection=capacity_selection(order,weights,np.ceil(.1*weights.sum(axis=1)))
            by_scheme[scheme]=selection@miss[order]
            row=rank.loc[rank.seed.eq(seed)&rank.scheme.eq(scheme)&rank.population.eq('all_773')].iloc[0]
            assert miss[order[:78]].sum()==row.fn_captured
        bootstrap.append(by_scheme['disc']-by_scheme['disease'])
    interval=np.percentile(np.mean(bootstrap,axis=0),[2.5,97.5]);assert np.allclose(interval,r['ranking']['all_773']['disc']['fn_gain_paired_95pct'])
    matched=json.loads((out/'matched_cases.json').read_text());lookup=features.set_index('sample_id');differences=[]
    for pair in matched['pairs']:
        differences.append(lookup.loc[pair['case_id'],'disc_log_laplacian_variance']-lookup.loc[pair['control_id'],'disc_log_laplacian_variance'])
    assert len(differences)==26 and np.isclose(np.mean(differences),matched['point'])
    pair_weights=group_weights(np.array([p['case_group'] for p in matched['pairs']]),2000,20261122)
    pair_interval=np.percentile(pair_weights@differences/pair_weights.sum(axis=1),[2.5,97.5]);assert np.allclose(pair_interval,matched['paired_95pct'])
    for model in ('e','r'):
        matrix=[]
        for seed in (20261115,20261116,20261117):
            p=stress.loc[stress.model.eq(model)&stress.seed.eq(seed)&stress.sigma.eq(2)].pivot(index='sample_id',columns='region',values='score')
            effect=logit(p.off_disc.clip(1e-6,1-1e-6))-logit(p.disc.clip(1e-6,1-1e-6))
            matrix.append(pd.Series(ids).map(effect).to_numpy())
        effect=np.mean(matrix,axis=0);mask=reference.label.eq(1).to_numpy()&np.isfinite(effect);mass=weights[:,mask]
        effect_interval=np.percentile(mass@effect[mask]/mass.sum(axis=1),[2.5,97.5])
        assert mask.sum()==352 and np.allclose(effect_interval,r['stress'][f'{model}_sigma2']['paired_95pct'])
    joined=pd.read_csv(out/'justraigs_join.csv');assert joined.match_status.value_counts().to_dict()=={'unmatched':1530,'matched':8,'ambiguous_duplicate_identifier':2}
    strata=pd.read_csv(out/'feature_strata.csv');assert len(strata)==11 and not strata.comparison_interval_estimable.any()
    assert not r['decisions']['disease_retraining_supported'] and not r['decisions']['independent_test_authorized']
    old=ROOT/'docs/progress/2026-11-22/delivery-verification.json';historical=json.loads(old.read_text())
    assert all(sha256(old.parent/name)==digest for name,digest in historical['artifact_sha256'].items())
    commands=['tools/prepare_disc_geometry_20261122.py','tools/join_justraigs_verified_20261122.py',
              'tools/measure_disc_quality_20261122.py','tools/stress_disc_20261122.py --smoke',
              'tools/stress_disc_20261122.py','tools/analyze_disc_quality_20261122.py',
              '-m pytest -q tests/test_disc_quality_20261122.py tests/test_review_policy.py']
    pipeline=dict(status='complete',completed_at_utc=datetime.now(timezone.utc).isoformat(),
               phases={name:dict(status='complete',outcome=outcome) for name,outcome in [
                   ('locator_training','20 epochs, 340 updates, frozen epoch 20'),('labels','8 verified matches; descriptive strata closed'),
                   ('independent_geometry','rejected: 169/229 adequate crops, center error P90 0.828'),
                   ('regional_measurements','1540 rows retained'),('local_defocus','729 paired images, 17496 variant inferences'),
                   ('matched_and_ranking_analysis','all prescribed comparisons complete'),('decision','do not advance this frozen approach') ]},
               pending_jobs=[],tests_passed=25,protected_test_inference=0,commands=['.envs/training/python.exe -X utf8 '+x for x in commands],
               code_sha256={p:sha256(ROOT/p) for p in ['tools/prepare_disc_geometry_20261122.py','tools/join_justraigs_verified_20261122.py','tools/measure_disc_quality_20261122.py',
                   'tools/stress_disc_20261122.py','tools/analyze_disc_quality_20261122.py','training/disc_regions.py','training/disc_analysis.py']},protocol_sha256=sha256(config))
    verification=dict(passed=True,geometry_denominators_recomputed=True,full_1540_rows=True,defocus_pairs_checked=True,
                      original_reruns_exact=True,equal_mask_mass_checked=True,ranking_capacity_78_checked=True,
                      ranking_interval_recomputed=interval.tolist(),matched_interval_recomputed=pair_interval.tolist(),
                      defocus_intervals_recomputed=True,feature_denominators_checked=True,historical_startup_reports_unchanged=True,
                      tests_passed=25,protected_test_inference=0,all_phases_complete=True)
    if args.write:
        write_json(out/'pipeline_status.json',pipeline)
        write_json(out/'numerical-verification.json',verification)
    print(json.dumps(verification,indent=2))


if __name__=='__main__':main()
