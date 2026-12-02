"""Review completed native/low effects and matched two-resource allocation outcomes."""
import json
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from training.resolution_allocation import allocate_resolution

RUN = ROOT / 'runs/native_roi_20261202'
OUTPUT = Path(__file__).with_suffix('.json')


def comparison(rows, native, low, bootstrap=False):
    y = rows.label.to_numpy()
    ne, le = (native > .5) != y, (low > .5) != y
    delta = ne.astype(int)-le.astype(int)
    result = dict(images=len(rows), first_errors=int(ne.sum()), second_errors=int(le.sum()),
        errors_delta=int(delta.sum()), second_errors_corrected=int((le & ~ne).sum()),
        new_first_errors=int((ne & ~le).sum()), first_brier=float(np.mean((native-y)**2)),
        second_brier=float(np.mean((low-y)**2)))
    if bootstrap:
        frame = pd.DataFrame(dict(group=rows.related_group.to_numpy(), delta=delta, images=1))
        aggregate = frame.groupby('group')[['delta', 'images']].sum().to_numpy()
        rng = np.random.default_rng(20261202)
        estimates = []
        for _ in range(2000):
            draw = aggregate[rng.integers(len(aggregate), size=len(aggregate))].sum(0)
            estimates.append(float(draw[0]/draw[1]))
        result['paired_error_rate_delta_ci95'] = np.quantile(estimates, [.025, .975]).tolist()
    return result


def strata(rows, native, low):
    return dict(all=comparison(rows, native, low, bootstrap=True),
        source=[dict(source=str(k), **comparison(g, native[g.index], low[g.index]))
                for k, g in rows.groupby('source')],
        actual_resolution=[dict(stratum=str(k), **comparison(g, native[g.index], low[g.index]))
                for k, g in rows.groupby('resolution_stratum', observed=True)],
        locator=[dict(fallback=bool(k), **comparison(g, native[g.index], low[g.index]))
                for k, g in rows.groupby('fallback')])


def main():
    needed = ['evaluation-summary.json', 'resolution-evaluation-summary.json',
              'request-decisions.csv', 'resolution-budget-decisions.csv']
    missing = [str(RUN/name) for name in needed if not (RUN/name).exists()]
    if missing:
        raise FileNotFoundError('Evaluation is not complete: '+', '.join(missing))
    reader = json.loads((RUN/'reader/training-summary.json').read_text())
    single = json.loads((RUN/'evaluation-summary.json').read_text())
    dual = json.loads((RUN/'resolution-evaluation-summary.json').read_text())
    decisions = pd.read_csv(RUN/'request-decisions.csv', dtype={'sample_id': str}, keep_default_na=False, low_memory=False)
    dual_decisions = pd.read_csv(RUN/'resolution-budget-decisions.csv', dtype={'sample_id': str}, keep_default_na=False, low_memory=False)
    manifest = pd.read_csv(ROOT/'data/prepared/native_roi_20261202/manifest.csv',
                          dtype={'sample_id': str}, keep_default_na=False, low_memory=False)
    geometry = manifest.drop_duplicates('actual_source_sha256')[['actual_source_sha256', 'locator_fallback']]
    models = joblib.load(RUN/'request-models.joblib')
    index = pd.read_csv(RUN/'evidence-index.csv')
    with np.load(RUN/'evidence.npz') as evidence:
        primary = evidence['primary']
        raw_native = evidence['native']
        raw_low = evidence['low']
    logit = np.log(np.clip(primary, 1e-5, 1-1e-5)/(1-np.clip(primary, 1e-5, 1-1e-5)))
    cheap_probability = models['readers']['primary'].predict_proba(logit[:, None])[:, 1]
    primary_lookup = dict(zip(index.actual_source_sha256, cheap_probability))
    raw_native_lookup = dict(zip(index.actual_source_sha256, raw_native))
    raw_low_lookup = dict(zip(index.actual_source_sha256, raw_low))
    scopes = []
    for scope in ['publication_evaluation', 'disease_evaluation']:
        selected = decisions[decisions.scope.eq(scope)]
        full = selected[selected.fraction.eq(1)]
        rows = full[full.policy.eq('native_task_value')].reset_index(drop=True)
        rows = rows.merge(geometry, on='actual_source_sha256', validate='one_to_one')
        rows['fallback'] = rows.locator_fallback.astype(str).str.lower().eq('true')
        rows['resolution_stratum'] = pd.cut(rows.original_side, [0, 320, 1024, np.inf],
            labels=['original<=320', '320<original<=1024', 'original>1024'])
        lookup = full.pivot(index='actual_source_sha256', columns='policy', values='prediction')
        native = lookup.loc[rows.actual_source_sha256, 'native_task_value'].to_numpy()
        low = lookup.loc[rows.actual_source_sha256, 'low_same_cases'].to_numpy()
        global_p = rows.actual_source_sha256.map(primary_lookup).to_numpy()
        record = dict(scope=scope, full_native_vs_low=strata(rows, native, low),
                      raw_roi_before_fusion=strata(rows, rows.actual_source_sha256.map(raw_native_lookup).to_numpy(),
                                                        rows.actual_source_sha256.map(raw_low_lookup).to_numpy()),
                      limited_native_vs_low=[])
        for fraction in [.3, .6]:
            part = selected[selected.fraction.eq(fraction)].pivot(
                index='actual_source_sha256', columns='policy', values='prediction')
            record['limited_native_vs_low'].append(dict(fraction=fraction,
                **strata(rows, part.loc[rows.actual_source_sha256, 'native_task_value'].to_numpy(),
                         part.loc[rows.actual_source_sha256, 'low_same_cases'].to_numpy())))
        part = dual_decisions[dual_decisions.scope.eq(scope)]
        prediction = part.pivot(index='actual_source_sha256', columns='policy', values='prediction').loc[rows.actual_source_sha256]
        states = part.pivot(index='actual_source_sha256', columns='policy', values='state').loc[rows.actual_source_sha256]
        record['primary_budget_comparisons'] = [dict(comparison=policy,
            **comparison(rows, prediction.joint_value.to_numpy(), prediction[policy].to_numpy(), bootstrap=True))
            for policy in prediction.columns if policy != 'joint_value']
        record['primary_budget_sources'] = [dict(source=str(source), images=len(group),
            policies=[dict(policy=policy, reader_calls=int((states[policy].to_numpy()[group.index] > 0).sum()),
                native_requests=int((states[policy].to_numpy()[group.index] == 2).sum()),
                errors=int(((prediction[policy].to_numpy()[group.index] > .5) != group.label.to_numpy()).sum()))
                for policy in prediction.columns]) for source, group in rows.groupby('source')]
        y = rows.label.to_numpy()
        outcomes = np.c_[global_p, low, native]
        errors = (outcomes > .5) != y[:, None]
        risks = errors.astype(float)+.1*(outcomes-y[:, None])**2
        counts = ((states.joint_value > 0).sum(), (states.joint_value == 2).sum())
        realized = []
        for objective, risk in [('classification', errors.astype(float)), ('training_risk', risks)]:
            gain = risk[:, 0, None]-risk[:, 1:]
            assignment = allocate_resolution(gain, *counts)
            realized.append(dict(objective=objective, errors=int(errors[np.arange(len(rows)), assignment].sum()),
                                 reader_calls=int(counts[0]), native_requests=int(counts[1])))
        record['realized_value_allocation_diagnostic'] = realized
        pixel_delta = errors[:, 1].astype(int)-errors[:, 2].astype(int)
        record['joint_native_selection_mechanism'] = [dict(assigned_state=int(s), images=int((states.joint_value == s).sum()),
            possible_pixel_error_gain=int(pixel_delta[states.joint_value == s].sum()),
            native_corrects_low=int(((pixel_delta == 1) & (states.joint_value == s)).sum()),
            native_harms_low=int(((pixel_delta == -1) & (states.joint_value == s)).sum())) for s in [0, 1, 2]]
        joint_state = states.joint_value.to_numpy()
        local_gain = int((errors[:, 0].astype(int)-errors[:, 1].astype(int))[joint_state > 0].sum())
        pixel_gain = int(pixel_delta[joint_state == 2].sum())
        record['primary_budget_gain_decomposition'] = dict(local_interpretation_error_gain=local_gain,
            additional_pixel_error_gain=pixel_gain, total_error_gain=local_gain+pixel_gain)
        scopes.append(record)
    output = dict(reader=reader, selected_request_model=single['training']['selected_risk'],
        primary_budget=dual['primary_budget'], scopes=scopes,
        diagnostic_note='Realized-value allocation reads evaluation labels solely to quantify available allocation space. It is not a deployable policy or a reported trained-model result.')
    OUTPUT.write_text(json.dumps(output, indent=2)+'\n', encoding='utf-8')
    print(json.dumps([dict(scope=r['scope'], native_vs_low=r['full_native_vs_low']['all'],
        gain_decomposition=r['primary_budget_gain_decomposition'],
        realized_value_allocation_diagnostic=r['realized_value_allocation_diagnostic']) for r in scopes], indent=2))


if __name__ == '__main__':
    main()
