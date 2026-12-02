"""Independently check actual sparse execution against canonical all-native outputs."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT/'runs/native_roi_20261202/canonical_conditioned'
OUTPUT = Path(__file__).with_suffix('.json')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['native', 'low'], default='native')
    args = parser.parse_args()
    suffix = '' if args.mode == 'native' else '-low'
    actual = pd.read_csv(RUN/f'actual-sparse{suffix}-decisions.csv', keep_default_na=False)
    reported = json.loads((RUN/f'actual-sparse{suffix}-summary.json').read_text())
    training = json.loads((RUN/'training-summary.json').read_text())
    manifest = pd.read_csv(ROOT/training['manifest_path'], keep_default_na=False, low_memory=False)
    index = pd.read_csv(RUN/'evidence-index.csv', keep_default_na=False)
    lookup = dict(zip(index.sha256, range(len(index))))
    with np.load(RUN/'evidence.npz') as evidence:
        native = evidence[args.mode].copy()
        primary = evidence['primary'].copy()
    excluded = set(manifest.loc[manifest.role.isin(['train', 'validation']), 'actual_source_sha256'])
    result = []
    for scope in ['publication_evaluation', 'disease_evaluation']:
        rows = manifest[manifest.role.eq(scope) & ~manifest.actual_source_sha256.isin(excluded)]
        rows = rows.drop_duplicates('actual_source_sha256').reset_index(drop=True)
        observed = actual[actual.scope.eq(scope)].set_index('actual_source_sha256')
        if set(rows.actual_source_sha256) != set(observed.index) or not observed.index.is_unique:
            raise ValueError('Actual execution and reference photo identities differ')
        observed = observed.loc[rows.actual_source_sha256]
        ids = rows.sha256.map(lookup).to_numpy()
        y = rows.label.to_numpy()
        p = observed.prediction.to_numpy()
        called = observed.local_called.to_numpy()
        if not np.array_equal(observed.label.to_numpy(), y):
            raise ValueError('Actual and canonical labels differ')
        equivalent = rows.box_320.map(json.loads).map(lambda box: box == [0, 0, 320, 320]).to_numpy()
        references = native[ids]
        changed = (references > .5) != (primary[ids] > .5)
        packets = int((called & ~equivalent).sum()) if args.mode == 'native' else 0
        all_packets = int((~equivalent).sum()) if args.mode == 'native' else 0
        record = dict(scope=scope, mode=args.mode, photos=len(rows), patient_r50_calls=int(called.sum()),
            native_packets=packets,
            all_patient_r50_calls=len(rows), all_native_packets=all_packets,
            patient_call_reduction=1-float(called.mean()),
            native_packet_reduction=1-packets/all_packets if all_packets else None,
            actual_errors=int(((p > .5) != y).sum()),
            **{f'all_{args.mode}_errors': int(((references > .5) != y).sum())},
            classification_differences=int(((p > .5) != (references > .5)).sum()),
            **{f'all_{args.mode}_changes': int(changed.sum())}, changed_cases_actually_read=int((changed & called).sum()))
        declared = next(row for row in reported['records'] if row['scope'] == scope)
        if record['patient_r50_calls'] != declared['actual_patient_r50_calls']:
            raise ValueError('Declared patient-call count differs')
        if record['native_packets'] != declared['actual_native_packets']:
            raise ValueError('Declared packet count differs')
        declared_differences = declared.get('classification_differences_from_full_read',
                                           declared.get('classification_differences_from_all_native'))
        if record['classification_differences'] != declared_differences:
            raise ValueError('Declared classification agreement differs')
        result.append(record)
    output = dict(status='complete',records=result,
        reference=f'Canonical conditioned all-{args.mode} outputs; shared 0.5 threshold',
        actual_summary=reported,
        interpretation='Real selected-case R50 execution is checked by photo identity, classification and matched full-field data reuse.')
    path = OUTPUT if args.mode == 'native' else OUTPUT.with_name(OUTPUT.stem+'-low.json')
    path.write_text(json.dumps(output,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
