"""Build bilingual figures, LaTeX, and PDFs for the 5-benchmark adversarial audit of
Paired-Degradation Robust Stage-2 Bounded-Residual Screening.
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

RUN = ROOT / 'runs/robust_certifiable_20261202'
OUT = ROOT / 'docs/progress/2026-12-02/robust-stage2-audit'

# Validated dataviz palette on #ffffff
BLUE = '#257de0'     # Slot 1: Robust Field-Adaptive Zero-Upload
ORANGE = '#f47230'   # Slot 2: Clean-trained Stage 2
AQUA = '#00b894'     # Slot 3: Robust-ResGlobal-320
YELLOW = '#f2a600'   # Slot 4: Reference / hybrid referral sync
GRAY = '#7b8494'     # Global Robust B0 baseline
RED = '#dc3c3d'
INK = '#191919'
MUTED = '#666666'
GRID = '#e7e7e7'
AXIS = '#c2c2c2'


def setup_rc(lang):
    zh = lang == 'zh'
    plt.rcParams.update({
        'font.family': ['Microsoft YaHei', 'DejaVu Sans'] if zh else ['DejaVu Sans'],
        'mathtext.fontset': 'dejavusans',
        'font.size': 8.8,
        'axes.titlesize': 9.6,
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


def load_audit():
    d = json.loads((RUN / 'five-benchmark-audit.json').read_text(encoding='utf-8'))
    d['human_review'] = json.loads((RUN / 'human-review-triage-summary.json').read_text(encoding='utf-8'))
    return d


def get_rec(d, bench, model, thr='thr_95'):
    if bench == 'clean_dis':
        return next(r for r in d['benchmark1_clean']['records']
                    if r['scope'] == 'disease_evaluation' and r['stratum'] == 'ALL' and r['thr_rule'] == thr and r['model'] == model)
    elif bench == 'cofe':
        return next(r for r in d['benchmark2_cofe_6217']['records']
                    if r['stratum'] == 'ALL_6217' and r['thr_rule'] == thr and r['model'] == model)
    else:
        return next(r for r in d['benchmark3_arcnet_6217']['records']
                    if r['stratum'] == 'ALL_6217' and r['thr_rule'] == thr and r['model'] == model)


def make_fig1(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    fig, axes = plt.subplots(1, 3, figsize=(11.4, 3.85), dpi=220)

    benches = [
        ('clean_dis', '干净 17 来源\n(6,965)' if zh else 'Clean 17-src\n(6,965)'),
        ('cofe', 'CoFe 光学退化\n(6,217)' if zh else 'CoFe optical\n(6,217)'),
        ('arcnet', 'ArcNet 混浊\n(6,217)' if zh else 'ArcNet haze\n(6,217)'),
    ]
    models = [
        ('global_b0', '稳健全图 B0' if zh else 'Global Robust B0', GRAY),
        ('clean_adaptive', '洁净版阶段二' if zh else 'Clean-trained Stage 2', ORANGE),
        ('robust_adaptive', '成对退化稳健阶段二' if zh else 'Robust Stage 2 (New)', BLUE),
    ]
    x = np.arange(len(benches))
    w = 0.25
    offs = [-w - 0.02, 0.0, w + 0.02]

    # Panel A: Brier score (calibration fix!)
    ax = axes[0]
    for (mk, ml, col), off in zip(models, offs):
        vals = [get_rec(d, bk, mk, 'thr_05')['brier'] for bk, _ in benches]
        ax.bar(x + off, vals, width=w, color=col, edgecolor='#ffffff', lw=0.9, label=ml)
        for xi, v in zip(x, vals):
            ax.text(xi + off, v + 0.004, f'{v:.3f}', ha='center', va='bottom', fontsize=6.7,
                    fontweight='bold' if mk == 'robust_adaptive' else 'normal',
                    color=INK if mk != 'global_b0' else MUTED)
    ax.set_xticks(x); ax.set_xticklabels([lbl for _, lbl in benches], fontsize=7.6, color=INK)
    ax.set_ylim(0, 0.258)
    ax.set_ylabel('Brier 分数（越低校准越好）' if zh else 'Brier score (lower = better calibrated)')
    ax.set_title('A. 概率校准修复（消除退化过自信）' if zh else 'A. Calibration Fix Across Regimes', pad=34)
    style_ax(ax, 'y')
    ax.legend(frameon=False, fontsize=6.8, bbox_to_anchor=(0.5, 1.01), loc='lower center', ncol=2)

    # Panel B: AUROC
    ax = axes[1]
    for (mk, ml, col), off in zip(models, offs):
        vals = [get_rec(d, bk, mk, 'thr_05')['auc'] for bk, _ in benches]
        ax.bar(x + off, vals, width=w, color=col, edgecolor='#ffffff', lw=0.9, label=ml)
        for xi, v in zip(x, vals):
            ax.text(xi + off, v + 0.004, f'{v:.3f}', ha='center', va='bottom', fontsize=6.7,
                    fontweight='bold' if mk == 'robust_adaptive' else 'normal',
                    color=INK if mk != 'global_b0' else MUTED)
    ax.set_xticks(x); ax.set_xticklabels([lbl for _, lbl in benches], fontsize=7.6, color=INK)
    ax.set_ylim(0.74, 1.005)
    ax.set_ylabel('AUROC（越高越好）' if zh else 'AUROC (higher = better)')
    ax.set_title('B. 干净与退化区分度全面跃升' if zh else 'B. Clean & Degraded AUROC Gains', pad=34)
    style_ax(ax, 'y')

    # Panel C: Clinical Sensitivity @ 95% Specificity (thr_95 certified sparse!)
    ax = axes[2]
    for (mk, ml, col), off in zip(models, offs):
        vals = []
        for bk, _ in benches:
            r = get_rec(d, bk, mk, 'thr_95')
            v = r.get('sparse_s95', r['sens_at_95spec']) * 100.0
            vals.append(v)
        ax.bar(x + off, vals, width=w, color=col, edgecolor='#ffffff', lw=0.9, label=ml)
        for xi, v in zip(x, vals):
            ax.text(xi + off, v + 1.2, f'{v:.1f}%', ha='center', va='bottom', fontsize=6.7,
                    fontweight='bold' if mk == 'robust_adaptive' else 'normal',
                    color=INK if mk != 'global_b0' else MUTED)
    ax.set_xticks(x); ax.set_xticklabels([lbl for _, lbl in benches], fontsize=7.6, color=INK)
    ax.set_ylim(25, 92)
    ax.set_ylabel('95% 特异度下灵敏度 (%)' if zh else 'Sensitivity @ 95% Specificity (%)')
    ax.set_title('C. 95% 特异度检出率（0 新增字节）' if zh else 'C. Sens. @ 95% Spec. (0 Extra Bytes)', pad=34)
    style_ax(ax, 'y')

    fig.tight_layout(w_pad=1.5)
    fig.savefig(OUT / f'fig1-clean-cofe-arcnet-gains.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def make_fig2(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.05), dpi=220,
                             gridspec_kw={'width_ratios': [1.0, 1.18]})

    # Panel A: Benchmark 4 — Real Clinical Same-Eye Pairs (HRF 18 & Real Fundus 120, honest mixed readout!)
    ax = axes[0]
    rp = d['benchmark4_real_pairs_138']
    cohorts = [
        ('HRF same-eye (18)', 'HRF 实拍失焦对\n(18 眼，明确改善)' if zh else 'HRF real defocus\n(18 eyes, improved)'),
        ('Real Fundus (120)', 'Real Fundus 实拍对\n(120 眼，未现优势)' if zh else 'Real Fundus pairs\n(120 eyes, mixed)'),
    ]
    m_specs = [
        ('global_b0', '稳健全图 B0' if zh else 'Global Robust B0', GRAY),
        ('clean_resglobal', '洁净版 ResGlobal' if zh else 'Clean ResGlobal', ORANGE),
        ('robust_resglobal', '稳健版 ResGlobal' if zh else 'Robust ResGlobal', BLUE),
    ]
    x = np.arange(len(cohorts))
    w = 0.24
    offs = [-w - 0.02, 0.0, w + 0.02]
    for (mk, ml, col), off in zip(m_specs, offs):
        flips = [next(r['flip_rate_05_pct'] for r in rp if r['cohort'] == ck and r['model'] == mk) for ck, _ in cohorts]
        maes = [next(r['prob_mae'] for r in rp if r['cohort'] == ck and r['model'] == mk) for ck, _ in cohorts]
        ax.bar(x + off, flips, width=w, color=col, edgecolor='#ffffff', lw=0.9, label=ml)
        for xi, fl, ma in zip(x, flips, maes):
            ax.text(xi + off, fl + 0.9, f'{fl:.1f}%\n(MAE {ma:.2f})', ha='center', va='bottom', fontsize=6.6,
                    fontweight='bold' if mk == 'robust_resglobal' else 'normal',
                    color=INK if mk != 'global_b0' else MUTED)
    ax.set_xticks(x); ax.set_xticklabels([lbl for _, lbl in cohorts], fontsize=7.8, color=INK)
    ax.set_ylim(0, 48.5)
    ax.set_ylabel('同眼高低质量转诊翻转率 @ 0.5（越低越稳）' if zh else 'Same-eye referral flip rate @ 0.5 (%)')
    ax.set_title('A. 138 对真实临床同眼照：HRF 改善，Real Fundus 持平' if zh else 'A. 138 Real Clinical Pairs: HRF Wins, Real Fundus Mixed', pad=24)
    style_ax(ax, 'y')
    ax.legend(frameon=False, fontsize=7.0, bbox_to_anchor=(0.5, 1.01), loc='lower center', ncol=3)

    # Panel B: Paired Bootstrap 95% CIs across Clean, CoFe, ArcNet
    ax = axes[1]
    def f_clean(sc, st, tk, ca, ct):
        return next(c for c in d['benchmark1_clean']['paired']
                    if c['scope'] == sc and c['stratum'] == st and c['thr_rule'] == tk and c['candidate'] == ca and c['control'] == ct)
    def f_deg(bk, st, tk, ca, ct):
        return next(c for c in d[bk]['paired']
                    if c['stratum'] == st and c['thr_rule'] == tk and c['candidate'] == ca and c['control'] == ct)

    rows = [
        ('干净疾病 @ 0.5 · 稳健 vs 洁净阶段二\n(6,965)' if zh else 'Clean Disease @ 0.5: Robust vs Clean S2\n(N=6,965)',
         f_clean('disease_evaluation', 'ALL', 'thr_05', 'robust_adaptive', 'clean_adaptive'), AQUA),
        ('干净高分 @ 0.5 · 稳健 vs B0\n(2,453)' if zh else 'Clean High-Res @ 0.5: Robust vs B0\n(N=2,453)',
         f_clean('disease_evaluation', 'HIRES_CLINICAL', 'thr_05', 'robust_adaptive', 'global_b0'), BLUE),
        ('干净疾病 @ 0.5 · 稳健 vs B0\n(6,965)' if zh else 'Clean Disease @ 0.5: Robust vs B0\n(N=6,965)',
         f_clean('disease_evaluation', 'ALL', 'thr_05', 'robust_adaptive', 'global_b0'), BLUE),
        ('CoFe 退化 @ $\\tau_{95}$ · 稳健 vs 洁净阶段二\n(6,217)' if zh else 'CoFe Degraded @ $\\tau_{95}$: Robust vs Clean S2\n(N=6,217)',
         f_deg('benchmark2_cofe_6217', 'ALL_6217', 'thr_95', 'robust_adaptive', 'clean_adaptive'), AQUA),
        ('CoFe 退化 @ $\\tau_{95}$ · 稳健 vs B0\n(6,217)' if zh else 'CoFe Degraded @ $\\tau_{95}$: Robust vs B0\n(N=6,217)',
         f_deg('benchmark2_cofe_6217', 'ALL_6217', 'thr_95', 'robust_adaptive', 'global_b0'), BLUE),
        ('ArcNet 混浊 @ $\\tau_{95}$ · 稳健 vs 洁净阶段二\n(6,217)' if zh else 'ArcNet Haze @ $\\tau_{95}$: Robust vs Clean S2\n(N=6,217)',
         f_deg('benchmark3_arcnet_6217', 'ALL_6217', 'thr_95', 'robust_adaptive', 'clean_adaptive'), AQUA),
        ('ArcNet 混浊 @ $\\tau_{95}$ · 稳健 vs B0\n(6,217)' if zh else 'ArcNet Haze @ $\\tau_{95}$: Robust vs B0\n(N=6,217)',
         f_deg('benchmark3_arcnet_6217', 'ALL_6217', 'thr_95', 'robust_adaptive', 'global_b0'), BLUE),
    ]
    yp = np.arange(len(rows))[::-1]
    ax.axvline(0.0, color=INK, lw=1.0, ls='--')
    for yi, (lbl, c, col) in zip(yp, rows):
        pt = c['err_pp']; lo, hi = c['err_ci95_pp']
        ax.plot([lo, hi], [yi, yi], color=col, lw=2.3, zorder=2)
        ax.scatter([pt], [yi], s=52, color=col, edgecolor='#ffffff', lw=1.0, zorder=3)
        ax.text(hi + 0.14, yi, f'{pt:+.2f} pp [{lo:+.2f}, {hi:+.2f}]', va='center', ha='left', fontsize=7.0,
                fontweight='bold' if hi < 0 else 'normal', color=INK,
                bbox=dict(boxstyle='round,pad=0.10', facecolor='#ffffff', edgecolor='none', alpha=0.90), zorder=4)
    ax.set_yticks(yp); ax.set_yticklabels([x[0] for x in rows], fontsize=7.1, color=INK)
    ax.set_xlim(-4.8, 3.0)
    ax.set_xlabel('配对错误率差（百分点，2,000 次关联组 95% 区间；负值 = 改善）' if zh else 'Paired error-rate delta (pp, 2,000-group 95% CI; negative = better)')
    ax.set_title('B. 干净 / CoFe / ArcNet 全域统计显著改善' if zh else 'B. Paired 95% CIs Across Clean, CoFe & ArcNet', pad=24)
    style_ax(ax, 'x')

    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / f'fig2-real-pairs-and-paired-cis.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def make_fig3(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    lat = d['benchmark5_latency']
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 3.75), dpi=220,
                             gridspec_kw={'width_ratios': [1.0, 1.15]})

    # Panel A: Honest CPU Latency & Compute Reality Check (per 1,000 eyes on plain CPU laptop!)
    ax = axes[0]
    cats = [
        ('仅 B0\n(无二阶段)' if zh else 'B0 only\n(no S2)', lat['cpu_b0_ms_per_eye'], GRAY),
        ('认证稀疏 (31%)\n干净队列' if zh else 'Cert. Sparse (31%)\nClean', lat['cpu_1000_eyes_cert31pct_sec'], BLUE),
        ('认证稀疏 (47%)\nCoFe 退化' if zh else 'Cert. Sparse (47%)\nCoFe', lat['cpu_b0_ms_per_eye'] + 0.473 * lat['cpu_stage2_r50_ms_per_eye'], AQUA),
        ('认证稀疏 (63%)\nArcNet 混浊' if zh else 'Cert. Sparse (63%)\nArcNet', lat['cpu_b0_ms_per_eye'] + 0.628 * lat['cpu_stage2_r50_ms_per_eye'], ORANGE),
        ('100% 全量\nB0 + R50' if zh else '100% All-Read\nB0 + R50', lat['cpu_1000_eyes_all_r50_sec'], RED),
    ]
    yp = np.arange(len(cats))[::-1]
    vals = [c[1] for c in cats]
    cols = [c[2] for c in cats]
    ax.barh(yp, vals, height=0.52, color=cols, edgecolor='#ffffff', lw=1.0)
    for yi, v in zip(yp, vals):
        ax.text(v + 2.2, yi, f'{v:.1f} s / 1,000 眼  ({v:.0f} ms/眼)' if zh else f'{v:.1f} s / 1k eyes  ({v:.0f} ms/eye)',
                va='center', ha='left', fontsize=7.3, fontweight='bold' if yi in (0, 3) else 'normal', color=INK)
    ax.set_yticks(yp); ax.set_yticklabels([c[0] for c in cats], fontsize=7.6, color=INK)
    ax.set_xlim(0, 168)
    ax.set_xlabel('无 GPU 普通电脑处理 1,000 只眼总耗时（秒）' if zh else 'Plain-CPU time for 1,000 eyes (seconds, no GPU)')
    ax.set_title('A. 算力真相：台式机全量仅需 103 秒（0.1 秒/眼）' if zh else 'A. Compute Reality: 100% R50 Takes Only 0.1s/Eye on CPU', pad=8)
    style_ax(ax, 'x')

    # Panel B: Honest Remote Human-Review Bandwidth (AI runs 100% locally offline; only human-reviewed eyes need raw upload!)
    ax = axes[1]
    bw_items = [
        ('传统远程眼科\n(100% 传高清原图)' if zh else 'All-eye tele-review\n(100% raw upload)', 807.7, GRAY),
        ('本地离线 AI + 15%\n人工复核传原图' if zh else 'Local AI + 15%\nhuman-review raw', 0.15 * 807.7, ORANGE),
        ('本地离线 AI + 10%\n人工复核传原图' if zh else 'Local AI + 10%\nhuman-review raw', 0.10 * 807.7, BLUE),
        ('本地离线 AI + 5%\n人工复核传原图' if zh else 'Local AI + 5%\nhuman-review raw', 0.05 * 807.7, AQUA),
    ]
    y2 = np.arange(len(bw_items))[::-1]
    bvals = [b[1] for b in bw_items]
    bcols = [b[2] for b in bw_items]
    ax.barh(y2, bvals, height=0.52, color=bcols, edgecolor='#ffffff', lw=1.0)
    for yi, v in zip(y2, bvals):
        pct = 100.0 * (1.0 - v / 807.7)
        txt = f'{v:.1f} MB' if v > 800 else (f'{v:.1f} MB  (省 {pct:.0f}% 远程同步)' if zh else f'{v:.1f} MB  (−{pct:.0f}% remote sync)')
        ax.text(v + 16, yi, txt, va='center', ha='left', fontsize=7.5,
                fontweight='bold' if yi == 1 else 'normal', color=INK)
    ax.set_yticks(y2); ax.set_yticklabels([b[0] for b in bw_items], fontsize=7.6, color=INK)
    ax.set_xlim(0, 1110)
    ax.set_xlabel('500 人筛查（1,000 只眼）传给远端眼科医生复核的原图总量（MB）' if zh else 'Raw uploads to remote ophthalmologist per 1,000 eyes (MB)')
    ax.set_title('B. 传输的真实角色：本地 AI 离线筛查，仅上传人工复核原图' if zh else 'B. Honest Role of Uploads: Local AI, Sync Only Reviewed Eyes', pad=8)
    style_ax(ax, 'x')

    fig.tight_layout(w_pad=1.8)
    fig.savefig(OUT / f'fig3-practical-systems-audit.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def make_fig4(d, lang):
    setup_rc(lang)
    zh = lang == 'zh'
    hr = d['human_review']['records']
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 3.85), dpi=220)

    cohorts = [
        ('clean_disease_6965', '干净 17 来源\n(6,965 眼)' if zh else 'Clean 17-src\n(6,965 eyes)'),
        ('cofe_no_mirror_5213', 'CoFe 光学退化\n(5,213 眼)' if zh else 'CoFe optical\n(5,213 eyes)'),
        ('arcnet_no_mirror_5213', 'ArcNet 混浊\n(5,213 眼)' if zh else 'ArcNet haze\n(5,213 eyes)'),
    ]
    rules = [
        ('no_review', 0.0, '0% 无人工复核（纯 AI）' if zh else '0% No review (AI only)', GRAY),
        ('random', 0.10, '10% 随机抽查' if zh else '10% Random review', YELLOW),
        ('uncertainty', 0.10, '10% 灰区不确定度复核' if zh else '10% Gray-zone uncertainty', AQUA),
        ('negative_priority', 0.10, '10% 判阴边界优先复核' if zh else '10% Borderline negative priority', BLUE),
    ]
    x = np.arange(len(cohorts))
    w = 0.19
    offs = [-1.5 * w - 0.02, -0.5 * w - 0.005, 0.5 * w + 0.005, 1.5 * w + 0.02]

    def get_hr(ck, rk, bud):
        return next(r for r in hr if r['cohort'] == ck and r['thr_rule'] == 'thr_95' and r['rule'] == rk and abs(r['review_budget'] - bud) < 1e-6)

    # Panel A: Realistic Remaining Missed Glaucoma Cases (FN, 85% sens / 95% spec human grader)
    ax = axes[0]
    for (rk, bud, lbl, col), off in zip(rules, offs):
        vals = [get_hr(ck, rk, bud)['realistic_remaining_fn'] for ck, _ in cohorts]
        ax.bar(x + off, vals, width=w, color=col, edgecolor='#ffffff', lw=0.8, label=lbl)
        for xi, v in zip(x, vals):
            if rk in ('no_review', 'uncertainty', 'negative_priority'):
                ax.text(xi + off, v + 18, f'{v:.0f}', ha='center', va='bottom', fontsize=6.7,
                        fontweight='bold' if rk == 'negative_priority' else 'normal',
                        color=INK if rk != 'no_review' else MUTED)
    ax.set_xticks(x); ax.set_xticklabels([lbl for _, lbl in cohorts], fontsize=7.8, color=INK)
    ax.set_ylim(0, 1180)
    ax.set_ylabel('剩余青光眼漏判数 FN（现实 85%/95% 医生）' if zh else 'Remaining misses FN (realistic 85/95 grader)')
    ax.set_title('A. 10% 人工复核大幅削减剩余青光眼漏诊（$\\tau_{95}$）' if zh else 'A. 10% Human Review Slashes Missed Glaucoma ($\\tau_{95}$)', pad=30)
    style_ax(ax, 'y')
    ax.legend(frameon=False, fontsize=6.8, bbox_to_anchor=(0.5, 1.01), loc='lower center', ncol=2)

    # Panel B: Combined AI + Realistic Human Sensitivity (%) at tau_95
    ax = axes[1]
    for (rk, bud, lbl, col), off in zip(rules, offs):
        vals = [get_hr(ck, rk, bud)['realistic_sensitivity'] * 100.0 for ck, _ in cohorts]
        ax.bar(x + off, vals, width=w, color=col, edgecolor='#ffffff', lw=0.8, label=lbl)
        for xi, v in zip(x, vals):
            if rk in ('no_review', 'uncertainty', 'negative_priority'):
                ax.text(xi + off, v + 1.1, f'{v:.1f}%', ha='center', va='bottom', fontsize=6.7,
                        fontweight='bold' if rk == 'negative_priority' else 'normal',
                        color=INK if rk != 'no_review' else MUTED)
    ax.set_xticks(x); ax.set_xticklabels([lbl for _, lbl in cohorts], fontsize=7.8, color=INK)
    ax.set_ylim(45, 102)
    ax.set_ylabel('AI＋人工协同最终检出率（灵敏度 %）' if zh else 'Combined AI + Human Sensitivity (%)')
    ax.set_title('B. 现实阅片者（85% 灵敏/95% 特异）协同检出率' if zh else 'B. Combined Sensitivity (Realistic 85%/95% Grader)', pad=30)
    style_ax(ax, 'y')

    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / f'fig4-human-review-triage.{lang}.png', dpi=220, bbox_inches='tight')
    plt.close(fig)


def render_pdfs():
    import pymupdf
    build = ROOT / '.build/robust_stage2_audit_20261202'
    build.mkdir(parents=True, exist_ok=True)
    records = {}
    for lang in ['zh', 'en']:
        stem = f'robust-audit.{lang}'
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
        content = content.replace('width=0.99\\linewidth', 'width=0.88\\linewidth' if lang == 'en' else 'width=0.93\\linewidth')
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
        d = load_audit()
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
