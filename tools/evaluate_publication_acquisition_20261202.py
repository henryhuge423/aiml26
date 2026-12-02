"""Compare acquisition policies at equal capture counts in the frozen replay cohort."""

import json
import math
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.train_publication_value_20261201 import CFG, RUN, design, neural_prediction
from training.acquisition_value import planning_values
from training.data import sha256
from training.task_capture import allocate, outcome


TREES = ('detail_tree', 'task_tree', 'cofe_only_tree')
NETWORKS = ('joint', 'no_quality', 'no_auxiliary')
CONFIG_DIR = ROOT / 'configs/publication_acquisition_20261201'


def paired_difference(difference, groups, draws, seed):
    """Bootstrap the image-weighted paired error rate by association group."""
    _, group_index = np.unique(groups, return_inverse=True)
    sizes = np.bincount(group_index)
    totals = np.bincount(group_index, weights=difference)
    rng = np.random.default_rng(seed)
    estimates = []
    for start in range(0, draws, 128):
        sampled = rng.integers(len(sizes), size=(min(128, draws - start), len(sizes)))
        estimates.extend(totals[sampled].sum(axis=1) / sizes[sampled].sum(axis=1))
    return dict(groups=len(sizes), error_rate_delta=float(np.mean(difference)),
                interval_95=np.quantile(estimates, [.025, .975]).tolist())


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n',
                    encoding='utf-8')


def checked_index(role, manifest, domains):
    path = RUN / f'scenario-index-{role}.csv'
    episodes = pd.read_csv(path, keep_default_na=False)
    expected = manifest.loc[manifest.role.eq(role), episodes.columns.intersection(manifest.columns)]
    columns = expected.columns.tolist()
    for _, domain_rows in episodes.groupby('domain'):
        pd.testing.assert_frame_equal(
            domain_rows[columns].sort_values('sample_id').reset_index(drop=True),
            expected.sort_values('sample_id').reset_index(drop=True))
    if set(episodes.domain) != set(domains):
        raise ValueError(f'Unexpected domains in {path}')
    return episodes


def read_states(episodes):
    data = {key: [] for key in ('features', 'embeddings', 'scores', 'quality', 'clean_score')}
    for cache in episodes.cache:
        with np.load(ROOT / cache) as stored:
            for key in data:
                data[key].append(stored[key])
    return {key: np.stack(rows).astype(np.float32) for key, rows in data.items()}


def policy_values(data, models):
    values = {}
    for name in TREES:
        payload = models[name]
        features = data['features'] if name == 'detail_tree' else design(data, payload['pca'])
        features = features.reshape(-1, features.shape[-1])
        predictions = [np.column_stack([head.predict(features) for head in heads])
                       for heads in payload['models']]
        values[name] = np.mean(predictions, axis=0).reshape(-1, 8, 3)
    for name in NETWORKS:
        immediate, continuation = neural_prediction(models[name], data)
        values['two_step' if name == 'joint' else name] = planning_values(immediate, continuation)
        if name == 'joint':
            values['joint_one_step'] = immediate
    return values


def source_replay(episodes, data, values, threshold, primary_budget):
    labels = episodes.label.to_numpy()
    scores, quality = data['scores'], data['quality']
    images = len(labels)
    rows = []
    decisions = episodes[['domain', 'source', 'sample_id', 'related_group', 'label']].copy()
    decisions['first_score'] = scores[:, 0]
    decisions['first_detail'] = quality[:, 0]

    def record(policy, budget, states, counts):
        rows.append(dict(policy=policy, budget_per_image=budget, images=images,
                         positive=int(labels.sum()), captures=int(counts.sum()),
                         images_adjusted=int(np.count_nonzero(counts)),
                         **outcome(scores, labels, quality, states, threshold)))

    record('first_capture', 0, np.zeros(images, dtype=int), np.zeros(images, dtype=int))
    for name, action_values in values.items():
        for budget in CFG['budgets_per_image']:
            captures = math.ceil(budget * images)
            states, counts, _ = allocate(action_values, captures, sequential=True)
            if counts.sum() != captures:
                raise ValueError('Unequal capture allocation')
            record(name, budget, states, counts)
            if budget == primary_budget:
                decisions[f'{name}_state'] = states
                decisions[f'{name}_count'] = counts
                decisions[f'{name}_score'] = scores[np.arange(images), states]
                decisions[f'{name}_detail'] = quality[np.arange(images), states]
    return rows, decisions


def main():
    torch.set_num_threads(4)
    plan_file = CONFIG_DIR / 'evaluation-20261202.json'
    plan = json.loads(plan_file.read_text())
    cache = json.loads((RUN / 'cache-binding.json').read_text())
    cache_status = json.loads((RUN / 'cache-status.json').read_text())
    training = json.loads((RUN / 'training-summary.json').read_text())
    manifest_file = ROOT / CFG['manifest']
    manifest = pd.read_csv(manifest_file, keep_default_na=False)
    if cache['limited_smoke'] is not None or cache_status['stage'] != 'complete' or training['smoke']:
        raise ValueError('Full cache and full training are required')
    if (cache['protocol_sha256'] != sha256(CONFIG_DIR / 'protocol.json')
            or cache['manifest_sha256'] != sha256(manifest_file)
            or cache['quality_sha256'] != training['quality_model_sha256']
            or manifest.groupby('related_group').role.nunique().max() != 1):
        raise ValueError('Cohort or model binding does not match')
    for relpath, expected in (cache['implementation_sha256'] | training['implementation_sha256']).items():
        if sha256(ROOT / relpath) != expected:
            raise ValueError(f'Implementation changed after cache or training: {relpath}')
    train_episodes = checked_index('policy_train', manifest, CFG['training_domains'])
    evaluation = checked_index('evaluation', manifest, CFG['evaluation_domains'])
    if len(train_episodes) + len(evaluation) != cache_status['episodes']:
        raise ValueError('Cache episode count does not match both indexes')
    if training['training_episodes'] != train_episodes.domain.isin(training['training_domains']).sum():
        raise ValueError('Training did not use all declared partial-improvement episodes')

    models = {}
    threshold = training['disease_threshold']
    for name in (*TREES, *NETWORKS):
        path = RUN / (f'{name}.joblib' if name in TREES else f'value-{name}.joblib')
        if sha256(path) != training['artifacts'][name]:
            raise ValueError(f'Model file changed: {path}')
        models[name] = joblib.load(path)
        if models[name]['threshold'] != threshold:
            raise ValueError(f'Threshold mismatch: {path}')

    app = json.loads((ROOT / CFG['disease_checkpoint']).read_text())
    if app['disease_threshold'] != threshold or app['artifacts']['disease']['sha256'] != cache['disease_sha256']:
        raise ValueError('Disease manifest no longer matches the cache')
    primary_budget = CFG['primary_budget_per_image']
    write_json(RUN / 'evaluation-binding.json',
               dict(plan=plan, plan_sha256=sha256(plan_file), threshold=threshold,
                    budget_per_image=primary_budget, manifest_sha256=cache['manifest_sha256'],
                    cache_binding_sha256=sha256(RUN / 'cache-binding.json'),
                    training_sha256=sha256(RUN / 'training-summary.json'),
                    scenario_index_sha256=sha256(RUN / 'scenario-index-evaluation.csv'),
                    evaluator_sha256=sha256(Path(__file__)), models=training['artifacts']))

    all_rows = []
    all_decisions = []
    for (domain, source), episodes in evaluation.groupby(['domain', 'source'], sort=True):
        data = read_states(episodes)
        rows, decisions = source_replay(episodes, data, policy_values(data, models), threshold, primary_budget)
        all_rows.extend(dict(domain=domain, source=source, **row) for row in rows)
        all_decisions.append(decisions)
        print(f'{domain} / {source}: {len(episodes)} images', flush=True)
    metrics = pd.DataFrame(all_rows)
    decisions = pd.concat(all_decisions, ignore_index=True)
    summary_rows = []
    comparisons = []
    for keys, part in metrics.groupby(['domain', 'policy', 'budget_per_image']):
        domain, policy, budget = keys
        summary_rows.append(dict(domain=domain, policy=policy, budget_per_image=budget,
                                 **{key: int(part[key].sum()) for key in
                                    ('images', 'positive', 'captures', 'images_adjusted', 'fn', 'fp', 'errors')},
                                 brier=float(np.average(part.brier, weights=part.images)),
                                 mean_detail=float(np.average(part.mean_detail, weights=part.images)),
                                 macro_error_rate=float((part.errors / part.images).mean())))

    def compare(domain, source, part):
        labels = part.label.to_numpy()
        for pair in (plan['primary_comparison'], plan['secondary_comparison']):
            candidate, control = pair
            candidate_error = (part[f'{candidate}_score'].to_numpy() > threshold) != labels
            control_error = (part[f'{control}_score'].to_numpy() > threshold) != labels
            diff = candidate_error.astype(int) - control_error
            comparisons.append(dict(domain=domain, source=source, candidate=candidate, control=control,
                                    images=len(diff), errors_delta=int(diff.sum()),
                                    **paired_difference(diff, part.related_group, plan['bootstrap_draws'],
                                                        plan['bootstrap_seed'])))

    for domain, part in decisions.groupby('domain'):
        compare(domain, 'pooled', part)
        for source, source_part in part.groupby('source'):
            compare(domain, source, source_part)
    metrics.to_csv(RUN / 'source-budget.csv', index=False)
    decisions.to_csv(RUN / 'primary-decisions.csv', index=False)
    write_json(RUN / 'evaluation-summary.json',
               dict(images=len(evaluation) // len(CFG['evaluation_domains']),
                    episodes=len(evaluation), sources=evaluation.source.nunique(),
                    budget_per_image=primary_budget, pooled_metrics=summary_rows,
                    paired_comparisons=comparisons))


if __name__ == '__main__':
    main()
