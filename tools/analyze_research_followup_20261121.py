"""Matched-seed research on referral errors and action-specific review priority.

Only model validation and rule-development images are loaded. Review fractions
are capacity experiments, not a frozen test policy. Model fits use validation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
from scipy.special import expit, logit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from tools.analyze_expansion_results_20261113 import group_weights, write_json
from tools.rehearse_proposal_review_20261116 import SOURCES
from tools.rehearse_proposal_review_20261116 import ID, MANIFEST, RELEASE, align, data_for_analysis, margin
from training.data import load_rows, sha256
from training.review_policy import capacity_selection as selection, expected_review_gain, prior_shift_probability

RUN = ROOT / 'runs/research_followup_20261121'
OUT = ROOT / 'docs/progress/2026-11-21'
SEEDS = (20261115, 20261116, 20261117)
AIROGS = SOURCES[0]
PREVALENCE = 3270 / 101442
REPEATS = 2000


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def directory(seed, model):
    if model == 'e':
        return ROOT / f'runs/followup_20261115/seed{seed}/quota65_mixed50'
    if seed == 20261117:
        return ROOT / 'runs/backbone_20261118/resnet50'
    return RUN / f'seed{seed}/resnet50'


def score_seed(seed):
    import torch
    from tools.analyze_matched_backbones_20261118 import checked_checkpoint
    from tools.evaluate_expansion_20261113 import predict
    from training.models import create_model

    torch.set_num_threads(4)
    val, dev, _ = data_for_analysis()
    rows = load_rows(MANIFEST, 'glaucoma', 'boundary', RELEASE)
    run = directory(seed, 'r')
    config = read(run / 'config.json')
    summary = read(run / 'run_summary.json')
    assert summary['budget_completed'] and summary['optimizer_updates'] == 2400
    best = torch.load(run / 'best.pt', map_location='cpu', weights_only=True)
    selected_update = best['state']['optimizer_updates']
    del best
    records = {}
    for update in sorted({2400, selected_update}):
        checkpoint, payload = checked_checkpoint(run, config, update)
        model = create_model('resnet50', ROOT / 'models/checkpoints').to(config['device'])
        model.load_state_dict(payload['model'], strict=True)
        model.eval()
        predictions = pd.DataFrame(predict(model, rows, config, 'original'))
        assert set(predictions['split']) == {'boundary'}
        align(dev, predictions[[*ID, 'prediction']], ID, 'prediction')
        validation_path = checkpoint.with_suffix('.csv')
        validation = pd.read_csv(validation_path, float_precision='round_trip')
        align(val, validation[[*ID, 'prediction']], ID, 'prediction')
        path = RUN / f'seed{seed}' / f'resnet50-update{update}-development.csv'
        path.parent.mkdir(parents=True, exist_ok=True)
        predictions.to_csv(path, index=False)
        records[str(update)] = dict(checkpoint=checkpoint.relative_to(ROOT).as_posix(),
                                   checkpoint_sha256=sha256(checkpoint),
                                   validation_path=validation_path.relative_to(ROOT).as_posix(),
                                   validation_sha256=sha256(validation_path),
                                   development_path=path.relative_to(ROOT).as_posix(),
                                   development_sha256=sha256(path),
                                   validation_selection=read(checkpoint.with_suffix('.json')))
        del model, payload
        torch.cuda.empty_cache()
        print(f'Seed {seed}: ResNet-50 update {update} scored on development only.', flush=True)
    _, resnet = checked_checkpoint(run, config, 2400)
    e_dir = directory(seed, 'e')
    e_config = read(e_dir / 'config.json')
    _, efficientnet = checked_checkpoint(e_dir, e_config, 2400)
    assert {k: v for k, v in config.items() if k not in ('run_dir', 'architecture')} == {
        k: v for k, v in e_config.items() if k not in ('run_dir', 'architecture')}
    exposure_keys = ('sample_draw_counts', 'source_class_draws', 'degradation_family_draws',
                     'source_class_degradation_draws', 'amp_overflows', 'global_step')
    matches = {k: efficientnet['state'][k] == resnet['state'][k] for k in exposure_keys}
    assert all(matches.values()), matches
    write_json(RUN / f'seed{seed}/scoring-verification.json', dict(
        seed=seed, selected_update=selected_update, inference_roles=['val', 'boundary'],
        protected_test_inference=False, manifest_sha256=sha256(MANIFEST),
        release_sha256=sha256(RELEASE), matched_exposure=matches,
        training_summary=summary, checkpoints=records,
        execution_settings=read(run/'execution-settings.json') if (run/'execution-settings.json').exists() else {},
        validation_loader_verification_sha256=sha256(OUT/'validation-loader-verification.json')))


def load_seed(seed, stage, val_reference, dev_reference):
    proof = read(RUN / f'seed{seed}/scoring-verification.json')
    assert not proof['protected_test_inference'] and proof['manifest_sha256'] == sha256(MANIFEST)
    val, dev = val_reference.copy(), dev_reference.copy()
    updates = {}
    for model in ('e', 'r'):
        run = directory(seed, model)
        if model == 'e':
            evaluation = read(run / 'evaluation_summary.json')
            update = 2400 if stage == 'budget_end' else evaluation['selected_update']
            evidence = evaluation['checkpoints'][str(update)]
            path = run / f'development/update_{update:06d}/predictions.csv'
            val_path = run / f'validation_checkpoints/update_{update:06d}.csv'
            assert sha256(path) == evidence['prediction_sha256'] and not evidence['protected_test_inference']
            assert sha256(val_path.with_suffix('.pt')) == evidence['checkpoint_sha256']
        else:
            update = 2400 if stage == 'budget_end' else proof['selected_update']
            evidence = proof['checkpoints'][str(update)]
            path, val_path = (ROOT / evidence[k] for k in ('development_path', 'validation_path'))
            assert sha256(path) == evidence['development_sha256']
            assert sha256(val_path) == evidence['validation_sha256']
            assert sha256(ROOT / evidence['checkpoint']) == evidence['checkpoint_sha256']
        frames = [pd.read_csv(p, float_precision='round_trip') for p in (val_path, path)]
        frames[1] = frames[1].loc[frames[1].condition.eq('original')]
        assert set(frames[1]['split']) == {'boundary'}
        for reference, scores in zip((val, dev), frames):
            reference[model] = align(reference, scores[[*ID, 'prediction']], ID, 'prediction')
            assert reference[model].between(0, 1).all()
        updates[model] = update
    return val, dev, updates


def posterior_fit(val, dev, columns):
    def features(frame):
        return np.column_stack([frame[c].clip(0, 1).to_numpy() if c == 'q_eyeq'
                                else logit(frame[c].clip(1e-6, 1-1e-6).to_numpy()) for c in columns])
    model = make_pipeline(StandardScaler(), LogisticRegression(C=1, max_iter=1000))
    model.fit(features(val), val.label.to_numpy())
    return model.predict_proba(features(dev))[:, 1], model.predict_proba(features(val))[:, 1], dict(
        columns=columns, coefficients=model[-1].coef_[0].tolist(), intercept=float(model[-1].intercept_[0]),
        scaler_mean=model[0].mean_.tolist(), scaler_scale=model[0].scale_.tolist(), C=1)


def observed_counts(y, called, reviewed):
    fn = y & ~called
    fp = ~y & called
    return dict(fn_before=int(fn.sum()), fp_before=int(fp.sum()),
                fn_remaining=int((fn & ~reviewed).sum()), fp_remaining=int((fp & ~reviewed).sum()),
                fn_captured=int((fn & reviewed).sum()), fp_captured=int((fp & reviewed).sum()),
                reviewed=int(reviewed.sum()), reviewed_positives=int((reviewed & y).sum()),
                reviewed_negatives=int((reviewed & ~y).sum()),
                errors_remaining=int(((fn | fp) & ~reviewed).sum()))


def analyze_cohort(val, dev, bootstrap=False):
    y = dev.label.to_numpy() == 1
    e, r = dev.e.to_numpy(), dev.r.to_numpy()
    q = dev.q_eyeq.clip(0, 1).to_numpy()
    threshold = {c: float(np.quantile(val.loc[val.label.eq(0), c], .95, method='higher')) for c in ('e', 'r')}
    e_call, r_call = e > threshold['e'], r > threshold['r']
    u = margin(e, threshold['e'])
    quality = u + 1-q
    fitted, fit_records, val_posterior = {}, {}, {}
    for key, columns in [('e', ['e']), ('er', ['e', 'r']), ('erq', ['e', 'r', 'q_eyeq'])]:
        fitted[key], val_posterior[key], fit_records[key] = posterior_fit(val, dev, columns)
    stack_threshold = float(np.quantile(val_posterior['er'][val.label.eq(0)], .95, method='higher'))
    stack_call = fitted['er'] > stack_threshold
    stacked_u = margin(fitted['er'], stack_threshold)
    k = int(np.ceil(.1 * len(dev)))
    base_order = np.argsort(-quality, kind='stable')
    base_mask = np.zeros(len(dev), bool)
    base_mask[base_order[:k]] = True
    miss = y & ~e_call
    complementary = miss & r_call
    joint_miss = miss & ~r_call
    diagnostics = dict(
        e_misses=int(miss.sum()), r_positive_among_e_misses=int(complementary.sum()),
        both_miss=int(joint_miss.sum()), outside_quality_misses=int((miss & ~base_mask).sum()),
        r_positive_outside_quality_misses=int((complementary & ~base_mask).sum()),
        quality_median_missed=float(np.median(q[miss])), quality_median_correct=float(np.median(q[~miss])),
        low_quality_miss_ranking_auc=float(roc_auc_score(y[~e_call], 1-q[~e_call])),
        second_model_miss_ranking_auc=float(roc_auc_score(y[~e_call], r[~e_call])),
        main_model_miss_ranking_auc=float(roc_auc_score(y[~e_call], e[~e_call])))
    bootstrap_weights = group_weights(dev.related_group.to_numpy(), REPEATS, 20261121) if bootstrap else None
    scenarios = {}
    for name, prevalence in [('observed', None), ('prevalence_3_2pct', PREVALENCE)]:
        if name != 'observed' and not dev.source.eq(AIROGS).all():
            continue
        weights = np.vstack([np.ones(len(y)), bootstrap_weights]) if bootstrap else np.ones((1, len(y)))
        if prevalence is None:
            mass = weights.copy()
            budget = np.ceil(.1 * mass.sum(axis=1))
            scale = mass.sum(axis=1) / 1000
            eta = fitted
        else:
            mass = weights.copy()
            for mask, share in [(y, prevalence), (~y, 1-prevalence)]:
                mass[:, mask] *= share / mass[:, mask].sum(axis=1, keepdims=True)
            budget = .1 * mass.sum(axis=1)
            scale = mass.sum(axis=1) / 1000
            eta = {key: prior_shift_probability(p, float(val.label.mean()), prevalence)
                   for key, p in fitted.items()}
        policy_scores = {
            'e_uncertainty': u,
            'e_quality': quality,
            'r_uncertainty': margin(r, threshold['r']),
            'stack_uncertainty': stacked_u,
            'er_total_error': expected_review_gain(eta['er'], e_call),
            'e_negative_risk': np.where(~e_call, eta['e'], -np.inf),
            'er_negative_risk': np.where(~e_call, eta['er'], -np.inf),
            'erq_negative_risk': np.where(~e_call, eta['erq'], -np.inf),
            'er_expected_gain_cost10': expected_review_gain(eta['er'], e_call,
                sensitivity=.86, specificity=.964, false_negative_cost=10),
        }
        policy_data = {}
        base_selection = selection(base_order, mass, budget)
        negative_budget = base_selection[:, ~e_call[base_order]].sum(axis=1)
        neg = np.flatnonzero(~e_call)
        pos = base_order[e_call[base_order]]
        neg_order = neg[np.argsort(-eta['er'][neg], kind='stable')]
        hybrid = np.zeros_like(mass)
        hybrid[:, neg_order] = selection(neg_order, mass, negative_budget)
        hybrid[:, pos] = selection(pos, mass, budget-negative_budget)
        shortlist_order = neg[np.argsort(-fitted['e'][neg], kind='stable')]
        shortlist = np.zeros_like(mass)
        shortlist[:, shortlist_order] = selection(shortlist_order, mass, 2*budget)
        for key in [*policy_scores, 'er_same_quota', 'er_shortlist_negative_risk']:
            if key == 'er_same_quota':
                taken = hybrid
            elif key == 'er_shortlist_negative_risk':
                taken = np.zeros_like(mass)
                taken[:, neg_order] = selection(neg_order, shortlist, budget)
            else:
                score = policy_scores[key]
                order = np.argsort(-score, kind='stable')
                taken = np.zeros_like(mass)
                taken[:, order] = selection(order, mass, budget)
                if 'negative_risk' in key:
                    assert not np.any(taken[:, e_call])
            assert np.allclose(taken.sum(axis=1), budget)
            called = r_call if key == 'r_uncertainty' else stack_call if key == 'stack_uncertainty' else e_call
            fn = y & ~called
            fp = ~y & called
            remaining_fn = ((mass-taken) @ fn) / scale
            remaining_fp = ((mass-taken) @ fp) / scale
            reviewed_pos = (taken @ y) / scale
            reviewed_neg = (taken @ ~y) / scale
            # Human replacement is a scenario; it applies to every reviewed case.
            final_fn = remaining_fn + .14 * reviewed_pos
            final_fp = remaining_fp + .036 * reviewed_neg
            policy_data[key] = dict(
                remaining_fn_per1000=remaining_fn.tolist(), remaining_fp_per1000=remaining_fp.tolist(),
                expected_final_fn_per1000=final_fn.tolist(), expected_final_fp_per1000=final_fp.tolist(),
                review_positives_per1000=reviewed_pos.tolist(), review_negatives_per1000=reviewed_neg.tolist(),
                fn_captured_per1000=((taken @ fn)/scale).tolist(),
                fp_captured_per1000=((taken @ fp)/scale).tolist())
            if key == 'er_shortlist_negative_risk':
                policy_data[key]['second_model_scored_per1000'] = ((shortlist.sum(axis=1))/scale).tolist()
            if name == 'observed':
                policy_data[key]['photo_counts'] = observed_counts(y, called, taken[0] > .5)
        contrasts = {}
        for left, right in [('r_uncertainty', 'e_uncertainty'), ('er_same_quota', 'e_quality'),
                            ('e_negative_risk', 'e_uncertainty'),
                            ('er_negative_risk', 'e_negative_risk'), ('erq_negative_risk', 'er_negative_risk'),
                            ('er_shortlist_negative_risk', 'e_negative_risk'),
                            ('er_shortlist_negative_risk', 'er_negative_risk'),
                            ('er_total_error', 'e_uncertainty'), ('er_negative_risk', 'e_uncertainty'),
                            ('stack_uncertainty', 'e_uncertainty'),
                            ('stack_uncertainty', 'r_uncertainty')]:
            contrasts[f'{left}_minus_{right}'] = {}
            for metric in ('remaining_fn_per1000', 'remaining_fp_per1000',
                           'expected_final_fn_per1000', 'expected_final_fp_per1000'):
                delta = np.array(policy_data[left][metric])-np.array(policy_data[right][metric])
                contrasts[f'{left}_minus_{right}'][metric] = dict(delta=float(delta[0]),
                    paired_95pct=np.quantile(delta[1:], [.025, .975]).tolist() if bootstrap else None)
        compact = {key: {metric: value[0] if isinstance(value, list) else value
                         for metric, value in values.items()} for key, values in policy_data.items()}
        scenarios[name] = dict(review_fraction=.1, units='per1000_photos', policies=compact, contrasts=contrasts)
        if bootstrap:
            local = RUN / 'bootstrap'
            local.mkdir(exist_ok=True)
            np.savez_compressed(local / f'{CURRENT_SEED}-{name}.npz', **{
                f'{key}__{metric}': np.array(value) for key, values in policy_data.items()
                for metric, value in values.items() if isinstance(value, list)})
    return dict(images=len(dev), positives=int(y.sum()), groups=int(dev.related_group.nunique()),
                validation_images=len(val), threshold=threshold, stack_threshold=stack_threshold,
                auc={key: float(roc_auc_score(y, p)) for key, p in [('e', e), ('r', r), ('stack', fitted['er'])]},
                stack_brier=float(brier_score_loss(y, fitted['er'])), posterior_fits=fit_records,
                diagnostics=diagnostics, scenarios=scenarios)


def main():
    global CURRENT_SEED
    val_reference, dev_reference, reference = data_for_analysis()
    results = {}
    for stage in ('budget_end', 'validation_selected'):
        results[stage] = {}
        for seed in SEEDS:
            CURRENT_SEED = seed
            val, dev, updates = load_seed(seed, stage, val_reference, dev_reference)
            results[stage][str(seed)] = dict(updates=updates, airogs=analyze_cohort(
                val.loc[val.source.eq(AIROGS)], dev.loc[dev.source.eq(AIROGS)], bootstrap=stage == 'budget_end'),
                pooled=analyze_cohort(val, dev))
            print(f'Analyzed {stage}, seed {seed}', flush=True)
    summaries = {}
    for stage, seeds in results.items():
        summaries[stage] = {}
        for cohort in ('airogs', 'pooled'):
            summaries[stage][cohort] = dict(auc={
                model: float(np.mean([seeds[str(seed)][cohort]['auc'][model] for seed in SEEDS]))
                for model in ('e', 'r', 'stack')}, scenarios={})
            for scenario in seeds[str(SEEDS[0])][cohort]['scenarios']:
                example = seeds[str(SEEDS[0])][cohort]['scenarios'][scenario]
                summary = dict(policies={}, contrasts={})
                for policy in example['policies']:
                    metrics = example['policies'][policy]
                    summary['policies'][policy] = {
                        metric: float(np.mean([seeds[str(seed)][cohort]['scenarios'][scenario]['policies'][policy][metric]
                                               for seed in SEEDS])) for metric in metrics if metric != 'photo_counts'}
                for contrast in example['contrasts']:
                    summary['contrasts'][contrast] = {}
                    left, right = contrast.split('_minus_')
                    for metric in example['contrasts'][contrast]:
                        values = [seeds[str(seed)][cohort]['scenarios'][scenario]['contrasts'][contrast][metric]['delta']
                                  for seed in SEEDS]
                        record = dict(mean=float(np.mean(values)), per_seed=values)
                        if stage == 'budget_end' and cohort == 'airogs':
                            samples = []
                            for seed in SEEDS:
                                with np.load(RUN / f'bootstrap/{seed}-{scenario}.npz') as b:
                                    samples.append(b[f'{left}__{metric}'][1:]-b[f'{right}__{metric}'][1:])
                            record['paired_95pct_fixed_seeds'] = np.quantile(np.mean(samples, axis=0), [.025, .975]).tolist()
                        summary['contrasts'][contrast][metric] = record
                summaries[stage][cohort]['scenarios'][scenario] = summary
    proofs = {str(seed): read(RUN / f'seed{seed}/scoring-verification.json') for seed in SEEDS}
    write_json(OUT / 'research-results.json', dict(
        stage='exploratory_development', protected_test_inference=False,
        seeds=list(SEEDS), bootstrap_repeats=REPEATS, bootstrap_seed=20261121,
        bootstrap_interval_interpretation='linked-image-group sampling; three trained seeds fixed; fitted policies fixed',
        policy_fit_role='model validation; no rule development labels used for fitting',
        capacity='ceil(10% N), fixed score ordering; weighted scenario exact 10% mass',
        human_scenario=dict(sensitivity=.86, specificity=.964, case_independent=True, action='replace reviewed calls'),
        prior_shift_assumption='class-conditional score distributions retained, only disease prevalence changed',
        reference_input_sha256=reference['input_sha256'], analysis_sha256=sha256(Path(__file__)),
        review_policy_sha256=sha256(ROOT/'training/review_policy.py'),
        provenance=proofs, by_stage=results, summary=summaries))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--score-seed', type=int, choices=SEEDS)
    parser.add_argument('--analyze-seed', type=int, choices=SEEDS)
    args = parser.parse_args()
    if args.score_seed:
        score_seed(args.score_seed)
    elif args.analyze_seed:
        CURRENT_SEED = args.analyze_seed
        val_reference, dev_reference, _ = data_for_analysis()
        partial = {}
        for stage in ('budget_end', 'validation_selected'):
            val, dev, updates = load_seed(CURRENT_SEED, stage, val_reference, dev_reference)
            partial[stage] = dict(updates=updates, airogs=analyze_cohort(
                val.loc[val.source.eq(AIROGS)], dev.loc[dev.source.eq(AIROGS)], bootstrap=stage=='budget_end'))
        write_json(RUN/f'partial-seed{CURRENT_SEED}.json', partial)
        print(json.dumps(partial['budget_end']['airogs']['scenarios']['observed']['policies'],indent=2))
    else:
        main()
