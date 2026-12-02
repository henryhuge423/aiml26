"""Read-only paired native-pixel mechanism review across saved validation updates."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / 'runs/native_roi_20261202'
OUTPUT = Path(__file__).with_suffix('.json')


def summarize(rows, bootstrap=False):
    y = rows.label.to_numpy()
    native = rows.native_prediction.to_numpy()
    low = rows.low_prediction.to_numpy()
    ne, le = (native > .5) != y, (low > .5) != y
    difference = ne.astype(int) - le.astype(int)
    result = dict(images=len(rows), native_errors=int(ne.sum()), low_errors=int(le.sum()),
                  error_delta=int(difference.sum()),
                  low_errors_corrected=int((le & ~ne).sum()),
                  new_native_errors=int((ne & ~le).sum()),
                  native_brier=float(np.mean((native-y)**2)),
                  low_brier=float(np.mean((low-y)**2)))
    if bootstrap:
        frame = pd.DataFrame(dict(group=rows.related_group.to_numpy(),
                                  difference=difference, images=1))
        aggregate = frame.groupby('group')[['difference', 'images']].sum().to_numpy()
        rng = np.random.default_rng(20261202)
        estimates = []
        for _ in range(2000):
            draw = aggregate[rng.integers(len(aggregate), size=len(aggregate))].sum(0)
            estimates.append(float(draw[0]/draw[1]))
        result['paired_error_rate_delta_ci95'] = np.quantile(estimates, [.025, .975]).tolist()
        result['association_groups'] = len(aggregate)
    return result


def main():
    manifest = pd.read_csv(ROOT / 'data/prepared/native_roi_20261202/manifest.csv',
                           keep_default_na=False, dtype={'sample_id': str}, low_memory=False)
    manifest = manifest[manifest.role.eq('validation')].drop_duplicates('sample_id')
    geometry = manifest[['sample_id', 'actual_source_sha256', 'original_width',
                         'original_height', 'disc_diameter_native', 'locator_fallback']]
    curves = []
    for path in sorted((RUN/'reader').glob('validation-update-*.csv')):
        rows = pd.read_csv(path, dtype={'sample_id': str}).merge(
            geometry, on='sample_id', how='left', validate='one_to_one')
        if rows.actual_source_sha256.isna().any():
            raise ValueError('validation records lack actual source identity')
        rows['original_side'] = rows[['original_width', 'original_height']].max(1)
        rows['resolution_stratum'] = pd.cut(rows.original_side, [0, 320, 1024, np.inf],
            labels=['original<=320', '320<original<=1024', 'original>1024'])
        rows['fallback'] = rows.locator_fallback.astype(str).str.lower().eq('true')
        entry = dict(update=int(path.stem.rsplit('-', 1)[1]),
                     all=summarize(rows, bootstrap=True),
                     source=[dict(source=name, **summarize(group))
                             for name, group in rows.groupby('source')],
                     actual_resolution=[dict(stratum=str(name), **summarize(group))
                                        for name, group in rows.groupby('resolution_stratum', observed=True)],
                     locator=[dict(fallback=bool(name), **summarize(group))
                              for name, group in rows.groupby('fallback')])
        curves.append(entry)
    output = dict(scope='internal reader-validation photos, paired same-network physical ROI',
                  interpretation='training mechanism diagnostics; these photos select the reader checkpoint',
                  threshold=.5, bootstrap='2000 association-group resamples, seed 20261202',
                  curves=curves)
    OUTPUT.write_text(json.dumps(output, indent=2)+'\n', encoding='utf-8')
    print(json.dumps([dict(update=entry['update'], **entry['all']) for entry in curves], indent=2))


if __name__ == '__main__':
    main()
