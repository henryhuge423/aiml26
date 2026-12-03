"""Matched-budget comparison of current-view and observed-history acquisition."""
import json
import math
import os
from pathlib import Path
import sys
import time
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS', '4')
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
import torch
from tools.train_publication_value_20261201 import load_index
from tools.evaluate_publication_acquisition_20261202 import policy_values, paired_difference
from tools.train_multiview_acquisition_20261202 import prepare_inputs, predict_values, RUN, write
from training.multiview_acquisition import HISTORIES, STATES, HISTORY_INDEX, allocate_history, predict_evidence
from training.data import sha256


def measure(probability, labels):
    calls = probability > .5
    return dict(errors=int((calls != labels).sum()), fn=int(((labels == 1) & ~calls).sum()),
        fp=int(((labels == 0) & calls).sum()), brier=float(np.mean((probability-labels)**2)),
        auc=float(roc_auc_score(labels, probability)) if len(np.unique(labels)) == 2 else None)


def main():
    torch.set_num_threads(4)
    started = time.time()
    payload = joblib.load(RUN / 'evidence-fusion.joblib')
    models = {name:joblib.load(RUN/f'values-{name}.joblib') for name in ['memory','single']}
    prior_run = ROOT / 'runs/publication_acquisition_20261201'
    legacy_models = {name:joblib.load(prior_run/f'{name}.joblib') for name in ['detail_tree','task_tree','cofe_only_tree']}
    legacy_models.update({name:joblib.load(prior_run/f'value-{name}.joblib') for name in ['joint','no_quality','no_auxiliary']})
    table = pd.read_csv(prior_run / 'scenario-index-evaluation.csv', keep_default_na=False)
    budgets = [.3, .6, .9, 1.2, 1.8]
    rows, decisions, prediction_rows = [], [], []
    policies = ['legacy_detail', 'legacy_task', 'newest_detail', 'memory_detail', 'mean_detail', 'newest_task', 'memory_task']
    legacy_threshold = json.loads((ROOT/'configs/capture_20261201/app-models.json').read_text())['disease_threshold']
    for (domain, source), group in table.groupby(['domain','source'], sort=True):
        episodes = group.reset_index(drop=True)
        # Loading by the already verified index preserves per-image pairing.
        data = {key: [] for key in ['features','embeddings','scores','quality','clean_score']}
        for cache in episodes.cache:
            with np.load(ROOT/cache) as cached:
                for key in data:
                    data[key].append(cached[key])
        data = {key:np.stack(value).astype(np.float32) for key,value in data.items()}
        inputs = prepare_inputs(data, payload['pca'])
        single_inputs = prepare_inputs(data, payload['pca'], memory=False)
        memory = predict_evidence(payload, inputs)
        single = predict_evidence(payload, single_inputs)
        mean = np.empty_like(single)
        for history, sequence in enumerate(HISTORIES):
            prefix = [HISTORY_INDEX[sequence[:size]] for size in range(len(sequence)+1)]
            mean[:,history] = single[:,prefix].mean(1)
        values = dict(memory=predict_values(models['memory'], inputs, memory),
                      single=predict_values(models['single'], single_inputs, single))
        legacy = policy_values(data, legacy_models)
        values['detail'] = legacy['detail_tree'][:,STATES]
        values['legacy_task'] = legacy['two_step'][:,STATES]
        y = episodes.label.to_numpy()
        for policy in ['legacy_first','new_first']:
            p = data['scores'][:,0] if policy == 'legacy_first' else single[:,0]
            effective = p if policy == 'new_first' else (p > legacy_threshold).astype(float)
            metrics = measure(effective,y)
            if policy == 'legacy_first':
                metrics['brier'] = float(np.mean((p-y)**2))
                metrics['auc'] = float(roc_auc_score(y,p)) if len(np.unique(y)) == 2 else None
            rows.append(dict(domain=domain,source=source,policy=policy,budget=0,images=len(y),retakes=0,touched_images=0,**metrics))
        for budget in budgets:
            capacity = math.ceil(budget*len(y))
            allocations = {name:allocate_history(value,capacity) for name,value in values.items()}
            for policy in policies:
                allocation = 'detail' if policy.endswith('_detail') or policy=='legacy_detail' else 'legacy_task' if policy=='legacy_task' else 'single' if policy=='newest_task' else 'memory'
                history, counts, steps = allocations[allocation]
                ids = np.arange(len(y))
                probability = (data['scores'][ids,STATES[history]] if policy.startswith('legacy') else
                    single[ids,history] if policy.startswith('newest') else
                    mean[ids,history] if policy.startswith('mean') else memory[ids,history])
                effective = (probability > legacy_threshold).astype(float) if policy.startswith('legacy') else probability
                metrics = measure(effective,y)
                if policy.startswith('legacy'):
                    metrics['brier'] = float(np.mean((probability-y)**2))
                    metrics['auc'] = float(roc_auc_score(y,probability)) if len(np.unique(y)) == 2 else None
                rows.append(dict(domain=domain,source=source,policy=policy,budget=budget,images=len(y),
                    retakes=int(counts.sum()),touched_images=int((counts>0).sum()),**metrics))
                if budget == .6:
                    frame = episodes[['sample_id','source','domain','related_group','label']].copy()
                    frame['policy'] = policy
                    frame['probability'] = probability
                    frame['call'] = effective > .5
                    frame['history'] = history
                    frame['retakes'] = counts
                    frame['final_state'] = STATES[history]
                    decisions.append(frame)
        print(f'evaluation {domain} {source}: {len(y)} images', flush=True)
    result = pd.DataFrame(rows)
    result.to_csv(RUN/'source-budget.csv',index=False)
    decisions = pd.concat(decisions,ignore_index=True)
    decisions.to_csv(RUN/'primary-decisions.csv',index=False)
    aggregate = []
    for (domain, policy, budget), group in result.groupby(['domain','policy','budget']):
        item = dict(domain=domain,policy=policy,budget=float(budget))
        for key in ['images','retakes','touched_images','errors','fn','fp']:
            item[key] = int(group[key].sum())
        item['brier'] = float(np.average(group.brier,weights=group.images))
        item['macro_error_rate'] = float(np.mean(group.errors/group.images))
        aggregate.append(item)
    paired = []
    for domain, domain_rows in decisions.groupby('domain'):
        for candidate, control in [('memory_task','newest_task'),('memory_task','memory_detail'),
                                    ('memory_detail','newest_detail'),('memory_detail','mean_detail')]:
            for source in ['ALL', *sorted(domain_rows.source.unique())]:
                selected = domain_rows if source == 'ALL' else domain_rows[domain_rows.source.eq(source)]
                a = selected[selected.policy.eq(candidate)].sort_values('sample_id').reset_index(drop=True)
                b = selected[selected.policy.eq(control)].sort_values('sample_id').reset_index(drop=True)
                assert a.sample_id.tolist() == b.sample_id.tolist()
                assert a.retakes.sum() == b.retakes.sum()
                difference = (a.call != a.label).astype(int).to_numpy()-(b.call != b.label).astype(int).to_numpy()
                paired.append(dict(domain=domain,source=source,candidate=candidate,control=control,images=len(a),
                    errors_delta=int(difference.sum()), **paired_difference(difference,a.related_group.to_numpy(),2000,20261202)))
    write('evaluation-summary.json', dict(status='complete', evaluation_images=int(table.sample_id.nunique()),
        evaluation_sources=int(table.source.nunique()), domains=sorted(table.domain.unique()),
        evaluation='existing 6217-image retrospective cross-source simulator cohort; both domains share original photos; exploratory followup',
        records=aggregate, paired_primary_budget=paired, primary_budget=.6, threshold=.5,
        legacy_threshold=legacy_threshold, budget_rounding='ceil within each source and domain',
        elapsed_seconds=time.time()-started, original_evaluation_used_for_fitting=False,
        artifacts={name:sha256(RUN/name) for name in ['evidence-fusion.joblib','values-memory.joblib','values-single.joblib','primary-decisions.csv']}))
    print(json.dumps(aggregate,indent=2),flush=True)


if __name__ == '__main__':
    main()
