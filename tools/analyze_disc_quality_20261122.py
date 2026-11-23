"""Complete matched, defocus, feature, and equal-capacity development comparisons."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from scipy.special import logit
from sklearn.metrics import average_precision_score
from training.data import sha256
from training.disc_analysis import rank_errors,stable_order,analyze_matched_cases,feature_stratum_estimable,METRICS
from training.disc_quality import FEATURES
from training.review_policy import capacity_selection
from tools.analyze_expansion_results_20261113 import group_weights
from tools.analyze_research_followup_20261121 import load_seed
from tools.rehearse_proposal_review_20261116 import data_for_analysis
from tools.audit_justraigs_disc_20261122 import write_json


def clean(value):
    if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [clean(v) for v in value]
    if isinstance(value,np.generic):value=value.item()
    if isinstance(value,float) and not np.isfinite(value):return None
    return value


def weighted_effect(values,weights):
    valid=np.isfinite(values);mass=weights[:,valid].sum(axis=1)
    estimates=np.divide(weights[:,valid]@values[valid],mass,out=np.full(len(weights),np.nan),where=mass>0)
    return dict(images=int(valid.sum()),mean=float(np.mean(values[valid])) if valid.any() else None,
                paired_95pct=np.nanpercentile(estimates,[2.5,97.5]).tolist() if valid.any() else None),estimates


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--config',default='configs/disc_quality_20261122/protocol.json')
    args=parser.parse_args();protocol=ROOT/args.config;config=json.loads(protocol.read_text());root=ROOT/config['run_dir'];out=root/'completion'
    verification=json.loads((out/'stress_verification.json').read_text());assert verification['status']=='complete'
    features=pd.read_csv(out/'disc_features.csv');assert len(features)==1540 and features.sample_id.is_unique
    assert sha256(out/'disc_features.csv')==verification['feature_sha256']
    feature_columns=['sample_id','related_group','split']+[f'{region}_{metric}' for region in ('whole','disc','off_disc') for metric in METRICS]
    feature_table=features[feature_columns]
    baselines={}
    for seed in config['model_seeds']:
        baselines[seed]={r:pd.read_csv(root/f'baseline_{seed}_{r}.csv',float_precision='round_trip').sort_values('sample_id').reset_index(drop=True) for r in ('val','boundary')}
    dev=baselines[config['model_seeds'][0]]['boundary'];ids=dev.sample_id.to_numpy();n=len(dev);assert n==773
    weights=group_weights(dev.related_group.to_numpy(),2000,20261122)
    np.savez_compressed(out/'paired_bootstrap_weights.npz',sample_ids=ids.astype(str),weights=weights.astype(np.int16))
    key_path=root/'../research_followup_20261121/disc_visibility_review/analysis-key-do-not-show-readers.csv'
    key=pd.read_csv(key_path,keep_default_na=False)
    matched=analyze_matched_cases(key,features.loc[features.split.eq('boundary')])
    lookup=features.set_index('sample_id')
    matched['explanatory_pair_differences']={}
    for metric in ('disc_mean_luminance','disc_green_contrast_std','diameter_model_px','off_disc_log_laplacian_variance'):
        differences=[]
        for pair in matched['pairs']:
            a,b=lookup.loc[pair['case_id'],metric],lookup.loc[pair['control_id'],metric]
            if np.isfinite(a) and np.isfinite(b):differences.append(float(a-b))
        matched['explanatory_pair_differences'][metric]=dict(pairs=len(differences),mean_difference=float(np.mean(differences)) if differences else None)
    matched['sample_ranges']={}
    for role in ('shared_miss','quality_matched_positive','negative_control'):
        values=lookup.loc[key.loc[key.study_role.eq(role),'sample_id']]
        matched['sample_ranges'][role]={metric:dict(median=float(values[metric].median()),minimum=float(values[metric].min()),maximum=float(values[metric].max()))
                                       for metric in ('disc_log_laplacian_variance','diameter_model_px','off_disc_log_laplacian_variance')}
    write_json(out/'matched_cases.json',clean(matched))
    # Recover the pre-existing shared-miss definition from validation-selected
    # archive predictions, independently of the fixed-budget main analyses.
    val_reference,dev_reference,_=data_for_analysis();shared=[]
    for seed in config['model_seeds']:
        val_selected,dev_selected,_=load_seed(seed,'validation_selected',val_reference,dev_reference)
        a=val_selected.loc[val_selected.source.eq(config['source'])]
        b=dev_selected.loc[dev_selected.source.eq(config['source'])].set_index('sample_id').loc[ids]
        thresholds={model:float(np.quantile(a.loc[a.label.eq(0),model],.95,method='higher')) for model in ('e','r')}
        shared.append((b.e.to_numpy()<=thresholds['e'])&(b.r.to_numpy()<=thresholds['r'])&(b.label.to_numpy()==1))
    dev['shared_miss']=np.sum(shared,axis=0)>=2
    merged=dev.merge(features,on=['sample_id','related_group','split','path','sha256'],validate='one_to_one',suffixes=('','_feature'))
    real_groups={}
    for name,mask in [('shared_miss',dev.shared_miss),('other_referable',dev.label.eq(1)&~dev.shared_miss),('all_referable',dev.label.eq(1))]:
        subset=merged.loc[mask]
        real_groups[name]=dict(images=len(subset),localization_failures=int(subset.localization_status.ne('ok').sum()),
                             disc_measurement_missing=int(subset.disc_log_laplacian_variance.isna().sum()),
                             median_disc_sharpness=float(subset.disc_log_laplacian_variance.median()),median_q=float(subset.q_eyeq.median()))
    stress=pd.read_csv(out/'stress_predictions.csv');assert sha256(out/'stress_predictions.csv')==verification['predictions_sha256']
    stress_effects={};effect_by_photo={}
    for model in ('e','r'):
        for sigma in (1,2):
            matrix=[]
            for seed in config['model_seeds']:
                subset=stress.loc[stress.model.eq(model)&stress.seed.eq(seed)&stress.sigma.eq(sigma)]
                pivot=subset.pivot(index='sample_id',columns='region',values='score')
                assert pivot.notna().all().all()
                delta=logit(pivot.off_disc.clip(1e-6,1-1e-6))-logit(pivot.disc.clip(1e-6,1-1e-6))
                matrix.append(dev.sample_id.map(delta).to_numpy())
            matrix=np.column_stack(matrix);mean=matrix.mean(axis=1);effect_by_photo[(model,sigma)]=mean
            result,_=weighted_effect(np.where(dev.label.eq(1),mean,np.nan),weights)
            transitions=[]
            for seed in config['model_seeds']:
                subset=stress.loc[stress.model.eq(model)&stress.seed.eq(seed)&stress.sigma.eq(sigma)]
                for region in ('disc','off_disc'):
                    selected=subset.loc[subset.region.eq(region)]
                    positive=selected.label.eq(1);negative=selected.label.eq(0);original_called=selected.original_score>selected.threshold
                    transitions.append(dict(seed=seed,region=region,original_positive_referable=int((positive&original_called).sum()),
                                      positive_to_negative=int((positive&original_called&~selected.called_positive).sum()),
                                      negative_reference=int(negative.sum()),false_positives=int((negative&selected.called_positive).sum()),
                                      original_false_positives=int((negative&original_called).sum())))
            result.update(per_seed_mean=[float(np.nanmean(matrix[dev.label.eq(1),i])) for i in range(3)],transitions=transitions)
            stress_effects[f'{model}_sigma{sigma}']=result
    sharpness=pd.read_csv(out/'stress_region_metrics.csv');sharpness_effects={}
    for sigma in (1,2):
        pivot=sharpness.loc[sharpness.sigma.eq(sigma)].pivot(index='sample_id',columns='region',values='sharpness_drop')
        difference=dev.sample_id.map(pivot.disc-pivot.off_disc).to_numpy()
        result,_=weighted_effect(np.where(dev.label.eq(1),difference,np.nan),weights)
        sharpness_effects[f'sigma{sigma}']=result
    joined=pd.read_csv(out/'justraigs_join.csv').drop(columns=['label'])
    linked=dev.merge(joined,on=['sample_id','related_group','split'],validate='one_to_one')
    strata=[]
    for feature in ('rim_abnormality',*FEATURES):
        available=linked.match_status.eq('matched')&linked.label.eq(1)
        entry=dict(feature=feature,primary=feature=='rim_abnormality',matched_referable=int(available.sum()),missing=int((available&linked[feature].isna()).sum()))
        for state in (0,1):
            mask=available&linked[feature].eq(state)
            values=effect_by_photo[('e',2)][mask.to_numpy()]
            entry.update({f'state{state}_images':int(mask.sum()),f'state{state}_groups':linked.loc[mask,'related_group'].nunique(),
                          f'state{state}_shared_miss_fraction':float(linked.loc[mask,'shared_miss'].mean()),
                          f'state{state}_stress_images':int(np.isfinite(values).sum()),f'state{state}_stress_mean':float(np.nanmean(values)) if np.isfinite(values).any() else np.nan})
        entry['comparison_interval_estimable']=feature_stratum_estimable(entry['state1_groups'],entry['state0_groups'])
        entry['shared_miss_difference']=entry['state1_shared_miss_fraction']-entry['state0_shared_miss_fraction']
        entry['stress_difference']=entry['state1_stress_mean']-entry['state0_stress_mean']
        entry['shared_miss_interval']=None;entry['stress_interval']=None
        if entry['comparison_interval_estimable']:
            means=[]
            for state in (0,1):
                mask=(available&linked[feature].eq(state)).to_numpy();mass=weights[:,mask]
                means.append(mass@linked.loc[mask,'shared_miss'].to_numpy()/mass.sum(axis=1))
            entry['shared_miss_interval']=np.percentile(means[1]-means[0],[2.5,97.5]).tolist()
            effect=effect_by_photo[('e',2)];means=[];counts=[]
            for state in (0,1):
                mask=(available&linked[feature].eq(state)).to_numpy()&np.isfinite(effect)
                counts.append(linked.loc[mask,'related_group'].nunique());mass=weights[:,mask]
                means.append(np.divide(mass@effect[mask],mass.sum(axis=1),out=np.full(len(weights),np.nan),where=mass.sum(axis=1)>0))
            if feature_stratum_estimable(*counts):entry['stress_interval']=np.nanpercentile(means[1]-means[0],[2.5,97.5]).tolist()
        entry['reason']='fewer than 20 association groups in one or both strata; descriptive' if not entry['comparison_interval_estimable'] else 'estimable'
        strata.append(entry)
    pd.DataFrame(strata).to_csv(out/'feature_strata.csv',index=False)
    # Main and complete-region sensitivity analyses retain the same fitted
    # validation transforms and risk models; only the evaluation population changes.
    both=merged.region_status.eq('ok').to_numpy();rank_rows=[];bootstrap_captures={};fits={};score_records=[]
    for seed in config['model_seeds']:
        val,development=[baselines[seed][r] for r in ('val','boundary')]
        scores,fit=rank_errors(val,development,feature_table,seed);fits[str(seed)]=fit
        threshold=fit['disease']['threshold'];y=development.label.to_numpy()==1;called=development.e.to_numpy()>threshold
        fn=y&~called;fp=~y&called;error=fn|fp
        for scheme,risk in scores.items():
            if risk is None:continue
            score_records.extend(dict(sample_id=identity,seed=seed,scheme=scheme,risk=float(value)) for identity,value in zip(ids,risk))
            for population,mask in [('all_773',np.ones(n,bool)),('both_regions_valid',both)]:
                selected_ids=np.flatnonzero(mask);order=selected_ids[stable_order(risk[mask],ids[mask])]
                mass=weights.copy();mass[:,~mask]=0
                capacity=np.ceil(.1*mass.sum(axis=1));chosen=capacity_selection(order,mass,capacity)
                point_capacity=int(np.ceil(.1*mask.sum()));point_order=order[:point_capacity]
                record=dict(seed=seed,scheme=scheme,population=population,images=int(mask.sum()),capacity=point_capacity,
                            fn_captured=int(fn[point_order].sum()),fp_captured=int(fp[point_order].sum()),errors_captured=int(error[point_order].sum()),
                            average_precision=float(average_precision_score(error[mask],risk[mask])),threshold=threshold)
                rank_rows.append(record)
                bootstrap_captures[(population,scheme,seed)]=np.column_stack([chosen@fn[order],chosen@fp[order]])
                assert np.allclose(chosen.sum(axis=1),capacity)
    pd.DataFrame(rank_rows).to_csv(out/'ranking_by_seed.csv',index=False);pd.DataFrame(score_records).to_csv(out/'ranking_scores.csv',index=False)
    ranking={}
    table=pd.DataFrame(rank_rows)
    for population in table.population.unique():
        ranking[population]={}
        for scheme in table.scheme.unique():
            rows=table.loc[table.population.eq(population)&table.scheme.eq(scheme)]
            if len(rows)!=3:continue
            delta=np.mean([bootstrap_captures[(population,scheme,s)]-bootstrap_captures[(population,'disease',s)] for s in config['model_seeds']],axis=0)
            base=table.loc[table.population.eq(population)&table.scheme.eq('disease')].set_index('seed')
            result=dict(mean_fn_captured=float(rows.fn_captured.mean()),mean_fp_captured=float(rows.fp_captured.mean()),
                        mean_errors_captured=float(rows.errors_captured.mean()),mean_average_precision=float(rows.average_precision.mean()),
                        fn_gain_vs_disease=float(rows.fn_captured.mean()-base.fn_captured.mean()),fp_gain_vs_disease=float(rows.fp_captured.mean()-base.fp_captured.mean()),
                        fn_gain_paired_95pct=np.percentile(delta[:,0],[2.5,97.5]).tolist(),fp_gain_paired_95pct=np.percentile(delta[:,1],[2.5,97.5]).tolist(),
                        per_seed_fn_gain=(rows.set_index('seed').fn_captured-base.fn_captured).to_dict())
            ranking[population][scheme]=result
        if 'disc' in ranking[population]:
            for comparator in ('whole','off_disc'):
                delta=np.mean([bootstrap_captures[(population,'disc',s)]-bootstrap_captures[(population,comparator,s)] for s in config['model_seeds']],axis=0)
                ranking[population]['disc'][f'fn_gain_vs_{comparator}']=ranking[population]['disc']['mean_fn_captured']-ranking[population][comparator]['mean_fn_captured']
                ranking[population]['disc'][f'fn_gain_vs_{comparator}_paired_95pct']=np.percentile(delta[:,0],[2.5,97.5]).tolist()
        if 'q_and_disc' in ranking[population]:
            delta=np.mean([bootstrap_captures[(population,'q_and_disc',s)]-bootstrap_captures[(population,'q',s)] for s in config['model_seeds']],axis=0)
            ranking[population]['q_and_disc']['fn_gain_vs_q']=ranking[population]['q_and_disc']['mean_fn_captured']-ranking[population]['q']['mean_fn_captured']
            ranking[population]['q_and_disc']['fn_gain_vs_q_paired_95pct']=np.percentile(delta[:,0],[2.5,97.5]).tolist()
    primary=ranking['all_773']['disc']
    ranking_gate=primary['fn_gain_vs_disease']>=2 and primary['fn_gain_paired_95pct'][0]>0 and min(primary['per_seed_fn_gain'].values())>=0 and primary['fp_gain_vs_disease']>=-1
    geometry=json.loads((out/'localization_validation.json').read_text())
    mechanism_gate=matched['paired_95pct'] is not None and matched['paired_95pct'][1]<0 and stress_effects['e_sigma2']['paired_95pct'][0]>0
    matched_status=linked.match_status.eq('matched')&linked.label.eq(1)
    matching_scope={}
    for name,mask in [('matched_referable',matched_status),('unmatched_referable',linked.label.eq(1)&~matched_status)]:
        matching_scope[name]=dict(images=int(mask.sum()),median_q=float(linked.loc[mask,'q_eyeq'].median()),shared_miss_fraction=float(linked.loc[mask,'shared_miss'].mean()))
    missing=merged.loc[merged.region_status.ne('ok')]
    summary=dict(status='complete',study_role='retrospective development',geometry=geometry,
                 matched_cases=matched,real_image_groups=real_groups,stress=stress_effects,sharpness_drop_difference=sharpness_effects,
                 stress_eligible_images=verification['eligible_images'],stress_population_images=773,
                 stress_eligible_positive=int(stress.loc[stress.model.eq('e')&stress.seed.eq(20261115)&stress.sigma.eq(2)&stress.region.eq('disc'),'label'].sum()),
                 feature_matching_scope=matching_scope,feature_strata_intervals_estimable=int(pd.DataFrame(strata).comparison_interval_estimable.sum()),
                 ranking=ranking,ranking_fits=fits,missing_regions=dict(images=len(missing),positives=int(missing.label.sum()),shared_misses=int(missing.shared_miss.sum())),
                 decisions=dict(geometry_passed=geometry['accepted'],ranking_gate_passed=ranking_gate,mechanism_gate_passed=mechanism_gate,
                                independent_test_authorized=bool(geometry['accepted'] and ranking_gate),
                                disease_retraining_supported=bool(geometry['accepted'] and (ranking_gate or mechanism_gate)),
                                conclusion='Do not advance this frozen locator to independent disease testing or crop/resolution retraining' if not geometry['accepted'] else 'Apply frozen benefit gates'),
                 bootstrap=dict(repeats=2000,seed=20261122,percentiles=[2.5,97.5],unit='related_group',fixed_three_seeds=True,fixed_validation_fits=True,
                                shared_weights_sha256=sha256(out/'paired_bootstrap_weights.npz')),
                 input_sha256={p:sha256(out/p) for p in ['disc_features.csv','stress_predictions.csv','stress_region_metrics.csv','justraigs_join.csv','localization_validation.json']},
                 protocol_sha256=sha256(protocol),protected_test_inference=0)
    write_json(out/'summary.json',clean(summary))
    print(json.dumps(clean(dict(decisions=summary['decisions'],main_ranking=primary,matched=matched['point'],stress=stress_effects['e_sigma2'],strata_estimable=summary['feature_strata_intervals_estimable'])),indent=2))


if __name__=='__main__':main()
