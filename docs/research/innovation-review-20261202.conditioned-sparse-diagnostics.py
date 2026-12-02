"""Independently reconstruct thumbnail-only sparse reads for the conditioned decoder."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT/'runs/native_roi_20261202/conditioned'
OUTPUT = Path(__file__).with_suffix('.json')


def metrics(p, y):
    call = p > .5
    return dict(errors=int((call != y).sum()), fn=int((~call & (y == 1)).sum()),
                fp=int((call & (y == 0)).sum()), brier=float(np.mean((p-y)**2)),
                auc=float(roc_auc_score(y, p)) if len(np.unique(y)) == 2 else None)


def paired(first, second, y, groups):
    first_error, second_error = (first > .5) != y, (second > .5) != y
    difference = first_error.astype(int)-second_error.astype(int)
    _, group_index = np.unique(groups, return_inverse=True)
    sizes = np.bincount(group_index)
    totals = np.bincount(group_index, weights=difference)
    rng = np.random.default_rng(20261202)
    estimates = []
    for start in range(0, 2000, 128):
        sample = rng.integers(len(sizes), size=(min(128, 2000-start), len(sizes)))
        estimates.extend(totals[sample].sum(1)/sizes[sample].sum(1))
    return dict(errors_delta=int(difference.sum()),
        corrects_second=int((~first_error & second_error).sum()),
        new_first_errors=int((first_error & ~second_error).sum()),
        error_rate_delta=float(difference.mean()),
        paired_error_rate_delta_ci95=np.quantile(estimates, [.025, .975]).tolist())


def main():
    global RUN, OUTPUT
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', default='runs/native_roi_20261202/conditioned')
    parser.add_argument('--output')
    args = parser.parse_args()
    RUN = ROOT/args.run
    if args.output:
        OUTPUT = ROOT/args.output
    training = json.loads((RUN/'training-summary.json').read_text())
    manifest = pd.read_csv(ROOT/training['manifest_path'], keep_default_na=False, low_memory=False)
    index = pd.read_csv(RUN/'evidence-index.csv', keep_default_na=False)
    lookup = dict(zip(index.sha256, range(len(index))))
    with np.load(RUN/'evidence.npz') as evidence:
        cached = {key: evidence[key].copy() for key in ['primary', 'native', 'low']}
    decisions = pd.read_csv(RUN/'request-decisions.csv', keep_default_na=False,
                           usecols=['scope', 'fraction', 'policy', 'actual_source_sha256', 'requested'])
    excluded = set(manifest.loc[manifest.role.isin(['train', 'validation']), 'actual_source_sha256'])
    records = []
    for scope in ['publication_evaluation', 'disease_evaluation']:
        rows = manifest[manifest.role.eq(scope) & ~manifest.actual_source_sha256.isin(excluded)]
        rows = rows.drop_duplicates('actual_source_sha256').reset_index(drop=True)
        ids = rows.sha256.map(lookup).to_numpy()
        g, n, l = [cached[key][ids] for key in ['primary', 'native', 'low']]
        y = rows.label.to_numpy()
        groups = rows.related_group.to_numpy()
        count = int(np.ceil(.3*len(rows)))
        # Selection is reconstructed from the initial global-only output.
        rank = np.argsort(-(1-np.abs(2*g-1)), kind='stable')
        use = np.zeros(len(rows), dtype=bool)
        use[rank[:count]] = True
        ns, ls = np.where(use, n, g), np.where(use, l, g)
        recorded = decisions[decisions.scope.eq(scope) & decisions.fraction.eq(.3)
                             & decisions.policy.eq('native_uncertainty')]
        recorded_set = set(recorded.loc[recorded.requested, 'actual_source_sha256'])
        reconstructed_set = set(rows.loc[use, 'actual_source_sha256'])
        if recorded_set != reconstructed_set:
            raise ValueError('Independent initial-uncertainty selection differs from the recorded policy')
        fallback = rows.locator_fallback.astype(str).str.lower().eq('true').to_numpy()
        both_equal = np.array_equal(n[fallback], l[fallback])
        source = []
        for name, group in rows.groupby('source'):
            ix = group.index.to_numpy()
            source.append(dict(source=name, images=len(group), sparse_calls=int(use[ix].sum()),
                cheap_errors=metrics(g[ix], y[ix])['errors'],
                native_errors=metrics(n[ix], y[ix])['errors'],
                low_errors=metrics(l[ix], y[ix])['errors'],
                native_minus_low_errors=int(((n[ix] > .5) != y[ix]).sum()-((l[ix] > .5) != y[ix]).sum()),
                sparse_native_class_differences=int(((ns[ix] > .5) != (n[ix] > .5)).sum()),
                sparse_low_class_differences=int(((ls[ix] > .5) != (l[ix] > .5)).sum())))
        original_side = rows[['original_width', 'original_height']].max(1)
        resolution = []
        for label, mask in [('original<=320', original_side <= 320),
                            ('320<original<=1024', (original_side > 320) & (original_side <= 1024)),
                            ('original>1024', original_side > 1024)]:
            ix = np.flatnonzero(mask)
            resolution.append(dict(stratum=label, images=len(ix),
                native_errors=metrics(n[ix], y[ix])['errors'], low_errors=metrics(l[ix], y[ix])['errors']))
        curve = []
        for fraction in [.1, .2, .3, .5, .6, 1]:
            take = np.zeros(len(rows), dtype=bool)
            take[rank[:int(np.ceil(fraction*len(rows)))]] = True
            curve.append(dict(fraction=fraction, calls=int(take.sum()),
                native_errors=metrics(np.where(take, n, g), y)['errors'],
                low_errors=metrics(np.where(take, l, g), y)['errors'],
                native_class_differences=int((((np.where(take, n, g)) > .5) != (n > .5)).sum()),
                low_class_differences=int((((np.where(take, l, g)) > .5) != (l > .5)).sum())))
        records.append(dict(scope=scope, photos=len(rows), calls=count,
            extra_call_reduction_fraction=1-count/len(rows),
            native_packets=count, additional_raw_rgb_bytes=count*320*320*3,
            cheap=metrics(g, y), all_native=metrics(n, y), all_low=metrics(l, y),
            sparse_native=metrics(ns, y), sparse_low=metrics(ls, y),
            native_changes=int(((n > .5) != (g > .5)).sum()),
            low_changes=int(((l > .5) != (g > .5)).sum()),
            missed_native_changes=int((((n > .5) != (g > .5)) & ~use).sum()),
            missed_low_changes=int((((l > .5) != (g > .5)) & ~use).sum()),
            native_class_differences=int(((ns > .5) != (n > .5)).sum()),
            low_class_differences=int(((ls > .5) != (l > .5)).sum()),
            native_probability_differences=int((ns != n).sum()),
            low_probability_differences=int((ls != l).sum()),
            native_vs_cheap=paired(ns, g, y, groups), native_vs_low=paired(ns, ls, y, groups),
            full_field_fallback=dict(photos=int(fallback.sum()), sparse_calls=int((fallback & use).sum()),
                identical_native_and_low_probabilities=both_equal,
                native_packets_needed_if_fallback_uses_existing_thumbnail=int((use & ~fallback).sum()) if both_equal else None),
            source=source, actual_resolution=resolution, initial_uncertainty_curve=curve))
    legacy = args.run == 'runs/native_roi_20261202/conditioned'
    evidence_status = ('Exploratory prior cached experiment; prepared local crops and global thumbnails used different Pillow/JPEG environments. Cached agreement is not final actual-execution equivalence evidence.'
        if legacy else 'Canonical cached predictions reconstructed independently; actual sparse execution is verified separately.')
    result = dict(status='complete',selection='Only initial global-only uncertainty, stable descending rank, ceil(0.3*N)',
        evidence_status=evidence_status,
        threshold=.5, selected_conditioned_update=training['selected_updates'],
        records=records,
        equivalence='Classification agreement on these evaluated photographs at threshold 0.5; probability vectors are separately measured',
        resources='Additional R50 calls and native packets; common thumbnail, global encoder, locator and descriptor costs are separate')
    OUTPUT.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps([{key: r[key] for key in ['scope', 'photos', 'calls', 'cheap', 'all_native', 'all_low',
        'sparse_native', 'sparse_low', 'native_class_differences', 'low_class_differences', 'native_vs_cheap',
        'native_vs_low', 'full_field_fallback']} for r in records], indent=2))


if __name__ == '__main__':
    main()
