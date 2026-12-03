"""Generate bilingual publication-grade figures for the 2026-12-02 Eye Sentinel progress overview."""
import argparse
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import roc_auc_score, roc_curve

OUT = ROOT / 'docs/progress/2026-12-02/progress-overview'
CANON = ROOT / 'runs/native_roi_20261202/canonical_conditioned'
EXAMPLE_DIR = ROOT / 'docs/progress/2026-12-02/native-resolution-request'

# Validated dataviz light palette (checked via validate_palette.js on #ffffff)
BLUE = '#257de0'     # Slot 1: primary method / native / task-directed / improvement
ORANGE = '#f47230'   # Slot 2: primary comparator / low-res thumbnail / detail-value
AQUA = '#00b894'     # Slot 3: secondary reference / global_pair / robust backbone
YELLOW = '#f2a600'   # Slot 4: learned GBDT request selector (with legend + direct labels)
RED = '#dc3c3d'      # Status critical / misses (FN) / degradation
GRAY = '#7b8494'     # De-emphasis / baseline
INK = '#191919'      # Primary text ink
MUTED = '#666666'    # Secondary text ink
GRID = '#e7e7e7'     # Hairline solid grid
AXIS = '#c2c2c2'     # Hairline axis spine
BG_BLUE = '#eef5fd'
BG_AQUA = '#ebf8f4'
BG_ORANGE = '#fef3ec'
BG_NEUTRAL = '#f5f6f8'

SHORT_SRC = {
    'DATASET_101/ODIR-5K': 'ODIR-5K',
    'DATASET_101/ACRIMA': 'ACRIMA',
    'Kaggle-Eye_diseases_classification': 'Kaggle Eye',
    'airogs-light-v2': 'AIROGS',
    'glaucoma_third_party_mirror': 'G1020 Mirror',
    'rim_one_dl': 'RIM-ONE DL',
    'hygd-1.1.0': 'HYGD',
    'lag_part1': 'LAG',
    'papila': 'PAPILA',
    'fives': 'FIVES',
    'grape': 'GRAPE',
    'keh': 'KEH',
    'beh': 'BEH',
    'chaksu': 'Chákṣu',
}


def setup_rc(lang):
    zh = lang == 'zh'
    plt.rcParams.update({
        'font.family': ['Microsoft YaHei', 'DejaVu Sans'] if zh else ['DejaVu Sans'],
        'mathtext.fontset': 'dejavusans',
        'font.size': 9.0,
        'axes.titlesize': 10.2,
        'axes.titleweight': 'bold',
        'axes.labelsize': 9.0,
        'axes.edgecolor': AXIS,
        'axes.linewidth': 0.8,
        'axes.labelcolor': INK,
        'xtick.color': MUTED,
        'ytick.color': MUTED,
        'text.color': INK,
        'axes.unicode_minus': False,
        'figure.facecolor': '#ffffff',
        'axes.facecolor': '#ffffff',
        'savefig.facecolor': '#ffffff',
    })


def style_ax(ax, grid_axis='y'):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(AXIS)
    ax.spines['bottom'].set_color(AXIS)
    ax.tick_params(length=3, color=AXIS)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, linewidth=0.8, linestyle='-', zorder=0)
        ax.set_axisbelow(True)


def logits(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def sens_at_spec(y, p, target=0.95):
    fpr, tpr, _ = roc_curve(y, p)
    ok = np.where(1 - fpr >= target)[0]
    return float(tpr[ok[-1]]) if len(ok) else 0.0


def load_all_data():
    manifest = pd.read_csv(ROOT / 'data/prepared/native_roi_canonical_20261202/manifest.csv',
                           keep_default_na=False, low_memory=False)
    idx = pd.read_csv(CANON / 'evidence-index.csv', keep_default_na=False)
    manifest['ei'] = manifest.sha256.map(dict(zip(idx.sha256, range(len(idx)))))
    with np.load(CANON / 'evidence.npz') as f:
        ev = {k: f[k].astype(np.float32) for k in f.files}
    used = set(manifest.loc[manifest.role.isin(['train', 'validation']), 'actual_source_sha256'])
    pub = manifest[manifest.role.eq('publication_evaluation') & ~manifest.actual_source_sha256.isin(used)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    dis = manifest[manifest.role.eq('disease_evaluation') & ~manifest.actual_source_sha256.isin(used)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    trn = manifest[manifest.role.eq('train')].drop_duplicates('actual_source_sha256').reset_index(drop=True)

    task_test = json.loads((ROOT / 'runs/task_capture_test_20261201/evaluation-summary.json').read_text(encoding='utf-8'))
    cost_sum = json.loads((ROOT / 'runs/multiview_acquisition_20261202/cost_sensitive/summary.json').read_text(encoding='utf-8'))
    robust_sum = json.loads((ROOT / 'runs/robust_backbone_20261202/evaluation-summary.json').read_text(encoding='utf-8'))
    canon_ev = json.loads((CANON / 'evaluation-summary.json').read_text(encoding='utf-8'))
    canon_trn = json.loads((CANON / 'training-summary.json').read_text(encoding='utf-8'))
    canon_act = json.loads((CANON / 'actual-sparse-summary.json').read_text(encoding='utf-8'))
    canon_low = json.loads((CANON / 'actual-sparse-low-summary.json').read_text(encoding='utf-8'))
    example_meta = json.loads((EXAMPLE_DIR / 'figure-example.json').read_text(encoding='utf-8'))

    bw = json.loads((OUT / 'bandwidth-sample.json').read_text(encoding='utf-8'))

    return dict(
        manifest=manifest, ev=ev, pub=pub, dis=dis, trn=trn,
        task_test=task_test, cost_sum=cost_sum, robust_sum=robust_sum,
        canon_ev=canon_ev, canon_trn=canon_trn, canon_act=canon_act, canon_low=canon_low,
        example_meta=example_meta, bw=bw,
    )


def draw_box(ax, x, y, w, h, title, body, bg, edge, title_size=8.6, body_size=7.6):
    box = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.06,rounding_size=0.14',
                         facecolor=bg, edgecolor=edge, linewidth=1.35, zorder=2)
    ax.add_patch(box)
    ax.text(x + w / 2, y + h * 0.72, title, ha='center', va='center',
            fontsize=title_size, fontweight='bold', color=INK, zorder=3)
    ax.text(x + w / 2, y + h * 0.30, body, ha='center', va='center',
            fontsize=body_size, color=MUTED, linespacing=1.32, zorder=3)


def draw_arrow(ax, x1, y1, x2, y2, color=MUTED, label=None, lx=None, ly=None):
    arr = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>,head_width=3.5,head_length=5.0',
                          color=color, linewidth=1.35, zorder=4)
    ax.add_patch(arr)
    if label:
        ax.text(lx if lx is not None else (x1 + x2) / 2,
                ly if ly is not None else (y1 + y2) / 2 + 0.14,
                label, ha='center', va='center', fontsize=7.5, color=INK,
                bbox=dict(boxstyle='round,pad=0.15', facecolor='#ffffff', edgecolor='none', alpha=0.92),
                zorder=5)


def make_fig1(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    fig, ax = plt.subplots(figsize=(11.2, 4.25), dpi=220)
    ax.set_xlim(0, 11.2)
    ax.set_ylim(0, 4.25)
    ax.axis('off')

    # Top Global Health Context Banner
    banner = FancyBboxPatch((0.15, 3.55), 10.9, 0.56, boxstyle='round,pad=0.04,rounding_size=0.10',
                            facecolor=BG_NEUTRAL, edgecolor=AXIS, linewidth=1.0, zorder=1)
    ax.add_patch(banner)
    ax.text(5.6, 3.83,
            '基层青光眼筛查的三大现实瓶颈：  ① 社区拍摄易失焦/反光且重拍时间有限    ② 农村 2G/3G 带宽昂贵，难以全量传原图    ③ 算力与眼科医生转诊名额紧缺'
            if zh else
            'Three LMIC screening bottlenecks:  (1) Limited retake time at portable cameras   |   (2) Slow mobile uplinks   |   (3) Scarce compute & ophthalmologists',
            ha='center', va='center', fontsize=8.2 if zh else 7.7, fontweight='bold', color=INK, zorder=2)

    # Stage 1 frame
    s1 = FancyBboxPatch((0.15, 0.16), 3.45, 3.18, boxstyle='round,pad=0.05,rounding_size=0.12',
                        facecolor='#ffffff', edgecolor=AQUA, linewidth=1.1, linestyle='--', zorder=1)
    ax.add_patch(s1)
    ax.text(1.875, 3.16, '阶段一：相机端（主动采集与稳健初读）' if zh else 'Stage 1: At the Camera',
            ha='center', va='center', fontsize=8.6 if zh else 8.4, fontweight='bold', color=INK, zorder=2)

    draw_box(ax, 0.35, 1.86, 3.05, 1.06,
             '稳健初读（EfficientNet-B0）' if zh else 'Robust First-Read (EfficientNet-B0)',
             '成对退化微调（+600 步）\n0 加拍下退化首拍少 122 / 150 错' if zh else 'Paired-degradation tuning (+600 steps)\n−122 / −150 errors (zero retakes)',
             BG_AQUA, AQUA, title_size=8.3 if zh else 7.9, body_size=7.4 if zh else 7.0)
    draw_box(ax, 0.35, 0.36, 3.05, 1.08,
             '任务驱动重拍（可选动作）' if zh else 'Task-Directed Retake (Optional)',
             '预测重对焦/曝光/取景的筛查收益\nAIROGS 留出测试少 36 错；漏判权重可调' if zh else 'Predicts screening gain per adjustment\n−36 errors on AIROGS; tunable miss weight',
             BG_AQUA, AQUA, title_size=8.3 if zh else 7.9, body_size=7.4 if zh else 7.0)
    draw_arrow(ax, 1.875, 1.86, 1.875, 1.46, color=AQUA)

    # Stage 2 frame
    s2 = FancyBboxPatch((3.92, 0.16), 7.13, 3.18, boxstyle='round,pad=0.05,rounding_size=0.12',
                        facecolor='#ffffff', edgecolor=BLUE, linewidth=1.1, linestyle='--', zorder=1)
    ax.add_patch(s2)
    ax.text(7.485, 3.16, '阶段二：通信与计算端（缩略图优先 + 按需视盘局部判读）' if zh else 'Stage 2: Over Bandwidth & Compute (Thumbnail-First + On-Demand Local Read)',
            ha='center', va='center', fontsize=8.6 if zh else 8.2, fontweight='bold', color=INK, zorder=2)

    draw_box(ax, 4.12, 1.24, 1.98, 1.54,
             '320px 缩略图初筛\n共享全图判断 $z_0$' if zh else '320px Thumbnail\nGlobal Score $z_0$',
             '仅传 ~9.8 KiB 缩略图\n按 $|p_0 - 0.5|$ 不确定度\n排序全队列病例' if zh else 'Send ~9.8 KiB thumb\nRank all cases by\nuncertainty $|p_0 - 0.5|$',
             BG_BLUE, BLUE, title_size=8.2 if zh else 7.8, body_size=7.4 if zh else 7.0)

    draw_box(ax, 6.56, 2.20, 2.02, 0.74,
             '70% 高把握病例直接结束' if zh else '70% Confident: Stop',
             '0 次局部调用 · 0 个原生包\n直接采用全图结论' if zh else '0 local calls · 0 packets\nKeep global judgment',
             BG_NEUTRAL, GRAY, title_size=7.9 if zh else 7.6, body_size=7.2 if zh else 6.8)

    draw_box(ax, 6.56, 1.22, 2.02, 0.78,
             '模式 A：零补传局部计算' if zh else 'Mode A: Zero-Upload Read',
             '仅重裁已有 320px 缩略图\n0 新增字节 · 错误 1,179 / 819' if zh else 'Crop received thumbnail\n0 extra bytes · 1,179 / 819 err',
             BG_ORANGE, ORANGE, title_size=7.9 if zh else 7.5, body_size=7.2 if zh else 6.8)

    draw_box(ax, 6.56, 0.30, 2.02, 0.78,
             '模式 B：按需原生视盘包' if zh else 'Mode B: On-Demand Native',
             '仅对非等价框传 1.25× 视盘\n原生包减 73% · 错误 1,170 / 802' if zh else 'Fetch 1.25× disc (~9.1 KiB)\n−73% packets · 1,170 / 802 err',
             BG_BLUE, BLUE, title_size=7.9 if zh else 7.5, body_size=7.2 if zh else 6.8)

    draw_box(ax, 8.92, 0.62, 1.94, 1.96,
             '共享条件诊断更新\n$z_v = z_0 + a_v \\Delta_\\theta$' if zh else 'Shared Conditional\nUpdate $z_0 + a_v \\Delta_\\theta$',
             '共用 ResNet-50 编码器\n与条件残差头\n\n30% 读取与 100% 全量\n逐图零分类差异' if zh else 'Shared ResNet-50 +\nresidual update head\n\n0 binary differences vs\n100% all-case reading',
             BG_BLUE, BLUE, title_size=8.0 if zh else 7.6, body_size=7.2 if zh else 6.8)

    # Arrows connecting stages
    draw_arrow(ax, 3.40, 2.02, 4.10, 2.02, color=INK, label='最佳首图' if zh else 'Best shot', lx=3.75, ly=2.24)
    draw_arrow(ax, 6.10, 2.40, 6.54, 2.56, color=GRAY, label='70%', lx=6.30, ly=2.70)
    draw_arrow(ax, 6.10, 1.92, 6.54, 1.62, color=ORANGE, label='30%', lx=6.30, ly=1.96)
    draw_arrow(ax, 6.10, 1.50, 6.54, 0.70, color=BLUE)
    draw_arrow(ax, 8.58, 1.60, 8.90, 1.60, color=ORANGE)
    draw_arrow(ax, 8.58, 0.70, 8.90, 1.15, color=BLUE)

    fig.tight_layout(pad=0.2)
    fig.savefig(OUT / f'fig1-system-overview.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def make_fig2(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    fig, axes = plt.subplots(1, 3, figsize=(11.2, 3.85), dpi=220,
                             gridspec_kw={'width_ratios': [1.22, 1.0, 0.92]})

    # Panel A: Reserved AIROGS test (N=770, 462 matched retakes)
    ax = axes[0]
    tt = d['task_test']
    rec = {(r['method'], r['sequential'], r['budget_per_image']): r for r in tt['records']}
    items = [
        ('退化首拍 (0次)' if zh else 'Degraded first (0)', tt['first_capture']['fn'], tt['first_capture']['fp']),
        ('单步·细节收益 (462次)' if zh else 'Single · Detail (462)', rec[('detail_value', False, 0.6)]['fn'], rec[('detail_value', False, 0.6)]['fp']),
        ('单步·任务收益 (462次)' if zh else 'Single · Task (462)', rec[('screening_value', False, 0.6)]['fn'], rec[('screening_value', False, 0.6)]['fp']),
        ('连续·细节收益 (462次)' if zh else 'Seq · Detail (462)', rec[('detail_value', True, 0.6)]['fn'], rec[('detail_value', True, 0.6)]['fp']),
        ('连续·任务收益 (462次)' if zh else 'Seq · Task (462)', rec[('screening_value', True, 0.6)]['fn'], rec[('screening_value', True, 0.6)]['fp']),
        ('无退化参考上限' if zh else 'Clean reference', tt['processed_reference']['fn'], tt['processed_reference']['fp']),
    ]
    y_pos = np.arange(len(items))[::-1]
    fns = [x[1] for x in items]
    fps = [x[2] for x in items]
    h = 0.56
    ax.barh(y_pos, fns, height=h, color=ORANGE, edgecolor='#ffffff', linewidth=1.2,
            label='漏判 FN（青光眼未检出）' if zh else 'Misses (FN)')
    ax.barh(y_pos, fps, left=fns, height=h, color=BLUE, edgecolor='#ffffff', linewidth=1.2,
            label='误报 FP' if zh else 'False Pos (FP)')
    for yp, fn, fp in zip(y_pos, fns, fps):
        tot = fn + fp
        ax.text(tot + 4, yp, f'{tot}  ({fn}/{fp})', va='center', ha='left', fontsize=7.8,
                fontweight='bold' if tot == 108 else 'normal', color=INK)
    ax.set_yticks(y_pos)
    ax.set_yticklabels([x[0] for x in items], fontsize=8.0, color=INK)
    ax.set_xlim(0, 290)
    ax.set_xlabel('分类错误数（总计 770 张）' if zh else 'Classification errors (N = 770)')
    ax.set_title('A. 留出测试重拍对比（AIROGS）' if zh else 'A. Active Retakes (AIROGS Test)', pad=8)
    style_ax(ax, 'x')
    ax.legend(frameon=False, fontsize=7.6, loc='lower right')

    # Panel B: Cost-sensitive retake tradeoff on 6,217 CoFe partial-fix (3,735 retakes)
    ax = axes[1]
    cs = [r for r in d['cost_sum']['records'] if r['domain'] == 'cofe_partial' and r['budget'] == 0.6]
    mem = sorted([r for r in cs if r['policy'].startswith('memory_cost')], key=lambda r: r['miss_weight'])
    sng = sorted([r for r in cs if r['policy'].startswith('single_cost')], key=lambda r: r['miss_weight'])

    ax.plot([r['fp'] for r in mem], [r['fn'] for r in mem], marker='o', markersize=7,
            markeredgecolor='#ffffff', markeredgewidth=1.4, lw=2.0, color=BLUE,
            label='证据融合＋代价动作' if zh else 'Evidence fusion + cost')
    ax.plot([r['fp'] for r in sng], [r['fn'] for r in sng], marker='s', markersize=6.5,
            markeredgecolor='#ffffff', markeredgewidth=1.4, lw=2.0, color=AQUA,
            label='最新单图＋代价动作' if zh else 'Latest view + cost')
    # Detail baseline on same fusion model (from multiview report: 542 FN / 862 FP = 1,404)
    ax.scatter([862], [542], marker='D', s=54, color=ORANGE, edgecolor='#ffffff', linewidth=1.2, zorder=5,
               label='融合＋细节动作 (1,404)' if zh else 'Fusion + detail (1,404)')
    for r, dx, dy, ha in zip(mem, [7, 8, 9], [2.8, 2.2, -0.5], ['left', 'left', 'left']):
        ax.text(r['fp'] + dx, r['fn'] + dy, f"w={r['miss_weight']} ({r['errors']:,})" if r['miss_weight'] == 1 else f"w={r['miss_weight']}",
                fontsize=7.5, color=INK, ha=ha, va='center')
    for r, dx, dy, ha in zip(sng, [-8, 8, 5], [-2.0, 2.5, 3.5], ['right', 'left', 'left']):
        ax.text(r['fp'] + dx, r['fn'] + dy, f"w={r['miss_weight']}", fontsize=7.3, color=MUTED, ha=ha, va='center')
    ax.set_xlabel('误报数 FP（转诊负担）' if zh else 'False positives FP (referral load)')
    ax.set_ylabel('漏判数 FN（失明风险）' if zh else 'Misses FN (blindness risk)')
    ax.set_xlim(790, 932)
    ax.set_ylim(510, 577)
    ax.set_title('B. 跨来源代价可控重拍（CoFe）' if zh else 'B. Cost-Tunable Retakes (CoFe, 6,217)', pad=8)
    style_ax(ax, 'both')
    ax.legend(frameon=True, facecolor='#ffffff', edgecolor='none', framealpha=0.92, fontsize=7.2, loc='lower left')

    # Panel C: Paired-degradation robust backbone (6,217 degraded first-shots, 0 retakes, thr=0.5)
    ax = axes[2]
    rr = {(r['domain'], r['policy']): r for r in d['robust_sum']['records']}
    doms = [('cofe_partial', 'CoFe 光学退化' if zh else 'CoFe optical'),
            ('arcnet_partial', 'ArcNet 持续混浊' if zh else 'ArcNet haze')]
    x = np.arange(len(doms))
    w = 0.34
    old_e = [rr[(k, 'old_05')]['errors'] for k, _ in doms]
    new_e = [rr[(k, 'robust_05')]['errors'] for k, _ in doms]
    old_a = [rr[(k, 'old_05')]['auc'] for k, _ in doms]
    new_a = [rr[(k, 'robust_05')]['auc'] for k, _ in doms]
    ax.bar(x - w / 2 - 0.03, old_e, width=w, color=GRAY, edgecolor='#ffffff', linewidth=1.2,
           label='旧主干 B0' if zh else 'Prior B0')
    ax.bar(x + w / 2 + 0.03, new_e, width=w, color=AQUA, edgecolor='#ffffff', linewidth=1.2,
           label='稳健 B0 (+600步)' if zh else 'Robust B0 (+600)')
    for i in range(len(doms)):
        ax.text(x[i] - w / 2 - 0.03, old_e[i] + 38, f'{old_e[i]:,}',
                ha='center', va='bottom', fontsize=7.6, color=MUTED)
        ax.text(x[i] + w / 2 + 0.03, new_e[i] + 38, f'{new_e[i]:,}\n({new_e[i]-old_e[i]})',
                ha='center', va='bottom', fontsize=7.5, fontweight='bold', color=INK)
        ax.text(x[i] - w / 2 - 0.03, old_e[i] - 110, f'AUC\n{old_a[i]:.3f}',
                ha='center', va='top', fontsize=7.0, fontweight='bold', color='#ffffff')
        ax.text(x[i] + w / 2 + 0.03, new_e[i] - 110, f'AUC\n{new_a[i]:.3f}',
                ha='center', va='top', fontsize=7.0, fontweight='bold', color='#ffffff')
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl in doms], fontsize=8.2, color=INK)
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylim(0, 2380)
    ax.set_ylabel('零加拍首拍错误数' if zh else 'Zero-retake first-shot errors')
    ax.set_title('C. 稳健主干零加拍收益' if zh else 'C. Robust Backbone (0 Retakes)', pad=8)
    style_ax(ax, 'y')
    ax.legend(frameon=False, fontsize=7.5, loc='upper left')

    fig.tight_layout(w_pad=1.8)
    fig.savefig(OUT / f'fig2-camera-stage.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def make_fig3(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    ev = d['ev']
    canon_ev = d['canon_ev']
    fig, axes = plt.subplots(1, 3, figsize=(11.4, 3.85), dpi=220,
                             gridspec_kw={'width_ratios': [1.05, 1.05, 1.0]})

    fracs = [0, 10, 20, 30, 50, 60, 100]
    frac_vals = [0, 0.1, 0.2, 0.3, 0.5, 0.6, 1.0]

    for panel_idx, (scope, df, title) in enumerate([
        ('publication_evaluation', d['pub'], 'A. 扩展评价（6,217 张，18 来源）' if zh else 'A. Expansion Scope (6,217, 18 sources)'),
        ('disease_evaluation', d['dis'], 'B. 疾病评价（6,965 张，17 来源）' if zh else 'B. Disease Scope (6,965, 17 sources)'),
    ]):
        ax = axes[panel_idx]
        ids = df.ei.to_numpy()
        y = df.label.to_numpy()
        p0, pn, pl = ev['primary'][ids], ev['native'][ids], ev['low'][ids]
        order = np.argsort(np.abs(p0 - 0.5), kind='stable')

        nat_u, low_u = [], []
        for f in frac_vals:
            k = int(np.ceil(f * len(ids)))
            sel = order[:k]
            on = p0.copy(); on[sel] = pn[sel]
            ol = p0.copy(); ol[sel] = pl[sel]
            nat_u.append(int(((on > 0.5) != y).sum()))
            low_u.append(int(((ol > 0.5) != y).sum()))

        # Learned GBDT request-value curve from evaluation-summary.json
        gbdt_map = {r['fraction']: r['errors'] for r in canon_ev['totals']
                    if r['scope'] == scope and r['policy'] == 'native_task_value'}
        gbdt_curve = [gbdt_map[f] for f in frac_vals]
        gp_err = next(r['errors'] for r in canon_ev['totals']
                      if r['scope'] == scope and r['policy'] == 'global_secondary_task_value' and r['fraction'] == 1)

        ax.plot(fracs, gbdt_curve, marker='^', markersize=5.8, markeredgecolor='#ffffff', markeredgewidth=1.0,
                lw=1.8, color=YELLOW, label='学习型价值树（GBDT）' if zh else 'Learned value GBDT')
        ax.plot(fracs, low_u, marker='s', markersize=5.8, markeredgecolor='#ffffff', markeredgewidth=1.0,
                lw=2.0, color=ORANGE, label='不确定度·低分局部（0包）' if zh else 'Uncertainty · Thumbnail (0 pkts)')
        ax.plot(fracs, nat_u, marker='o', markersize=6.2, markeredgecolor='#ffffff', markeredgewidth=1.1,
                lw=2.2, color=BLUE, label='不确定度·原生局部' if zh else 'Uncertainty · Native')
        ax.axhline(gp_err, color=AQUA, lw=1.6, ls=':', label=f"双全图缩略图基线 ({gp_err:,})" if zh else f"2-model global 320px ({gp_err:,})")
        ax.axvline(30, color=MUTED, lw=1.1, ls='--')

        # Selective endpoint/30% callouts
        ax.annotate(f'30%: {nat_u[3]:,}\n(0差异)' if zh else f'30%: {nat_u[3]:,}\n(0 diffs)',
                    xy=(30, nat_u[3]), xytext=(43, nat_u[3] - (11 if panel_idx == 0 else 8)),
                    fontsize=7.6, fontweight='bold', color=INK,
                    arrowprops=dict(arrowstyle='->', color=BLUE, lw=0.9))
        ax.text(32, low_u[3] + (3.2 if panel_idx == 0 else 2.6), f'{low_u[3]:,}', fontsize=7.5, color=INK)
        ax.text(32, gbdt_curve[3] + (3.0 if panel_idx == 0 else 2.2), f'{gbdt_curve[3]:,}', fontsize=7.5, color=MUTED)

        ax.set_xlabel('追加局部调用比例（%）' if zh else 'Additional local R50 calls (%)')
        if panel_idx == 0:
            ax.set_ylabel('分类错误数（阈值 0.5）' if zh else 'Classification errors (thr = 0.5)')
        ax.set_xlim(-3, 104)
        ax.set_ylim(1152, 1255) if panel_idx == 0 else ax.set_ylim(783, 868)
        ax.set_title(title, pad=8)
        style_ax(ax, 'y')
        ax.legend(frameon=True, facecolor='#ffffff', edgecolor='none', framealpha=0.94, fontsize=7.0, loc='upper right')

    # Panel C: Bounded residual update mechanism (Disease 6,965)
    ax = axes[2]
    df = d['dis']
    ids = df.ei.to_numpy()
    p0, pn = ev['primary'][ids], ev['native'][ids]
    z0 = np.abs(logits(p0))
    dn = np.abs(logits(pn) - logits(p0))
    order = np.argsort(np.abs(p0 - 0.5), kind='stable')
    rank_pct = np.empty(len(ids))
    rank_pct[order] = np.arange(1, len(ids) + 1) / len(ids) * 100.0
    flipped = (pn > 0.5) != (p0 > 0.5)

    # Sort by rank for clean curve of |z0|
    pct_grid = np.linspace(0.5, 100, 200)
    z0_sorted = z0[order]
    z0_curve = np.interp(pct_grid, np.arange(1, len(ids) + 1) / len(ids) * 100.0, z0_sorted)

    q99 = float(np.quantile(dn, 0.99))
    ax.axhspan(0, q99, color=BG_BLUE, alpha=0.85, zorder=0)
    ax.axhline(q99, color=BLUE, lw=1.0, ls=':', zorder=1)
    ax.plot(pct_grid, z0_curve, color=GRAY, lw=2.0, zorder=2,
            label='全图把握度 $|z_0|$' if zh else 'Global confidence $|z_0|$')
    ax.scatter(rank_pct[flipped], z0[flipped], s=18, color=BLUE, alpha=0.85,
               edgecolor='#ffffff', linewidth=0.4, zorder=4,
               label='实际翻转分类病例 (172例)' if zh else 'Flipped cases (n=172)')
    ax.axvline(30, color=MUTED, lw=1.1, ls='--', zorder=3)
    max_flip_pct = rank_pct[flipped].max()
    ax.annotate(f'全部翻转止于 {max_flip_pct:.1f}%\n(扩展集 29.1%)' if zh else f'All flips ≤ {max_flip_pct:.1f}%\n(Exp: 29.1%)',
                xy=(max_flip_pct, 1.9), xytext=(42, 1.05), fontsize=7.5, fontweight='bold', color=INK,
                arrowprops=dict(arrowstyle='->', color=BLUE, lw=0.9))
    ax.text(98, q99 + 0.15, f'99% $|\\Delta_\\theta| \\leq {q99:.2f}$',
            ha='right', va='bottom', fontsize=7.3, color=MUTED)
    ax.set_xlabel('按全图不确定度排序百分位（%）' if zh else 'Uncertainty rank percentile (%)')
    ax.set_ylabel('全图对数几率绝对值 $|z_0|$' if zh else 'Global logit margin $|z_0|$')
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 7.2)
    ax.set_title('C. 机制：有界残差解释 30% 等价' if zh else 'C. Mechanism: Bounded Update', pad=8)
    style_ax(ax, 'y')
    ax.legend(frameon=False, fontsize=7.2, loc='upper left')

    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / f'fig3-sparse-and-mechanism.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def make_fig4(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    ev = d['ev']
    ex = d['example_meta']
    fig = plt.figure(figsize=(11.2, 4.15), dpi=220)
    gs = fig.add_gridspec(2, 5, width_ratios=[1, 1, 1, 0.18, 1.85], height_ratios=[1, 1], wspace=0.14, hspace=0.45)

    # Left: 3 fundus images spanning both rows
    img_specs = [
        ('example-global.png',
         '1. 320px 缩略图\n共享全图 $p_0$ = 0.593 (阳性)' if zh else '1. 320px Thumbnail\nGlobal $p_0$ = 0.593 (+)',
         '原图 2576×1934\n缩略图视盘 ≈ 57 px' if zh else 'Source 2576×1934\nThumb disc ≈ 57 px'),
        ('example-low.png',
         '2. 缩略图局部放大\n低分局部 $p$ = 0.495 (漏判!)' if zh else '2. Thumbnail Crop\nLow-res $p$ = 0.495 (Miss!)',
         '放大模糊导致误转阴\n0 新增字节' if zh else 'Upsample blur flips call\n0 extra bytes'),
        ('example-native.png',
         '3. 原生视盘局部包\n原生局部 $p$ = 0.532 (纠回!)' if zh else '3. Native Disc Crop\nNative $p$ = 0.532 (Fixed!)',
         '原图视盘 ≈ 462 px\n血管与盘缘边界恢复' if zh else 'Native disc ≈ 462 px\nVessels & rim restored'),
    ]
    for i, (fn, title, cap) in enumerate(img_specs):
        ax = fig.add_subplot(gs[:, i])
        with Image.open(EXAMPLE_DIR / fn) as im:
            ax.imshow(im)
        ax.set_title(title, fontsize=8.3, pad=6)
        ax.set_xlabel(cap, fontsize=7.5, color=MUTED, labelpad=4)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color(BLUE if i == 2 else (ORANGE if i == 1 else AXIS))
            sp.set_linewidth(1.8 if i > 0 else 0.9)

    # Top-right: Sensitivity at 95% specificity (clinical metric)
    ax_s = fig.add_subplot(gs[0, 4])
    pub_y = d['pub'].label.to_numpy(); pub_i = d['pub'].ei.to_numpy()
    dis_y = d['dis'].label.to_numpy(); dis_i = d['dis'].ei.to_numpy()
    # Sparse 30% native vectors
    def sparse30(ids):
        p0, pn = ev['primary'][ids], ev['native'][ids]
        out = p0.copy()
        sel = np.argsort(np.abs(p0 - 0.5), kind='stable')[:int(np.ceil(0.3 * len(ids)))]
        out[sel] = pn[sel]
        return out

    s95_dis = [
        sens_at_spec(dis_y, ev['primary'][dis_i], 0.95) * 100,
        sens_at_spec(dis_y, ev['low'][dis_i], 0.95) * 100,
        sens_at_spec(dis_y, sparse30(dis_i), 0.95) * 100,
        sens_at_spec(dis_y, ev['native'][dis_i], 0.95) * 100,
    ]
    s95_pub = [
        sens_at_spec(pub_y, ev['primary'][pub_i], 0.95) * 100,
        sens_at_spec(pub_y, ev['low'][pub_i], 0.95) * 100,
        sens_at_spec(pub_y, sparse30(pub_i), 0.95) * 100,
        sens_at_spec(pub_y, ev['native'][pub_i], 0.95) * 100,
    ]
    x = np.arange(4)
    w = 0.34
    ax_s.bar(x - w / 2 - 0.02, s95_dis, width=w, color=BLUE, edgecolor='#ffffff', lw=1.0,
             label='疾病评价 (6,965)' if zh else 'Disease (6,965)')
    ax_s.bar(x + w / 2 + 0.02, s95_pub, width=w, color=AQUA, edgecolor='#ffffff', lw=1.0,
             label='扩展评价 (6,217)' if zh else 'Expansion (6,217)')
    for i in range(4):
        ax_s.text(x[i] - w / 2 - 0.02, s95_dis[i] + 1.0, f'{s95_dis[i]:.1f}', ha='center', va='bottom', fontsize=7.0, color=INK)
        ax_s.text(x[i] + w / 2 + 0.02, s95_pub[i] + 1.0, f'{s95_pub[i]:.1f}', ha='center', va='bottom', fontsize=7.0, color=MUTED)
    ax_s.set_xticks(x)
    ax_s.set_xticklabels(['全图' if zh else 'Global', '低分局部' if zh else 'Thumb',
                          '30%原生' if zh else '30% Nat', '全量原生' if zh else 'All Nat'], fontsize=7.6, color=INK)
    ax_s.set_ylim(48, 88)
    ax_s.set_ylabel('灵敏度 (%)' if zh else 'Sens. (%)')
    ax_s.set_title('A. 95% 特异度下的临床检出率' if zh else 'A. Sensitivity at 95% Specificity', fontsize=9.0, pad=5)
    style_ax(ax_s, 'y')
    ax_s.legend(frameon=True, facecolor='#ffffff', edgecolor='none', framealpha=0.92, fontsize=6.9, loc='upper right', ncol=2)

    # Bottom-right: Fixed 0.5 threshold FN vs FP shift (Disease 6,965)
    ax_f = fig.add_subplot(gs[1, 4])
    cats = ['全图\n$z_0$' if zh else 'Global\n$z_0$',
            '30%低分\n(0包)' if zh else '30% Low\n(0 pkts)',
            '30%原生\n(1,707包)' if zh else '30% Nat\n(1,707)']
    fns = [354, 384, 358]
    fps = [500, 435, 444]
    x2 = np.arange(3)
    ax_f.bar(x2 - w / 2 - 0.02, fns, width=w, color=ORANGE, edgecolor='#ffffff', lw=1.0,
             label='漏判 FN' if zh else 'Misses (FN)')
    ax_f.bar(x2 + w / 2 + 0.02, fps, width=w, color=BLUE, edgecolor='#ffffff', lw=1.0,
             label='误报 FP' if zh else 'False Pos (FP)')
    for i in range(3):
        ax_f.text(x2[i] - w / 2 - 0.02, fns[i] + 10, f'{fns[i]}', ha='center', va='bottom', fontsize=7.4, color=INK)
        ax_f.text(x2[i] + w / 2 + 0.02, fps[i] + 10, f'{fps[i]}', ha='center', va='bottom', fontsize=7.4, color=INK)
    ax_f.set_xticks(x2)
    ax_f.set_xticklabels(cats, fontsize=7.6, color=INK)
    ax_f.set_ylim(0, 610)
    ax_f.set_ylabel('例数（疾病评价）' if zh else 'Cases (Disease)')
    ax_f.set_title('B. 固定 0.5 阈值下的漏判与误报' if zh else 'B. Misses vs False Positives (thr=0.5)', fontsize=9.0, pad=5)
    style_ax(ax_f, 'y')
    ax_f.legend(frameon=False, fontsize=7.0, loc='upper right', ncol=2)

    fig.suptitle('真实阳性案例（PAPILA）与临床指标权衡：为何阈值 0.5 之外还需看高特异度灵敏度'
                 if zh else
                 'PAPILA Positive Example & Clinical Tradeoff: Native Pixels Reverse Blur-Induced Misses',
                 fontsize=10.2, fontweight='bold', y=1.01, color=INK)
    fig.savefig(OUT / f'fig4-example-and-clinical.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def make_fig5(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    ev = d['ev']
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.45), dpi=220,
                             gridspec_kw={'width_ratios': [1.0, 1.25]})

    # Panel A: Stratum decomposition of error changes on BOTH scopes
    ax = axes[0]
    strata_rows = []
    for sc_lbl, df in [('扩展' if zh else 'Exp', d['pub']), ('疾病' if zh else 'Dis', d['dis'])]:
        ids = df.ei.to_numpy(); y = df.label.to_numpy()
        p0, pl, pn = ev['primary'][ids], ev['low'][ids], ev['native'][ids]
        side = np.maximum(df.original_width.to_numpy(), df.original_height.to_numpy())
        eq = (df.box_320 == '[0, 0, 320, 320]').to_numpy()
        for nm, m in [
            (f'{sc_lbl}·全幅回退 (0新像素)' if zh else f'{sc_lbl} · Full-field fallback', eq),
            (f'{sc_lbl}·低分原图 (<1000px)' if zh else f'{sc_lbl} · Low-res (<1000px)', (side < 1000) & (~eq)),
            (f'{sc_lbl}·高分原图 (≥1000px)' if zh else f'{sc_lbl} · High-res (≥1000px)', (side >= 1000) & (~eq)),
        ]:
            e0 = int(((p0[m] > 0.5) != y[m]).sum())
            el = int(((pl[m] > 0.5) != y[m]).sum())
            en = int(((pn[m] > 0.5) != y[m]).sum())
            strata_rows.append((f'{nm}\n(n={int(m.sum()):,})', en - e0, en - el))

    yp = np.arange(len(strata_rows))[::-1]
    h = 0.34
    d_glob = [r[1] for r in strata_rows]
    d_low = [r[2] for r in strata_rows]
    ax.barh(yp + h / 2 + 0.02, d_glob, height=h, color=BLUE, edgecolor='#ffffff', lw=1.0,
            label='原生局部 − 共享全图' if zh else 'Native − Shared Global')
    ax.barh(yp - h / 2 - 0.02, d_low, height=h, color=ORANGE, edgecolor='#ffffff', lw=1.0,
            label='原生局部 − 低分局部' if zh else 'Native − Thumbnail Local')
    ax.axvline(0, color=INK, lw=0.9)
    ax.axhline(2.5, color=AXIS, lw=0.8, ls='--')
    for y_i, dg, dl in zip(yp, d_glob, d_low):
        ax.text(dg + (-1.5 if dg <= 0 else 1.5), y_i + h / 2 + 0.02, f'{dg:+d}',
                va='center', ha='right' if dg <= 0 else 'left', fontsize=7.6, fontweight='bold', color=INK)
        ax.text(dl + (-1.5 if dl <= 0 else 1.5), y_i - h / 2 - 0.02, f'{dl:+d}',
                va='center', ha='right' if dl <= 0 else 'left', fontsize=7.6, color=MUTED)
    ax.set_yticks(yp)
    ax.set_yticklabels([r[0] for r in strata_rows], fontsize=7.7, color=INK)
    ax.set_xlim(-57, 16)
    ax.set_xlabel('分类错误变化（负值 = 改善）' if zh else 'Error change (negative = fewer errors)')
    ax.set_title('A. 机制拆解：增益从何而来？' if zh else 'A. Mechanism: Where Do Gains Come From?', pad=24)
    style_ax(ax, 'x')
    ax.legend(frameon=False, fontsize=7.3, bbox_to_anchor=(0.5, 1.01), loc='lower center', ncol=2)

    # Panel B: Per-source clean AUROC + Native-Global / Native-Low on Expansion (13 major sources >= 60 imgs)
    ax = axes[1]
    pub = d['pub'].copy()
    ids = pub.ei.to_numpy()
    pub['p0'] = ev['primary'][ids]; pub['pl'] = ev['low'][ids]; pub['pn'] = ev['native'][ids]
    pub['side'] = np.maximum(pub.original_width, pub.original_height)
    pub['eq'] = (pub.box_320 == '[0, 0, 320, 320]')

    src_rows = []
    for src, g in pub.groupby('source'):
        if len(g) < 60:
            continue
        y = g.label.to_numpy()
        auc = roc_auc_score(y, g.pn) if len(np.unique(y)) == 2 else np.nan
        en_e0 = int(((g.pn > 0.5) != y).sum()) - int(((g.p0 > 0.5) != y).sum())
        en_el = int(((g.pn > 0.5) != y).sum()) - int(((g.pl > 0.5) != y).sum())
        src_rows.append(dict(name=SHORT_SRC.get(src, src), n=len(g), med=int(g['side'].median()),
                             eq_pct=g['eq'].mean() * 100, auc=auc, dg=en_e0, dl=en_el))
    # Sort by AUROC ascending so the G1020 mirror anomaly & ACRIMA/RIM-ONE stand out cleanly
    src_df = pd.DataFrame(src_rows).sort_values('med', ascending=True).reset_index(drop=True)
    y2 = np.arange(len(src_df))
    colors = [RED if (pd.notna(r.auc) and r.auc < 0.6) else (ORANGE if r.eq_pct > 50 else BLUE)
              for r in src_df.itertuples()]
    aucs_plot = [r.auc if pd.notna(r.auc) else 0 for r in src_df.itertuples()]
    valid_mask = src_df.auc.notna().to_numpy()

    for i, r in enumerate(src_df.itertuples()):
        if pd.notna(r.auc):
            ax.barh(i, r.auc, height=0.58, color=colors[i], edgecolor='#ffffff', lw=1.0)
            note = f'{r.auc:.3f}  |  Δ全图 {r.dg:+d}, Δ低分 {r.dl:+d}' if zh else f'{r.auc:.3f}  |  vs Glob {r.dg:+d}, vs Low {r.dl:+d}'
            if r.eq_pct > 50:
                note += (f'  (回退{r.eq_pct:.0f}%)' if zh else f'  (FB {r.eq_pct:.0f}%)')
            elif r.auc < 0.6:
                note += ('  [零样本近随机]' if zh else '  [near-random]')
            ax.text(r.auc + 0.015, i, note, va='center', ha='left', fontsize=7.2,
                    fontweight='bold' if (r.auc < 0.6 or abs(r.dg) >= 12 or abs(r.dl) >= 8) else 'normal',
                    color=INK)
        else:
            ax.text(0.03, i, (f'全阳性队列 (n={r.n})  |  Δ全图 {r.dg:+d}, Δ低分 {r.dl:+d}'
                              if zh else f'All-positive (n={r.n})  |  vs Glob {r.dg:+d}, vs Low {r.dl:+d}'),
                    va='center', ha='left', fontsize=7.2, color=MUTED,
                    bbox=dict(boxstyle='round,pad=0.12', facecolor='#ffffff', edgecolor='none', alpha=0.92), zorder=4)

    ax.axvline(0.5, color=MUTED, lw=0.9, ls='--', zorder=1)
    ax.set_yticks(y2)
    ax.set_yticklabels([f'{r.name} ({r.med}px)' for r in src_df.itertuples()], fontsize=7.7, color=INK)
    ax.set_xlim(0, 1.66)
    ax.set_xticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xlabel('干净原图原生判读 AUROC（按原图分辨率排序）' if zh else 'Clean Native AUROC (sorted by source resolution)')
    ax.set_title('B. 13 个主要来源的 AUROC 与错误变化' if zh else 'B. Per-Source AUROC & Error Deltas (Expansion)', pad=24)
    style_ax(ax, 'x')
    from matplotlib.patches import Patch
    ax.legend(handles=[
        Patch(facecolor=BLUE, label='常规全幅来源' if zh else 'Standard full-field'),
        Patch(facecolor=ORANGE, label='预裁剪/高回退 (>50%)' if zh else 'Pre-cropped / >50% FB'),
        Patch(facecolor=RED, label='G1020 镜像 (0.504)' if zh else 'G1020 mirror (0.504)'),
    ], frameon=False, fontsize=7.0, bbox_to_anchor=(0.5, 1.01), loc='lower center', ncol=3)

    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / f'fig5-mechanistic-audit.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def make_fig6(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.75), dpi=220,
                             gridspec_kw={'width_ratios': [1.05, 1.15]})

    # Panel A: Conditional-head validation curve (single series -> NO legend box!)
    ax = axes[0]
    curve = d['canon_trn']['curve']
    upd = [r['update'] for r in curve]
    bri = [r['validation_brier'] for r in curve]
    sel_u = d['canon_trn']['selected_updates']
    sel_b = next(r['validation_brier'] for r in curve if r['update'] == sel_u)
    fin_u = d['canon_trn']['final_updates']
    fin_b = curve[-1]['validation_brier']

    ax.plot(upd, bri, marker='o', markersize=6.5, markeredgecolor='#ffffff', markeredgewidth=1.2,
            lw=2.2, color=BLUE, zorder=3)
    ax.axvline(sel_u, color=MUTED, lw=1.1, ls='--', zorder=2)
    ax.scatter([sel_u], [sel_b], s=85, color=AQUA, edgecolor='#ffffff', linewidth=1.6, zorder=4)
    ax.annotate(f'选中第 {sel_u} 步\nBrier = {sel_b:.4f}' if zh else f'Selected update {sel_u}\nBrier = {sel_b:.4f}',
                xy=(sel_u, sel_b), xytext=(sel_u + 160, sel_b - 0.00005),
                fontsize=7.8, fontweight='bold', color=INK,
                arrowprops=dict(arrowstyle='->', color=AQUA, lw=1.1))
    ax.annotate(f'最终第 {fin_u} 步\n{fin_b:.4f}' if zh else f'Final update {fin_u}\n{fin_b:.4f}',
                xy=(fin_u, fin_b), xytext=(fin_u - 330, fin_b + 0.00028),
                fontsize=7.6, color=MUTED,
                arrowprops=dict(arrowstyle='->', color=MUTED, lw=0.9))
    ax.set_xlabel('条件诊断头更新次数（15,480 训练图）' if zh else 'Conditional-head updates (15,480 train images)')
    ax.set_ylabel('验证集平均 Brier（2,046 图，越低越好）' if zh else 'Validation mean Brier (2,046 imgs, lower better)')
    ax.set_ylim(0.05875, 0.06065)
    ax.set_title('A. 条件更新头验证曲线（选中 vs 最终权重）' if zh else 'A. Validation Curve: Selected vs. Final Checkpoint', pad=8)
    style_ax(ax, 'both')

    # Panel B: Resource reduction summary (Compute + Raw RGB + Compressed JPEG-85 on High-Res)
    ax = axes[1]
    act = {r['scope']: r for r in d['canon_act']['records']}
    bw = d['bw']
    rows = [
        ('高分临床原图传输\n(JPEG-85, ≥1500px)' if zh else 'High-res clinical upload\n(JPEG-85, ≥1500px)',
         bw['jpeg_reduction_pct'],
         f"{bw['orig_mean_kb']:.0f} → {bw['sparse30_mean_kb']:.1f} KiB/眼" if zh else f"{bw['orig_mean_kb']:.0f} → {bw['sparse30_mean_kb']:.1f} KiB/eye",
         AQUA),
        ('扩展评价原生数据包\n(含同规则全幅复用)' if zh else 'Expansion native packets\n(same reuse rule)',
         100 * (1 - act['publication_evaluation']['actual_native_packets'] / act['publication_evaluation']['full_native_packets_after_same_equivalence_rule']),
         f"{act['publication_evaluation']['full_native_packets_after_same_equivalence_rule']:,} → {act['publication_evaluation']['actual_native_packets']:,}",
         BLUE),
        ('疾病评价原生数据包\n(含同规则全幅复用)' if zh else 'Disease native packets\n(same reuse rule)',
         100 * (1 - act['disease_evaluation']['actual_native_packets'] / act['disease_evaluation']['full_native_packets_after_same_equivalence_rule']),
         f"{act['disease_evaluation']['full_native_packets_after_same_equivalence_rule']:,} → {act['disease_evaluation']['actual_native_packets']:,}",
         BLUE),
        ('追加局部模型调用\n(扩展 / 疾病两队列)' if zh else 'Additional R50 calls\n(Exp / Disease)',
         100 * (1 - act['publication_evaluation']['actual_patient_r50_calls'] / act['publication_evaluation']['full_r50_calls']),
         '6,217→1,866 / 6,965→2,090',
         ORANGE),
    ]
    yp = np.arange(len(rows))[::-1]
    vals = [r[1] for r in rows]
    cols = [r[3] for r in rows]
    # Track bars (100% reference) + filled savings bars
    ax.barh(yp, [100] * len(rows), height=0.52, color=BG_NEUTRAL, edgecolor='none', zorder=1)
    ax.barh(yp, vals, height=0.52, color=cols, edgecolor='#ffffff', lw=1.0, zorder=2)
    for y_i, v, detail in zip(yp, vals, [r[2] for r in rows]):
        ax.text(v - 2.5, y_i, f'−{v:.1f}%', va='center', ha='right', fontsize=8.4,
                fontweight='bold', color='#ffffff', zorder=3)
        ax.text(102.5, y_i, detail, va='center', ha='left', fontsize=7.5, color=INK, zorder=3)
    ax.set_yticks(yp)
    ax.set_yticklabels([r[0] for r in rows], fontsize=7.8, color=INK)
    ax.set_xlim(0, 152)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(['0%', '25%', '50%', '75%', '100%'])
    ax.set_xlabel('相对全量原生读取的资源节约比例（分类逐图零差异）' if zh else 'Resource saved vs. all-native reading (0 binary diffs)')
    ax.set_title('B. 实际执行验证的算力与通信节约' if zh else 'B. Verified Compute & Bandwidth Savings', pad=8)
    style_ax(ax, 'x')

    fig.tight_layout(w_pad=1.8)
    fig.savefig(OUT / f'fig6-training-and-resources.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def render_pdfs():
    import pymupdf
    build = ROOT / '.build/progress_overview_20261202'
    build.mkdir(parents=True, exist_ok=True)
    records = {}
    for lang in ['zh', 'en']:
        stem = f'progress-overview.{lang}'
        md = OUT / f'{stem}.md'
        tex = OUT / f'{stem}.tex'
        subprocess.run([
            'pandoc', str(md), '-s', '-t', 'latex', '-o', str(tex),
            '-V', 'mainfont=Cambria',
            '-V', 'CJKmainfont=Microsoft YaHei',
            '-V', 'monofont=Consolas',
            '-V', 'fontsize=9.5pt',
            '-V', 'geometry:margin=0.55in',
            '-V', 'colorlinks=true',
            '--columns=120',
        ], cwd=OUT, check=True, capture_output=True)
        content = tex.read_text(encoding='utf-8')
        content = content.replace('\\begin{figure}', '\\begin{figure}[H]')
        content = content.replace('width=0.99\\linewidth', 'width=0.94\\linewidth')
        extra_preamble = (
            '\\usepackage{float}\n'
            '\\usepackage{needspace}\n'
            '\\setCJKmonofont{Microsoft YaHei}\n'
            '\\setlength{\\tabcolsep}{3.4pt}\n'
            '\\renewcommand{\\arraystretch}{1.10}\n'
            '\\setlength{\\LTpre}{4pt}\n'
            '\\setlength{\\LTpost}{4pt}\n'
            '\\setlength{\\intextsep}{6pt}\n'
            '\\setlength{\\parskip}{3.8pt plus 1.2pt minus 0.8pt}\n'
            + ('\\renewcommand{\\figurename}{图}\n' if lang == 'zh' else '')
        )
        content = content.replace('\\begin{document}', extra_preamble + '\\begin{document}')
        content = content.replace('\\subsection{', '\\needspace{12\\baselineskip}\n\\subsection{')
        content = content.replace('\\subsubsection{', '\\needspace{11\\baselineskip}\n\\subsubsection{')
        # Slightly smaller font inside wide longtables to prevent overfull boxes
        content = content.replace('\\begin{longtable}', '{\\footnotesize\n\\begin{longtable}')
        content = content.replace('\\end{longtable}', '\\end{longtable}\n}')
        tex.write_text(content, encoding='utf-8')
        for it in range(2):
            proc = subprocess.run(
                ['xelatex', '-interaction=nonstopmode', '-halt-on-error', f'-output-directory={build}', str(tex)],
                cwd=OUT, capture_output=True,
            )
            (build / f'{stem}-build{it}.log').write_bytes(proc.stdout + proc.stderr)
            if proc.returncode != 0:
                print(proc.stdout.decode('utf-8', errors='replace')[-2500:])
                print(proc.stderr.decode('utf-8', errors='replace')[-1000:])
                proc.check_returncode()
        shutil.copyfile(build / f'{stem}.pdf', OUT / f'{stem}.pdf')
        pages = []
        with pymupdf.open(OUT / f'{stem}.pdf') as doc:
            for i, page in enumerate(doc):
                assert page.get_text().strip(), f'Empty page {i+1} in {stem}.pdf'
                p = build / f'page-{lang}-{i+1:02d}.png'
                page.get_pixmap(matrix=pymupdf.Matrix(1.6, 1.6)).save(p)
                pages.append(str(p))
        log_txt = (build / f'{stem}-build1.log').read_text(errors='replace')
        records[lang] = dict(
            pages=len(pages),
            overfull_boxes=log_txt.count('Overfull \\hbox'),
            missing_characters=log_txt.count('Missing character'),
            page_images=pages,
        )
    (build / 'render-verification.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
    print(json.dumps(records, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--render-only', action='store_true')
    parser.add_argument('--skip-render', action='store_true')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.render_only:
        d = load_all_data()
        for lang in ['zh', 'en']:
            make_fig1(d, lang)
            make_fig2(d, lang)
            make_fig3(d, lang)
            make_fig4(d, lang)
            make_fig5(d, lang)
            make_fig6(d, lang)
        meta = dict(
            bandwidth_highres_sample=d['bw'],
            selected_head_update=d['canon_trn']['selected_updates'],
            final_head_update=d['canon_trn']['final_updates'],
            figures=[f'fig{i}-{slug}.{lang}.png'
                     for i, slug in [(1, 'system-overview'), (2, 'camera-stage'), (3, 'sparse-and-mechanism'),
                                     (4, 'example-and-clinical'), (5, 'mechanistic-audit'), (6, 'training-and-resources')]
                     for lang in ['zh', 'en']],
        )
        (OUT / 'figure-data.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
        print('Generated 12 bilingual figures in', OUT)
    if not args.skip_render:
        render_pdfs()


if __name__ == '__main__':
    main()
