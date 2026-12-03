"""Generate bilingual figures, LaTeX, and PDFs for the 2026-12-02 certifiable
bounded-residual and zero-upload screening follow-up study.
"""
import argparse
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
import numpy as np
import pandas as pd

RUN = ROOT / 'runs/certifiable_resdisc_20261202'
OUT = ROOT / 'docs/progress/2026-12-02/certifiable-zero-upload'

# Validated dataviz light palette (passed validate_palette.js on #ffffff)
BLUE = '#257de0'     # Slot 1: Field-Adaptive / Native / Primary proposed
ORANGE = '#f47230'   # Slot 2: ResDisc Low / Comparator
AQUA = '#00b894'     # Slot 3: ResGlobal-320 (Zero-Upload Full-Field)
YELLOW = '#f2a600'   # Slot 4: Legacy Global Pair / Sharpness baseline
GRAY = '#7b8494'     # De-emphasis: Global B0 baseline
RED = '#dc3c3d'      # Status: prior canon 1.25x degradation / alert
INK = '#191919'
MUTED = '#666666'
GRID = '#e7e7e7'
AXIS = '#c2c2c2'
BG_LIGHT = '#f4f6f8'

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
}


def setup_rc(lang):
    zh = lang == 'zh'
    plt.rcParams.update({
        'font.family': ['Microsoft YaHei', 'DejaVu Sans'] if zh else ['DejaVu Sans'],
        'mathtext.fontset': 'dejavusans',
        'font.size': 8.8,
        'axes.titlesize': 9.8,
        'axes.titleweight': 'bold',
        'axes.labelsize': 8.8,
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


def load_data():
    ev = json.loads((RUN / 'evaluation-summary.json').read_text(encoding='utf-8'))
    fa = json.loads((RUN / 'field-adaptive-zero-upload-summary.json').read_text(encoding='utf-8'))
    rd_tr = json.loads((RUN / 'resdisc/training-summary.json').read_text(encoding='utf-8'))
    rg_tr = json.loads((RUN / 'resglobal/training-summary.json').read_text(encoding='utf-8'))
    sb = pd.read_csv(RUN / 'source-breakdown.csv')
    uni = json.loads((RUN / 'unified_stage12/unified-summary.json').read_text(encoding='utf-8'))
    return dict(ev=ev, fa=fa, rd_tr=rd_tr, rg_tr=rg_tr, sb=sb, uni=uni)


def make_fig1(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    ev = d['ev']
    fa = { (r['scope'], r['thr_rule']): r for r in d['fa'] }

    fig, axes = plt.subplots(1, 3, figsize=(11.4, 3.95), dpi=220,
                             gridspec_kw={'width_ratios': [1.25, 1.0, 0.95]})

    # Panel A: Unconfounded Stratum AUROC on Disease Evaluation (6,965)
    ax = axes[0]
    def get_auc(scope, strat, model):
        return next(r['auc'] for r in ev['stratum_results']
                    if r['scope'] == scope and r['stratum'] == strat and r['model'] == model and r['thr_rule'] == 'thr_05')

    strata = [
        ('HIRES_CLINICAL', '高分临床全幅\n(≥1000px, n=2,453)' if zh else 'High-res full-field\n(≥1000px, n=2,453)'),
        ('LOWRES_FULLFIELD', '低分全幅筛查\n(<1000px, n=3,749)' if zh else 'Low-res full-field\n(<1000px, n=3,749)'),
        ('FALLBACK_PRECROP', '预裁剪/回退\n(ACRIMA等, n=763)' if zh else 'Pre-cropped/FB\n(ACRIMA, n=763)'),
    ]
    models = [
        ('global_b0', '稳健全图 B0' if zh else 'Global B0', GRAY),
        ('resglobal_320', 'ResGlobal-320 (0B)' if zh else 'ResGlobal-320 (0B)', AQUA),
        ('resdisc_low', 'ResDisc 低分 (0B)' if zh else 'ResDisc Low (0B)', ORANGE),
        ('resdisc_native', 'ResDisc 原生' if zh else 'ResDisc Native', BLUE),
    ]
    y = np.arange(len(strata))[::-1]
    h = 0.18
    offs = [1.5 * h, 0.5 * h, -0.5 * h, -1.5 * h]
    for (mk, ml, col), off in zip(models, offs):
        vals = [get_auc('disease_evaluation', sk, mk) for sk, _ in strata]
        ax.barh(y + off, vals, height=h * 0.92, color=col, edgecolor='#ffffff', lw=0.8, label=ml)
        for yi, v in zip(y, vals):
            if mk in ('global_b0', 'resglobal_320', 'resdisc_native'):
                ax.text(v + 0.003, yi + off, f'{v:.3f}', va='center', ha='left', fontsize=6.8,
                        fontweight='bold' if ((yi == 2 and mk == 'resglobal_320') or (yi == 0 and mk == 'resdisc_native') or (yi == 1 and mk == 'resglobal_320')) else 'normal',
                        color=INK if mk != 'global_b0' else MUTED)
    ax.set_yticks(y)
    ax.set_yticklabels([lbl for _, lbl in strata], fontsize=7.8, color=INK)
    ax.set_xlim(0.76, 1.035)
    ax.set_xlabel('疾病评价 AUROC（按图像类型分层拆解）' if zh else 'Disease Evaluation AUROC by stratum')
    ax.set_title('A. 分层拆解：零补传等价与视野互补' if zh else 'A. Stratum AUROC: Zero-Upload Equivalence', pad=34)
    style_ax(ax, 'x')
    ax.legend(frameon=False, fontsize=6.8, bbox_to_anchor=(0.5, 1.01), loc='lower center', ncol=2)

    # Panel B: Clinical Sensitivity @ 95% Specificity Progression (Disease 6,965 & Expansion 6,217)
    ax = axes[1]
    stages = [
        ('稳健全图\nB0' if zh else 'Global\nB0', 72.6, 57.2, GRAY),
        ('旧版 1.25×\n原生局部' if zh else 'Prior 1.25×\nNative', 74.5, 58.7, RED),
        ('旧双全图\nGP 基线' if zh else 'Legacy\nGlobal Pair', 76.2, 57.4, YELLOW),
        ('ResDisc\n2.0× 原生' if zh else 'ResDisc\n2.0× Nat', 77.9, 59.8, ORANGE),
        ('视野自适应\n零补传 (0B)' if zh else 'Field-Adapt\nZero-Upload', fa[('disease_evaluation', 'thr_05')]['s95_full'] * 100, fa[('publication_evaluation', 'thr_05')]['s95_full'] * 100, BLUE),
    ]
    x = np.arange(len(stages))
    w = 0.35
    d_vals = [s[1] for s in stages]
    p_vals = [s[2] for s in stages]
    ax.bar(x - w / 2 - 0.02, d_vals, width=w, color=BLUE, edgecolor='#ffffff', lw=1.0,
           label='疾病评价 (6,965)' if zh else 'Disease (6,965)')
    ax.bar(x + w / 2 + 0.02, p_vals, width=w, color=AQUA, edgecolor='#ffffff', lw=1.0,
           label='扩展评价 (6,217)' if zh else 'Expansion (6,217)')
    for i, (dv, pv) in enumerate(zip(d_vals, p_vals)):
        ax.text(x[i] - w / 2 - 0.02, dv + 0.9, f'{dv:.1f}', ha='center', va='bottom', fontsize=7.0,
                fontweight='bold' if i == len(stages) - 1 else 'normal', color=INK)
        ax.text(x[i] + w / 2 + 0.02, pv + 0.9, f'{pv:.1f}', ha='center', va='bottom', fontsize=7.0,
                fontweight='bold' if i == len(stages) - 1 else 'normal', color=MUTED if i < len(stages) - 1 else INK)
    ax.set_xticks(x)
    ax.set_xticklabels([s[0] for s in stages], fontsize=6.7 if zh else 6.4, color=INK)
    ax.set_ylim(50, 88)
    ax.set_ylabel('95% 特异度下灵敏度 (%)' if zh else 'Sensitivity @ 95% Spec. (%)')
    ax.set_title('B. 95% 特异度检出率跃升 (+7.6 pp)' if zh else 'B. Sens. @ 95% Spec. Leap (+7.6 pp)', pad=34)
    style_ax(ax, 'y')
    ax.legend(frameon=False, fontsize=7.0, bbox_to_anchor=(0.5, 1.01), loc='lower center', ncol=2)

    # Panel C: Validation Brier Training Curves (2,046 val photos)
    ax = axes[2]
    rd_c = d['rd_tr']['curve']
    rg_c = d['rg_tr']['curve']
    ax.plot([r['update'] for r in rd_c], [r['low_brier'] for r in rd_c], marker='s', ms=5.2,
            markeredgecolor='#ffffff', mew=1.0, lw=1.8, color=ORANGE, label='ResDisc 低分' if zh else 'ResDisc Low')
    ax.plot([r['update'] for r in rd_c], [r['native_brier'] for r in rd_c], marker='o', ms=5.8,
            markeredgecolor='#ffffff', mew=1.0, lw=2.0, color=BLUE, label='ResDisc 原生 (选900步)' if zh else 'ResDisc Nat (sel 900)')
    ax.plot([r['update'] for r in rg_c], [r['val_brier'] for r in rg_c], marker='D', ms=5.5,
            markeredgecolor='#ffffff', mew=1.0, lw=2.2, color=AQUA, label='ResGlobal-320 (选1200步)' if zh else 'ResGlobal-320 (sel 1200)')
    ax.scatter([900], [0.05958], s=68, color=BLUE, edgecolor='#ffffff', lw=1.5, zorder=5)
    ax.scatter([1200], [0.05334], s=68, color=AQUA, edgecolor='#ffffff', lw=1.5, zorder=5)
    ax.annotate('0.0533', xy=(1200, 0.05334), xytext=(940, 0.0525), fontsize=7.4, fontweight='bold', color=INK)
    ax.annotate('0.0596', xy=(900, 0.05958), xytext=(650, 0.0574), fontsize=7.3, color=INK,
                arrowprops=dict(arrowstyle='->', color=BLUE, lw=0.8))
    ax.set_xlabel('训练更新步数 (15,480 训练图)' if zh else 'Training updates (15,480 train)')
    ax.set_ylabel('验证集 Brier (2,046 图)' if zh else 'Validation Brier (2,046)')
    ax.set_xticks([0, 300, 600, 900, 1200])
    ax.set_ylim(0.0518, 0.0645)
    ax.set_title('C. 端到端有界残差验证曲线' if zh else 'C. End-to-End Validation Curves', pad=34)
    style_ax(ax, 'both')
    ax.legend(frameon=True, facecolor='#ffffff', edgecolor='none', framealpha=0.92, fontsize=6.7, loc='lower left')

    fig.tight_layout(w_pad=1.5)
    fig.savefig(OUT / f'fig1-unconfounded-stratum-comparison.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def make_fig2(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    ev = d['ev']
    fa = d['fa']
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 3.95), dpi=220,
                             gridspec_kw={'width_ratios': [1.12, 1.0]})

    # Panel A: Clinical FN vs FP Frontier across 5 shared validation thresholds (Disease 6,965)
    ax = axes[0]
    thr_order = ['thr_95', 'thr_05', 'thr_90', 'thr_w2', 'thr_w4']
    thr_labels = {'thr_95': r'$\tau_{95}$', 'thr_05': '0.5', 'thr_90': r'$\tau_{90}$',
                  'thr_w2': r'$\tau_{w2}$', 'thr_w4': r'$\tau_{w4}$'}

    def get_curve(model):
        pts = []
        for tk in thr_order:
            if model == 'field_adaptive':
                r = next(x for x in fa if x['scope'] == 'disease_evaluation' and x['thr_rule'] == tk)
            else:
                cal = 'own_val' if tk == 'thr_05' else 'shared_global_val'
                r = next(x for x in ev['stratum_results']
                         if x['scope'] == 'disease_evaluation' and x['stratum'] == 'ALL'
                         and x['model'] == model and x['thr_rule'] == tk and x['calibration'] == cal)
            pts.append((r['fp'], r['fn'], tk))
        return pts

    specs = [
        ('global_b0', '稳健全图 B0' if zh else 'Global B0', GRAY, '^', 1.7),
        ('legacy_global_pair', '旧双全图 GP' if zh else 'Legacy Global Pair', YELLOW, 's', 1.7),
        ('resglobal_320', 'ResGlobal-320 (0B)' if zh else 'ResGlobal-320 (0B)', AQUA, 'D', 2.0),
        ('field_adaptive', '视野自适应零补传 (0B, 认证稀疏)' if zh else 'Field-Adaptive Zero-Upload (Cert.)', BLUE, 'o', 2.3),
    ]
    for mk, ml, col, mrk, lw in specs:
        pts = get_curve(mk)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], marker=mrk, ms=6.2,
                markeredgecolor='#ffffff', mew=1.1, lw=lw, color=col, label=ml)
        if mk == 'field_adaptive':
            for fp, fn, tk in pts:
                if tk == 'thr_95':
                    ax.text(fp + 6, fn - 18, f'{thr_labels[tk]} ({fn}/{fp})', ha='left', va='top',
                            fontsize=7.2, fontweight='bold', color=INK)
                elif tk in ('thr_05', 'thr_w4'):
                    ax.text(fp, fn - 15, f'{thr_labels[tk]} ({fn}/{fp})', ha='center', va='top',
                            fontsize=7.2, fontweight='bold', color=INK)
        elif mk == 'global_b0':
            fp95, fn95, _ = pts[0]
            ax.annotate('B0 @ $\\tau_{95}$: 522漏/350误\n自适应: 414漏/324误\n(−108 漏判, −26 误报!)'
                        if zh else 'B0 @ $\\tau_{95}$: 522 FN / 350 FP\nAdaptive: 414 FN / 324 FP\n(−108 misses & −26 FP!)',
                        xy=(324, 414), xytext=(455, 488), fontsize=7.3, fontweight='bold', color=INK,
                        bbox=dict(boxstyle='round,pad=0.25', facecolor='#eef5fd', edgecolor=BLUE, lw=0.9),
                        arrowprops=dict(arrowstyle='->', color=BLUE, lw=1.0))

    ax.set_xlabel('误报数 FP（基层转诊负担，越低越好）' if zh else 'False positives FP (referral load, lower better)')
    ax.set_ylabel('青光眼漏判数 FN（失明风险，越低越好）' if zh else 'Missed glaucoma FN (blindness risk, lower better)')
    ax.set_xlim(290, 860)
    ax.set_ylim(165, 560)
    ax.set_title('A. 五档临床验证阈值前沿（疾病评价 6,965 张）' if zh else 'A. Clinical Threshold Frontier (Disease, N=6,965)', pad=22)
    style_ax(ax, 'both')
    ax.legend(frameon=True, facecolor='#ffffff', edgecolor='none', framealpha=0.92, fontsize=7.2, loc='lower left')

    # Panel B: Mathematical Zero-Flip Certified Compute Saved across all 5 clinical thresholds
    ax = axes[1]
    t_names = [
        ('thr_w4', r'$\tau_{w4}=0.305$' + (' (防漏诊 4×)' if zh else ' (4× miss)')),
        ('thr_w2', r'$\tau_{w2}=0.385$' + (' (防漏诊 2×)' if zh else ' (2× miss)')),
        ('thr_90', r'$\tau_{90}=0.407$' + (' (90%特异)' if zh else ' (90% spec)')),
        ('thr_05', r'$\tau_{0.5}=0.500$' + (' (等权基准)' if zh else ' (equal wt)')),
        ('thr_95', r'$\tau_{95}=0.735$' + (' (95%特异)' if zh else ' (95% spec)')),
    ]
    yp = np.arange(len(t_names))
    h = 0.34
    dis_save = [next(x['call_reduction_pct'] for x in fa if x['scope'] == 'disease_evaluation' and x['thr_rule'] == k) for k, _ in t_names]
    pub_save = [next(x['call_reduction_pct'] for x in fa if x['scope'] == 'publication_evaluation' and x['thr_rule'] == k) for k, _ in t_names]
    ax.barh(yp + h / 2 + 0.02, dis_save, height=h, color=BLUE, edgecolor='#ffffff', lw=0.9,
            label='疾病评价 (6,965 · 均0差异)' if zh else 'Disease (6,965 · all 0 diffs)')
    ax.barh(yp - h / 2 - 0.02, pub_save, height=h, color=AQUA, edgecolor='#ffffff', lw=0.9,
            label='扩展评价 (6,217 · 均0差异)' if zh else 'Expansion (6,217 · all 0 diffs)')
    for i, (ds, ps) in enumerate(zip(dis_save, pub_save)):
        ax.text(ds + 1.2, yp[i] + h / 2 + 0.02, f'−{ds:.1f}%  (0差异)' if zh else f'−{ds:.1f}%  (0 diffs)',
                va='center', ha='left', fontsize=7.3, fontweight='bold', color=INK)
        ax.text(ps + 1.2, yp[i] - h / 2 - 0.02, f'−{ps:.1f}%', va='center', ha='left', fontsize=7.2, color=MUTED)
    ax.set_yticks(yp)
    ax.set_yticklabels([lbl for _, lbl in t_names], fontsize=7.7, color=INK)
    ax.set_xlim(0, 102)
    ax.set_xlabel('数学可认证跳过的局部计算比例（$|z_0 - \\mathrm{logit}(\\tau)| \\geq 2.5$）' if zh else 'Mathematically certified compute skipped ($|z_0 - \\mathrm{logit}(\\tau)| \\geq 2.5$, %)')
    ax.set_title('B. 任意临床阈值下的零翻转数学保证' if zh else 'B. Certified Zero-Flip Savings Across Thresholds', pad=22)
    style_ax(ax, 'x')
    ax.legend(frameon=False, fontsize=7.1, bbox_to_anchor=(0.5, 1.01), loc='lower center', ncol=2)

    fig.tight_layout(w_pad=1.7)
    fig.savefig(OUT / f'fig2-certifiable-clinical-thresholds.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def make_fig3(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    uni = d['uni']['records']
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 3.9), dpi=220,
                             gridspec_kw={'width_ratios': [1.18, 1.0]})

    # Panel A: Unified Stage 1 x Stage 2 Errors on High-Res Clinical Cohort (N=1,794, CoFe optical degradation, clinical thr_95)
    ax = axes[0]
    s1_order = [
        ('no_retake', 0.0, '0% 退化首拍\n(0次重拍)' if zh else '0% First shot\n(0 retakes)'),
        ('sharpness_refocus', 0.3, '锐度重对焦\n(30%重拍)' if zh else 'Sharp. refocus\n(30% retakes)'),
        ('sharpness_refocus', 0.6, '锐度重对焦\n(60%重拍)' if zh else 'Sharp. refocus\n(60% retakes)'),
        ('task_directed_retake', 0.6, '任务重拍\n(60%重拍)' if zh else 'Task retake\n(60% retakes)'),
        ('all_three_actions', 3.0, '全动作上限\n(300%重拍)' if zh else 'All-3 ceiling\n(300% retakes)'),
    ]
    s2_modes = [
        ('stage2_global_only', '仅阶段二全图 B0' if zh else 'Stage 2: Global B0', GRAY, '^'),
        ('stage2_cert_resglobal', '可认证 ResGlobal-320 (0B)' if zh else 'Cert. ResGlobal-320 (0B)', AQUA, 'D'),
        ('stage2_cert_resdisc_low', '可认证 ResDisc 低分 (0B)' if zh else 'Cert. ResDisc Low (0B)', ORANGE, 's'),
        ('stage2_cert_resdisc_native', '可认证 ResDisc 原生 (+包)' if zh else 'Cert. ResDisc Native (+pkts)', BLUE, 'o'),
    ]
    x = np.arange(len(s1_order))
    for mk, ml, col, mrk in s2_modes:
        ys = [next(r['errors'] for r in uni if r['thr_rule'] == 'thr_95' and r['retake_policy'] == p and abs(r['retake_budget'] - b) < 1e-6 and r['stage2_mode'] == mk)
              for p, b, _ in s1_order]
        ax.plot(x, ys, marker=mrk, ms=6.2, markeredgecolor='#ffffff', mew=1.1, lw=2.0, color=col, label=ml)
        if mk in ('stage2_global_only', 'stage2_cert_resglobal'):
            for xi in [0, 2, 4]:
                off = 4.2 if mk == 'stage2_global_only' else -5.2
                ax.text(xi, ys[xi] + off, f'{ys[xi]}', ha='center', va='center', fontsize=7.3,
                        fontweight='bold' if mk == 'stage2_cert_resglobal' else 'normal',
                        color=INK if mk != 'stage2_global_only' else MUTED)
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, _, lbl in s1_order], fontsize=7.4, color=INK)
    ax.set_ylim(314, 396)
    ax.set_ylabel('分类错误数（1,794 张高分临床图，临床 $\\tau_{95}$）' if zh else 'Errors (N=1,794 high-res clinical, $\\tau_{95}$)')
    ax.set_title('A. 阶段一重拍 × 阶段二可认证判读（临床 $\\tau_{95}$）' if zh else 'A. Unified Stage 1 × Stage 2 Errors (Clinical $\\tau_{95}$)', pad=8)
    style_ax(ax, 'y')
    ax.legend(frameon=True, facecolor='#ffffff', edgecolor='none', framealpha=0.92, fontsize=7.0, loc='upper right')

    # Panel B: Clinical Misses (FN) at tau_95 across the unified pipeline + Bandwidth callout
    ax = axes[1]
    for mk, ml, col, mrk in s2_modes:
        ys = [next(r['fn'] for r in uni if r['thr_rule'] == 'thr_95' and r['retake_policy'] == p and abs(r['retake_budget'] - b) < 1e-6 and r['stage2_mode'] == mk)
              for p, b, _ in s1_order]
        ax.plot(x, ys, marker=mrk, ms=6.2, markeredgecolor='#ffffff', mew=1.1, lw=2.0, color=col, label=ml)
        if mk in ('stage2_global_only', 'stage2_cert_resglobal'):
            for xi in [0, 2, 4]:
                dy = 5.0 if mk == 'stage2_global_only' else -6.2
                ax.text(xi, ys[xi] + dy, f'{ys[xi]}', ha='center', va='center', fontsize=7.3,
                        fontweight='bold' if mk == 'stage2_cert_resglobal' else 'normal',
                        color=INK if mk != 'stage2_global_only' else MUTED)
    # Grab exact bandwidth numbers for 60% sharpness_refocus at thr_95
    r_rg = next(r for r in uni if r['thr_rule'] == 'thr_95' and r['retake_policy'] == 'sharpness_refocus' and abs(r['retake_budget'] - 0.6) < 1e-6 and r['stage2_mode'] == 'stage2_cert_resglobal')
    r_rn = next(r for r in uni if r['thr_rule'] == 'thr_95' and r['retake_policy'] == 'sharpness_refocus' and abs(r['retake_budget'] - 0.6) < 1e-6 and r['stage2_mode'] == 'stage2_cert_resdisc_native')
    ax.text(0.03, 0.05,
            f'60% 重拍下的通信与认证算力（$\\tau_{{95}}$）：\n• 零补传 ResGlobal: 9.8 KiB/眼 (省98.8%)\n  认证调用 {r_rg["local_call_pct"]:.1f}% · 漏判少 47 例 · 0 差异\n• 按需原生 ResDisc: {r_rn["mean_upload_kib"]:.1f} KiB/眼 (省98.3%)'
            if zh else
            f'At 60% retakes (clinical $\\tau_{{95}}$):\n• Zero-upload ResGlobal: 9.8 KiB/eye (−98.8%)\n  Cert. calls: {r_rg["local_call_pct"]:.1f}% · −47 misses · 0 diffs\n• On-demand native ResDisc: {r_rn["mean_upload_kib"]:.1f} KiB/eye',
            transform=ax.transAxes, fontsize=7.0, color=INK, va='bottom', ha='left',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='#ebf8f4', edgecolor=AQUA, lw=0.9))
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, _, lbl in s1_order], fontsize=7.4, color=INK)
    ax.set_ylim(170, 282)
    ax.set_ylabel('青光眼漏判数 FN（临床 $\\tau_{95}$，越低越好）' if zh else 'Missed glaucoma FN (clinical $\\tau_{95}$, lower better)')
    ax.set_title('B. 光学退化下的漏诊减少与移动流量' if zh else 'B. Degraded High-Res Misses & Mobile Upload', pad=8)
    style_ax(ax, 'y')

    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / f'fig3-unified-stage12-frontier.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def make_fig4(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    ev = d['ev']
    sb = d['sb']
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.25), dpi=220,
                             gridspec_kw={'width_ratios': [1.05, 1.15]})

    # Panel A: Per-source AUROC dumbbell (Global B0 -> Field-Adaptive Zero-Upload) across 11 major two-class sources
    ax = axes[0]
    sub = sb[(sb.scope == 'disease_evaluation') & (sb.images >= 60) & sb.global_b0_auc.notna()].copy()
    # Field-adaptive picks ResDisc on fallback-dominant (ACRIMA) else ResGlobal
    sub['adapt_auc'] = np.where(sub.fallback_count / sub.images > 0.5, sub.resdisc_low_auc, sub.resglobal_320_auc)
    sub['gain'] = sub.adapt_auc - sub.global_b0_auc
    sub = sub.sort_values('adapt_auc', ascending=True).reset_index(drop=True)
    yp = np.arange(len(sub))
    for i, r in enumerate(sub.itertuples()):
        col = BLUE if r.gain >= 0 else RED
        ax.plot([r.global_b0_auc, r.adapt_auc], [i, i], color=col, lw=2.2, zorder=2)
    ax.scatter(sub.global_b0_auc, yp, s=42, color=GRAY, edgecolor='#ffffff', lw=0.9, zorder=3,
               label='稳健全图 B0' if zh else 'Global B0')
    ax.scatter(sub.adapt_auc, yp, s=52, color=BLUE, edgecolor='#ffffff', lw=0.9, zorder=4,
               label='视野自适应零补传 (0B)' if zh else 'Field-Adaptive Zero-Upload (0B)')
    for i, r in enumerate(sub.itertuples()):
        x_txt = max(r.global_b0_auc, r.adapt_auc) + 0.008
        ax.text(x_txt, i, f'{r.adapt_auc:.3f} ({r.gain:+.3f})', va='center', ha='left', fontsize=7.2,
                fontweight='bold' if abs(r.gain) >= 0.008 else 'normal', color=INK)
    ax.set_yticks(yp)
    ax.set_yticklabels([f"{SHORT_SRC.get(r.source, r.source)} ({r.median_px}px)" for r in sub.itertuples()], fontsize=7.6, color=INK)
    ax.set_xlim(0.75, 1.075)
    ax.set_xlabel('干净原图 AUROC（0 新增原生字节）' if zh else 'Clean AUROC (zero extra bytes)')
    ax.set_title('A. 10 个主要来源的零补传 AUROC 提升' if zh else 'A. Per-Source AUROC Gains (0 Extra Bytes)', pad=8)
    style_ax(ax, 'x')
    ax.legend(frameon=False, fontsize=7.2, loc='lower right')

    # Panel B: Forest plot of paired bootstrap 95% CIs proving all 3 conclusions
    ax = axes[1]
    def find_ci(scope, strat, thr, cand, ctrl):
        return next(c for c in ev['paired_contrasts']
                    if c['scope'] == scope and c['stratum'] == strat and c['thr_rule'] == thr
                    and c['candidate'] == cand and c['control'] == ctrl)

    fa_dis05 = next(r for r in d['fa'] if r['scope'] == 'disease_evaluation' and r['thr_rule'] == 'thr_05')
    fa_dis95 = next(r for r in d['fa'] if r['scope'] == 'disease_evaluation' and r['thr_rule'] == 'thr_95')

    items = [
        ('高分临床·原生 vs 低分 (0B)\nDisease HIRES (n=2,453)' if zh else 'HIRES: Native vs Low (0B)\nDisease (n=2,453)',
         find_ci('disease_evaluation', 'HIRES_CLINICAL', 'thr_05', 'resdisc_native', 'resdisc_low'), ORANGE),
        ('高分临床·原生 vs ResGlobal (0B)\nDisease HIRES (n=2,453)' if zh else 'HIRES: Native vs ResGlobal (0B)\nDisease (n=2,453)',
         find_ci('disease_evaluation', 'HIRES_CLINICAL', 'thr_05', 'resdisc_native', 'resglobal_320'), ORANGE),
        ('高分临床·ResGlobal (0B) vs B0\nDisease HIRES (n=2,453)' if zh else 'HIRES: ResGlobal (0B) vs B0\nDisease (n=2,453)',
         find_ci('disease_evaluation', 'HIRES_CLINICAL', 'thr_05', 'resglobal_320', 'global_b0'), AQUA),
        ('低分全幅·ResGlobal (0B) vs B0\nDisease LOWRES (n=3,749)' if zh else 'LOWRES: ResGlobal (0B) vs B0\nDisease (n=3,749)',
         find_ci('disease_evaluation', 'LOWRES_FULLFIELD', 'thr_05', 'resglobal_320', 'global_b0'), AQUA),
        ('预裁剪回退·ResDisc vs ResGlobal\nExpansion FB (n=931)' if zh else 'Pre-crop: ResDisc vs ResGlobal\nExpansion (n=931)',
         find_ci('publication_evaluation', 'FALLBACK_PRECROP', 'thr_05', 'resdisc_native', 'resglobal_320'), BLUE),
        ('全队列 @ 0.5·视野自适应 vs B0\nDisease ALL (n=6,965)' if zh else 'ALL @ 0.5: Field-Adapt vs B0\nDisease (n=6,965)',
         dict(error_rate_delta=fa_dis05['errors_delta_vs_b0'] / 6965.0,
              error_rate_ci95=[fa_dis05['ci95_pp'][0] / 100.0, fa_dis05['ci95_pp'][1] / 100.0]), BLUE),
        ('全队列 @ $\\tau_{95}$·视野自适应 vs B0\nDisease ALL (n=6,965)' if zh else 'ALL @ $\\tau_{95}$: Field-Adapt vs B0\nDisease (n=6,965)',
         dict(error_rate_delta=fa_dis95['errors_delta_vs_b0'] / 6965.0,
              error_rate_ci95=[fa_dis95['ci95_pp'][0] / 100.0, fa_dis95['ci95_pp'][1] / 100.0]), BLUE),
    ]
    y2 = np.arange(len(items))[::-1]
    ax.axvline(0.0, color=INK, lw=1.0, ls='--')
    for yi, (lbl, c, col) in zip(y2, items):
        pt = c['error_rate_delta'] * 100.0
        lo, hi = c['error_rate_ci95'][0] * 100.0, c['error_rate_ci95'][1] * 100.0
        ax.plot([lo, hi], [yi, yi], color=col, lw=2.4, zorder=2)
        ax.scatter([pt], [yi], s=58, color=col, edgecolor='#ffffff', lw=1.0, zorder=3)
        ax.text(hi + 0.18, yi, f'{pt:+.2f} pp [{lo:+.2f}, {hi:+.2f}]', va='center', ha='left', fontsize=7.2,
                fontweight='bold' if hi < 0 else 'normal', color=INK,
                bbox=dict(boxstyle='round,pad=0.12', facecolor='#ffffff', edgecolor='none', alpha=0.90), zorder=4)
    ax.set_yticks(y2)
    ax.set_yticklabels([x[0] for x in items], fontsize=7.4, color=INK)
    ax.set_xlim(-7.2, 4.2)
    ax.set_xlabel('配对错误率差（百分点，2,000 次关联组重采样 95% 区间；负值 = 改善）' if zh else 'Paired error-rate delta (pp, 2,000-group 95% CI; negative = better)')
    ax.set_title('B. 关键对比的统计置信区间（三大结论一图证毕）' if zh else 'B. Paired Bootstrap 95% CIs of Key Contrasts', pad=8)
    style_ax(ax, 'x')

    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / f'fig4-per-source-zero-upload-proof.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def render_pdfs():
    import pymupdf
    build = ROOT / '.build/certifiable_zero_upload_20261202'
    build.mkdir(parents=True, exist_ok=True)
    records = {}
    for lang in ['zh', 'en']:
        stem = f'certifiable-zero-upload.{lang}'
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
        content = content.replace('width=0.99\\linewidth', 'width=0.90\\linewidth' if lang == 'en' else 'width=0.94\\linewidth')
        extra_preamble = (
            '\\usepackage{float}\n'
            '\\usepackage{needspace}\n'
            '\\setCJKmonofont{Microsoft YaHei}\n'
            '\\setlength{\\tabcolsep}{3.5pt}\n'
            '\\renewcommand{\\arraystretch}{1.11}\n'
            '\\setlength{\\LTpre}{4pt}\n'
            '\\setlength{\\LTpost}{4pt}\n'
            '\\setlength{\\intextsep}{6pt}\n'
            '\\setlength{\\parskip}{3.8pt plus 1.2pt minus 0.8pt}\n'
            + ('\\renewcommand{\\figurename}{图}\n' if lang == 'zh' else '')
        )
        content = content.replace('\\begin{document}', extra_preamble + '\\begin{document}')
        content = content.replace('\\subsection{', '\\needspace{12\\baselineskip}\n\\subsection{')
        content = content.replace('\\subsubsection{', '\\needspace{11\\baselineskip}\n\\subsubsection{')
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
                proc.check_returncode()
        shutil.copyfile(build / f'{stem}.pdf', OUT / f'{stem}.pdf')
        pages = []
        with pymupdf.open(OUT / f'{stem}.pdf') as doc:
            for i, page in enumerate(doc):
                assert page.get_text().strip()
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
        d = load_data()
        for lang in ['zh', 'en']:
            make_fig1(d, lang)
            make_fig2(d, lang)
            make_fig3(d, lang)
            make_fig4(d, lang)
        print('Generated 8 bilingual figures in', OUT)
    if not args.skip_render:
        render_pdfs()


if __name__ == '__main__':
    main()
