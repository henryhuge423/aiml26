"""Train all-source diagnostic evidence and acquisition policies with observed memory."""
import argparse
import json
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
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupShuffleSplit, GroupKFold
import torch
from training.data import sha256
from training.multiview_acquisition import (EvidenceFusionNet, observed_design, auxiliary_design,
    predict_evidence, marginal_targets, CHILDREN, HISTORIES, forget_memory)
from tools.train_publication_value_20261201 import load_index, subset

RUN = ROOT / 'runs/multiview_acquisition_20261202'
SEEDS = [20261202, 20261203, 20261204]


def write(name, value):
    (RUN / name).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


def load_auxiliary():
    rows = pd.read_csv(RUN / 'auxiliary-training-manifest.csv', keep_default_na=False)
    chunks = sorted((RUN / 'auxiliary-cache').glob('chunk-*.npz'))
    arrays = {key: [] for key in ['embeddings', 'scores', 'sample_id']}
    for chunk in chunks:
        with np.load(chunk) as values:
            for key in arrays:
                arrays[key].append(values[key])
    data = {key: np.concatenate(value) for key, value in arrays.items()}
    assert np.array_equal(data.pop('sample_id'), rows.sample_id.to_numpy())
    return rows, data


def prepare_inputs(data, pca, memory=True):
    embedding = pca.transform(data['embeddings'].reshape(-1, 1280)).reshape(len(data['scores']), 8, -1)
    return observed_design(embedding, data['scores'], data['features'][:, :, 56:], memory)


def weights(rows):
    counts = rows.groupby(['source', 'label']).size().to_dict()
    w = np.array([1/np.sqrt(counts[(row.source, row.label)]) for row in rows.itertuples()])
    return w/w.sum()


def validation_metrics(scores, rows):
    y = rows.label.to_numpy()
    brier, aucs = [], []
    for _, group in rows.groupby('source'):
        ids = group.index.to_numpy()
        brier.append(float(np.mean((scores[ids] - y[ids, None])**2)))
        if len(np.unique(y[ids])) == 2:
            aucs.append(roc_auc_score(np.repeat(y[ids], scores.shape[1]), scores[ids].ravel()))
    return dict(macro_brier=float(np.mean(brier)), macro_auc=float(np.mean(aucs)))


def fit_evidence(inputs, rows, auxiliary, aux_rows, seed, updates, normalization, validation=None):
    torch.manual_seed(seed)
    mean, scale = normalization
    x = torch.from_numpy(((inputs - mean)/scale).reshape(-1, inputs.shape[-1]).astype(np.float32))
    current_only = torch.from_numpy(((forget_memory(inputs)-mean)/scale).reshape(-1,inputs.shape[-1]).astype(np.float32))
    y = torch.from_numpy(np.repeat(rows.label.to_numpy(), inputs.shape[1]).astype(np.float32))
    ax = torch.from_numpy(((auxiliary-mean)/scale).astype(np.float32))
    ay = torch.from_numpy(aux_rows.label.to_numpy().astype(np.float32))
    policy_weights = np.repeat(weights(rows)/inputs.shape[1], inputs.shape[1])
    aux_weights = weights(aux_rows)
    net = EvidenceFusionNet(inputs.shape[-1])
    optimizer = torch.optim.AdamW(net.parameters(), lr=4e-4, weight_decay=1e-3)
    rng = np.random.default_rng(seed)
    best, chosen, curve, best_state = np.inf, updates, [], None
    for update in range(1, updates+1):
        ids = rng.choice(len(x), 192, p=policy_weights)
        aids = rng.choice(len(ax), 192, p=aux_weights)
        net.train()
        observed = x[ids].clone()
        drop = rng.random(len(ids)) < .3
        observed[drop] = current_only[ids[drop]]
        loss = torch.nn.functional.binary_cross_entropy_with_logits(net(observed), y[ids])
        loss += .5*torch.nn.functional.binary_cross_entropy_with_logits(net(ax[aids]), ay[aids])
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 5)
        optimizer.step()
        if update % 200 == 0 or update == updates:
            state = {k: v.detach().clone() for k, v in net.state_dict().items()}
            entry = dict(update=update, loss=float(loss.item()))
            if validation is not None:
                vx, vrows = validation
                metrics = validation_metrics(predict_evidence(dict(mean=mean, scale=scale, states=[state]), vx), vrows)
                entry.update(metrics)
                if metrics['macro_brier'] < best:
                    best, chosen, best_state = metrics['macro_brier'], update, state
            else:
                best_state = state
            curve.append(entry)
            print(f'evidence seed={seed} '+json.dumps(entry), flush=True)
    return dict(state=best_state, selected_updates=chosen, curve=curve)


def value_inputs(inputs, probability):
    return np.concatenate([inputs, probability[..., None], np.abs(probability-.5)[..., None]], axis=-1)


def fit_values(inputs, probability, labels, rows):
    target = marginal_targets(probability, labels)
    x = value_inputs(inputs, probability)
    weights_ = np.repeat(weights(rows), len(HISTORIES))
    models = []
    for action in range(3):
        allowed = np.broadcast_to(CHILDREN[:, action] >= 0, target.shape[:2]).ravel()
        head = HistGradientBoostingRegressor(max_iter=200, max_leaf_nodes=21,
            min_samples_leaf=40, l2_regularization=8, early_stopping=False, random_state=SEEDS[0]+action)
        head.fit(x.reshape(-1, x.shape[-1])[allowed], target[:, :, action].ravel()[allowed],
                 sample_weight=weights_[allowed]*len(weights_))
        models.append(head)
    return models


def predict_values(models, inputs, probability):
    x = value_inputs(inputs, probability)
    return np.column_stack([head.predict(x.reshape(-1, x.shape[-1])) for head in models]).reshape(*x.shape[:2], 3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--updates', type=int, default=1600)
    args = parser.parse_args()
    torch.set_num_threads(4)
    started = time.time()
    RUN.mkdir(parents=True, exist_ok=True)
    aux_rows, auxiliary_data = load_auxiliary()
    table, data = load_index(ROOT / 'runs/publication_acquisition_20261201/scenario-index-policy_train.csv')
    ids = np.flatnonzero(table.domain.isin(['cofe_partial', 'arcnet_partial']))
    table = table.iloc[ids].reset_index(drop=True)
    data = subset(data, ids)
    evaluation = pd.read_csv(ROOT / 'data/prepared/publication_acquisition_20261201/manifest.csv', keep_default_na=False)
    evaluation = evaluation[evaluation.role.eq('evaluation')]
    assert set(aux_rows.sample_id).isdisjoint(evaluation.sample_id)
    assert set(table.related_group).isdisjoint(evaluation.related_group)
    assert set(aux_rows.related_group).isdisjoint(evaluation.original_group)
    pca = PCA(n_components=32, svd_solver='randomized', random_state=SEEDS[0])
    pca.fit(auxiliary_data['embeddings'].astype(np.float32))
    auxiliary = auxiliary_design(pca.transform(auxiliary_data['embeddings'].astype(np.float32)), auxiliary_data['scores'])
    inputs = prepare_inputs(data, pca)
    single_inputs = prepare_inputs(data, pca, memory=False)
    inner, hold = next(GroupShuffleSplit(n_splits=1, test_size=.3, random_state=SEEDS[0]).split(table, groups=table.related_group))
    normal_samples = np.concatenate([auxiliary, inputs[inner].reshape(-1, inputs.shape[-1])])
    normalization = (normal_samples.mean(0), normal_samples.std(0).clip(.05))
    fit = fit_evidence(inputs[inner], table.iloc[inner].reset_index(drop=True), auxiliary, aux_rows, SEEDS[0],
        args.updates, normalization, validation=(inputs[hold], table.iloc[hold].reset_index(drop=True)))
    updates = fit['selected_updates']
    write('selection-summary.json', dict(selected_updates=updates, curve=fit['curve'],
        criterion='macro source Brier over observed histories on internal group holdout',
        training_images=int(table.iloc[inner].sample_id.nunique()), validation_images=int(table.iloc[hold].sample_id.nunique())))
    payload = dict(pca=pca, mean=normalization[0], scale=normalization[1], states=[], threshold=.5,
                   auxiliary_images=len(aux_rows), histories=HISTORIES)
    oof_memory = np.zeros(inputs.shape[:2], dtype=np.float32)
    oof_single = np.zeros_like(oof_memory)
    for fold, (train, valid) in enumerate(GroupKFold(n_splits=3).split(table, groups=table.related_group)):
        fold_fit = fit_evidence(inputs[train], table.iloc[train].reset_index(drop=True), auxiliary, aux_rows,
                               SEEDS[0]+fold, updates, normalization)
        fold_payload = dict(payload, states=[fold_fit['state']])
        oof_memory[valid] = predict_evidence(fold_payload, inputs[valid])
        oof_single[valid] = predict_evidence(fold_payload, single_inputs[valid])
    for seed in SEEDS:
        fitted = fit_evidence(inputs, table, auxiliary, aux_rows, seed, updates, normalization)
        payload['states'].append(fitted['state'])
    joblib.dump(payload, RUN / 'evidence-fusion.joblib')
    for name, x, probability in [('memory', inputs, oof_memory), ('single', single_inputs, oof_single)]:
        models = fit_values(x, probability, table.label.to_numpy(), table)
        joblib.dump(models, RUN / f'values-{name}.joblib')
    np.savez(RUN / 'crossfit-probabilities.npz', memory=oof_memory, single=oof_single)
    write('training-summary.json', dict(status='complete', auxiliary_training_images=len(aux_rows),
        auxiliary_training_sources=aux_rows.source.value_counts().to_dict(), policy_training_images=int(table.sample_id.nunique()),
        policy_training_episodes=len(table), observed_histories=len(HISTORIES), policy_training_sources=table.source.value_counts().to_dict(),
        training_domains=sorted(table.domain.unique()), selected_updates=updates, seeds=SEEDS,
        value_supervision='three-fold group-out-of-fold fused Brier reduction; each fold includes clean auxiliary disease training images',
        frozen_backbone='EfficientNet-B0 update 2400; new evidence heads and action regressors trained', threshold=.5,
        internal_oof_memory=validation_metrics(oof_memory, table), internal_oof_single=validation_metrics(oof_single, table),
        evaluation_used_for_fitting=False, elapsed_seconds=time.time()-started,
        artifacts={name:sha256(RUN/name) for name in ['evidence-fusion.joblib','values-memory.joblib','values-single.joblib']},
        code_sha256={name:sha256(ROOT/name) for name in ['training/multiview_acquisition.py', 'tools/train_multiview_acquisition_20261202.py']}))
    print((RUN/'training-summary.json').read_text(), flush=True)


if __name__ == '__main__':
    main()
