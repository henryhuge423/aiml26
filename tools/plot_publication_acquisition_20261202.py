"""Draw bilingual figures from the frozen acquisition replay summary."""

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'runs/publication_acquisition_20261201'
OUT = ROOT / 'docs/progress/2026-12-02'
DOMAINS = {'cofe_partial': 'CoFe', 'arcnet_partial': 'CoFe + ArcNet'}
COLORS = ['#006865', '#9B4C19']
SOURCES = {
    'DATASET_101/ACRIMA': 'ACRIMA', 'DATASET_101/ODIR-5K': 'ODIR-5K',
    'airogs-light-v2': 'AIROGS', 'glaucoma_third_party_mirror': 'Glaucoma mirror',
    'hygd-1.1.0': 'HYGD', 'keh': 'KEH', 'lag_part1': 'LAG',
    'papila': 'PAPILA', 'rim_one_dl': 'RIM-ONE DL',
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    summary = json.loads((RUN / 'evaluation-summary.json').read_text())
    metrics = pd.DataFrame(summary['pooled_metrics'])
    comparisons = pd.DataFrame(summary['paired_comparisons'])
    comparisons = comparisons[(comparisons.control == 'detail_tree') & (comparisons.images >= 300)]
    source_counts = comparisons.groupby('source').images.first()
    order = ['pooled', *source_counts.drop('pooled').sort_values(ascending=False).index]
    series = [
        ('detail_tree', '#566976', 's', '局部细节', 'Local detail'),
        ('joint_one_step', '#287BB5', '^', '即时收益', 'Immediate value'),
        ('two_step', '#006865', 'o', '两步收益', 'Two-step value'),
        ('task_tree', '#9B4C19', 'D', '即时收益（树模型）', 'Immediate value (trees)'),
    ]
    for lang in ('zh', 'en'):
        zh = lang == 'zh'
        plt.rcParams.update({'font.family': 'Microsoft YaHei' if zh else 'DejaVu Sans',
                             'font.size': 10, 'axes.unicode_minus': False})
        figure, axes = plt.subplots(1, 2, figsize=(8.6, 3.3), sharey=True, layout='constrained')
        for (domain, title), ax in zip(DOMAINS.items(), axes):
            part = metrics[metrics.domain.eq(domain)]
            first = part[part.policy.eq('first_capture')].iloc[0]
            ax.axhline(first.errors / first.images * 100, color='#8A8A8A', lw=1,
                       linestyle='--', label='无加拍' if zh else 'No retakes')
            for policy, color, marker, label_zh, label_en in series:
                rows = part[part.policy.eq(policy)].sort_values('captures')
                ax.plot(rows.captures, rows.errors / rows.images * 100, marker=marker,
                        ms=4, color=color, label=label_zh if zh else label_en)
            ax.set(title=title, xlabel='加拍次数' if zh else 'Additional captures')
            ax.grid(axis='y', alpha=.24)
            ax.spines[['top', 'right']].set_visible(False)
        axes[0].set_ylabel('分类错误率（%）' if zh else 'Classification error (%)')
        handles, labels = axes[0].get_legend_handles_labels()
        figure.legend(handles, labels, loc='outside lower center', ncol=3, frameon=False)
        figure.savefig(OUT / f'capture-budget.{lang}.png', dpi=210)
        plt.close(figure)

        figure, ax = plt.subplots(figsize=(8.6, 4.1), layout='constrained')
        ax.axvline(0, color='#697781', linestyle='--', lw=1)
        for i, ((domain, title), color) in enumerate(zip(DOMAINS.items(), COLORS)):
            part = comparisons[comparisons.domain.eq(domain)].set_index('source')
            for height, source in enumerate(order):
                row = part.loc[source]
                center = 100 * row.error_rate_delta
                low, high = [100 * value for value in row.interval_95]
                y = height + .16 * (2 * i - 1)
                ax.hlines(y, low, high, lw=1.4, color=color)
                ax.scatter(center, y, s=22, color=color, label=title if height == 0 else None)
        source_labels = SOURCES | {
            'pooled': '全部来源' if zh else 'All sources',
            'glaucoma_third_party_mirror': '第三方镜像' if zh else 'Glaucoma mirror',
        }
        ax.set_yticks(range(len(order)), [f'{source_labels[source]}  ({source_counts[source]:,})' for source in order])
        ax.invert_yaxis()
        ax.set_xlabel('两步收益减局部细节的错误率差（百分点）' if zh else
                      'Error-rate difference, two-step minus detail (percentage points)')
        ax.legend(loc='best', frameon=False)
        ax.spines[['top', 'right', 'left']].set_visible(False)
        ax.tick_params(axis='y', length=0)
        ax.grid(axis='x', alpha=.2)
        figure.savefig(OUT / f'source-comparison.{lang}.png', dpi=210)
        plt.close(figure)


if __name__ == '__main__':
    main()
