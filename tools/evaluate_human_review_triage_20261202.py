"""Evaluate human-specialist review triage (5% / 10% / 15% review budgets) on top of
the Robust Field-Adaptive glaucoma screening model across Clean (6,965), CoFe (6,217),
and ArcNet (6,217) cohorts, under BOTH ideal and realistic fallible human graders.
"""
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np
import pandas as pd
from PIL import Image
import torch
from torchvision.models import efficientnet_b0
from tools.evaluate_publication_acquisition_20261202 import paired_difference
from tools.evaluate_robust_certifiable_20261202 import load_stage2, run_batch_stage2, sig
from training.certifiable_resdisc import np_logits
from training.data import sha256

MANIFEST = ROOT / 'data/prepared/native_roi_20261202/manifest.csv'
PUB_MANIFEST = ROOT / 'data/prepared/publication_acquisition_20261201/manifest.csv'
PUB_CACHE = ROOT / 'runs/publication_acquisition_20261201/cache/evaluation'
ROBUST_B0_CKPT = ROOT / 'runs/robust_backbone_20261202/best.pt'
ROBUST_DIR = ROOT / 'runs/robust_certifiable_20261202'


def select_review_mask(z_v, z_0, tau, rule, k, lam=0.5, seed=20261202):
    n = len(z_v)
    mask = np.zeros(n, dtype=bool)
    if k <= 0:
        return mask
    thr_z = float(np_logits(tau))
    dist = np.abs(z_v - thr_z)
    disagree = np.abs(z_v - z_0)
    if rule == 'random':
        rng = np.random.default_rng(seed)
        score = rng.random(n)
    elif rule == 'uncertainty':
        score = -dist
    elif rule == 'uncertainty_disagreement':
        score = -dist + lam * disagree
    elif rule == 'negative_priority':
        # Rank AI-negative calls closest to threshold first; if k exceeds AI-negatives, spill to borderline positives.
        is_neg = z_v <= thr_z
        score = np.where(is_neg, 1e4 - dist, -dist)
    else:
        raise ValueError(rule)
    order = np.argsort(-score, kind='stable')[:min(k, n)]
    mask[order] = True
    return mask


def eval_review_outcomes(y, z_v, tau, review_mask, human_sens=0.85, human_spec=0.95):
    """Compute remaining misses, false positives, and errors under:
      - ideal reference review (reviewed cases have 0 error -> shows errors captured into queue)
      - realistic fallible human grader (expected FN = (1-sens) on reviewed positives; FP = (1-spec) on reviewed negatives)
    """
    auto = ~review_mask
    pred = sig(z_v) > tau
    # Auto-decided errors (left outside human review)
    auto_fn = int(((y == 1) & (~pred) & auto).sum())
    auto_fp = int(((y == 0) & pred & auto).sum())
    # Reviewed counts
    rev_pos = int(((y == 1) & review_mask).sum())
    rev_neg = int(((y == 0) & review_mask).sum())
    captured_fn = int(((y == 1) & (~pred) & review_mask).sum())
    captured_fp = int(((y == 0) & pred & review_mask).sum())
    # Realistic human grader expected residual errors (100% deterministic, zero MC noise)
    real_fn = auto_fn + (1.0 - human_sens) * rev_pos
    real_fp = auto_fp + (1.0 - human_spec) * rev_neg
    # Per-case expected error indicator for paired bootstrap
    per_case_ideal_err = ((pred != (y == 1)) & auto).astype(np.float64)
    per_case_real_err = np.where(
        auto,
        (pred != (y == 1)).astype(np.float64),
        np.where(y == 1, 1.0 - human_sens, 1.0 - human_spec),
    )
    per_case_real_fn = np.where(
        auto,
        ((y == 1) & (~pred)).astype(np.float64),
        np.where(y == 1, 1.0 - human_sens, 0.0),
    )
    return dict(
        reviewed=int(review_mask.sum()),
        reviewed_pct=round(100.0 * float(review_mask.mean()), 2),
        captured_ai_fn=captured_fn,
        captured_ai_fp=captured_fp,
        captured_ai_errors=captured_fn + captured_fp,
        ideal_remaining_fn=auto_fn,
        ideal_remaining_fp=auto_fp,
        ideal_remaining_errors=auto_fn + auto_fp,
        realistic_remaining_fn=round(float(real_fn), 1),
        realistic_remaining_fp=round(float(real_fp), 1),
        realistic_remaining_errors=round(float(real_fn + real_fp), 1),
        realistic_sensitivity=round(float((int((y == 1).sum()) - real_fn) / max(1, int((y == 1).sum()))), 4),
        realistic_specificity=round(float((int((y == 0).sum()) - real_fp) / max(1, int((y == 0).sum()))), 4),
    ), per_case_ideal_err, per_case_real_err, per_case_real_fn


def main():
    t0 = time.time()
    table = pd.read_csv(MANIFEST, keep_default_na=False, low_memory=False)
    b0 = efficientnet_b0(weights=None)
    b0.classifier[1] = torch.nn.Linear(1280, 1)
    b0.load_state_dict(torch.load(ROBUST_B0_CKPT, map_location='cpu', weights_only=False)['model'])
    b0.cuda().eval()
    b0_enc = torch.nn.Sequential(b0.features, b0.avgpool).eval()

    r_rg, _, _ = load_stage2(ROBUST_DIR / 'resglobal/best.pt')
    r_rd, _, _ = load_stage2(ROBUST_DIR / 'resdisc/best.pt')
    models = {'rg': (r_rg, False), 'rd': (r_rd, True)}
    mean = torch.tensor([0.485, 0.456, 0.406], device='cuda')[None, :, None, None]
    std = torch.tensor([0.229, 0.224, 0.225], device='cuda')[None, :, None, None]

    # 1. Infer val (2,046) + Clean Disease (6,965)
    train_h = set(table.loc[table.role.eq('train'), 'actual_source_sha256'])
    val_df = table[table.role.eq('validation') & ~table.actual_source_sha256.isin(train_h)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    val_h = set(val_df.actual_source_sha256)
    dis_df = table[table.role.eq('disease_evaluation') & ~table.actual_source_sha256.isin(train_h | val_h)].drop_duplicates('actual_source_sha256').reset_index(drop=True)

    def infer_clean(df):
        n = len(df)
        z0 = np.empty(n, np.float64); zv = np.empty(n, np.float64)
        boxes = [json.loads(b) for b in df.box_320.tolist()]
        fbs = (df.locator_fallback.astype(str).str.lower() == 'true').to_numpy()
        ws = df.original_width.to_numpy().astype(np.float32)
        hs = df.original_height.to_numpy().astype(np.float32)
        ds = df.disc_diameter_320.to_numpy().astype(np.float32)
        paths = df.global_path.tolist()
        for s in range(0, n, 32):
            e = min(n, s + 32)
            imgs = np.stack([np.asarray(Image.open(ROOT / paths[i]).convert('RGB'), dtype=np.uint8) for i in range(s, e)])
            res = run_batch_stage2(imgs, boxes[s:e], fbs[s:e], ws[s:e], hs[s:e], ds[s:e], b0, b0_enc, models, mean, std)
            z0[s:e] = res['global_b0']
            zv[s:e] = np.where(fbs[s:e], res['rd'], res['rg'])
        return z0, zv

    z0_val, zv_val = infer_clean(val_df)
    y_val = val_df.label.to_numpy()
    tau95 = float(np.quantile(sig(z0_val)[y_val == 0], 0.95))

    # Select disagreement weight lambda strictly on 2,046 validation photos at 10% review!
    best_lam, best_val_err = 0.25, float('inf')
    k_val = int(np.ceil(0.10 * len(val_df)))
    for lam in [0.1, 0.25, 0.5, 1.0]:
        m = select_review_mask(zv_val, z0_val, tau95, 'uncertainty_disagreement', k_val, lam=lam)
        out, _, _, _ = eval_review_outcomes(y_val, zv_val, tau95, m)
        if out['ideal_remaining_errors'] < best_val_err:
            best_val_err, best_lam = out['ideal_remaining_errors'], lam
    print(f'Selected disagreement lambda={best_lam} on 2,046 val (tau95={tau95:.4f})', flush=True)

    z0_dis, zv_dis = infer_clean(dis_df)
    print(f'Inferred Clean Disease (6,965) in {time.time()-t0:.1f}s', flush=True)

    # 2. Infer CoFe & ArcNet (6,217 degraded first shots)
    pub_m = pd.read_csv(PUB_MANIFEST, keep_default_na=False)
    ev_rows = pub_m[pub_m.role.eq('evaluation')].reset_index(drop=True)
    m_pub = table[table.role.eq('publication_evaluation')].drop_duplicates('sample_id').set_index('sample_id')
    n_p = len(ev_rows)
    boxes = []; fbs = []; ws = []; hs = []; ds = []
    for sid in ev_rows.sample_id:
        if sid in m_pub.index:
            r = m_pub.loc[sid]
            boxes.append(json.loads(r.box_320)); fbs.append(str(r.locator_fallback).lower() == 'true')
            ws.append(float(r.original_width)); hs.append(float(r.original_height)); ds.append(float(r.disc_diameter_320))
        else:
            boxes.append([0, 0, 320, 320]); fbs.append(True); ws.append(320.0); hs.append(320.0); ds.append(45.0)
    fbs = np.asarray(fbs, dtype=bool)
    ws = np.asarray(ws, np.float32); hs = np.asarray(hs, np.float32); ds = np.asarray(ds, np.float32)

    deg_scores = {}
    for dom in ['cofe_partial', 'arcnet_partial']:
        z0_d = np.empty(n_p, np.float64); zv_d = np.empty(n_p, np.float64)
        sids = ev_rows.sample_id.tolist()
        for s in range(0, n_p, 32):
            e = min(n_p, s + 32)
            imgs = np.stack([np.load(PUB_CACHE / sids[i].replace(':', '_') / f'{dom}.npz')['views'][0].copy() for i in range(s, e)])
            res = run_batch_stage2(imgs, boxes[s:e], fbs[s:e], ws[s:e], hs[s:e], ds[s:e], b0, b0_enc, models, mean, std)
            z0_d[s:e] = res['global_b0']
            zv_d[s:e] = np.where(fbs[s:e], res['rd'], res['rg'])
        deg_scores[dom] = (z0_d, zv_d)
        print(f'Inferred {dom} (6,217) at t={time.time()-t0:.1f}s', flush=True)

    # 3. Evaluate Human-Specialist Review Triage across cohorts, thresholds, and review capacities
    cohorts = [
        ('clean_disease_6965', dis_df.label.to_numpy(), dis_df.related_group.to_numpy(), z0_dis, zv_dis),
        ('cofe_no_mirror_5213', ev_rows.label.to_numpy()[ev_rows.source != 'glaucoma_third_party_mirror'],
         ev_rows.related_group.to_numpy()[ev_rows.source != 'glaucoma_third_party_mirror'],
         deg_scores['cofe_partial'][0][ev_rows.source != 'glaucoma_third_party_mirror'],
         deg_scores['cofe_partial'][1][ev_rows.source != 'glaucoma_third_party_mirror']),
        ('arcnet_no_mirror_5213', ev_rows.label.to_numpy()[ev_rows.source != 'glaucoma_third_party_mirror'],
         ev_rows.related_group.to_numpy()[ev_rows.source != 'glaucoma_third_party_mirror'],
         deg_scores['arcnet_partial'][0][ev_rows.source != 'glaucoma_third_party_mirror'],
         deg_scores['arcnet_partial'][1][ev_rows.source != 'glaucoma_third_party_mirror']),
    ]

    records = []
    paired = []
    for c_name, y, grp, z0, zv in cohorts:
        for tk, tau in [('thr_95', tau95), ('thr_05', 0.5)]:
            # 0% baseline
            base_out, base_id, base_re, base_rfn = eval_review_outcomes(y, zv, tau, np.zeros(len(y), bool))
            base_out.update(cohort=c_name, thr_rule=tk, threshold=tau, review_budget=0.0, rule='no_review')
            records.append(base_out)

            for frac in [0.05, 0.10, 0.15]:
                k = int(np.ceil(frac * len(y)))
                vecs = {}
                for rule in ['random', 'uncertainty', 'uncertainty_disagreement', 'negative_priority']:
                    rmask = select_review_mask(zv, z0, tau, rule, k, lam=best_lam)
                    out, v_id, v_re, v_rfn = eval_review_outcomes(y, zv, tau, rmask)
                    out.update(cohort=c_name, thr_rule=tk, threshold=tau, review_budget=frac, rule=rule)
                    records.append(out)
                    vecs[rule] = (v_id, v_re, v_rfn)

                if frac == 0.10:
                    for cand, ctrl in [
                        ('uncertainty', 'random'),
                        ('uncertainty_disagreement', 'uncertainty'),
                        ('negative_priority', 'uncertainty'),
                    ]:
                        d_err = vecs[cand][1] - vecs[ctrl][1]
                        d_fn = vecs[cand][2] - vecs[ctrl][2]
                        ci_e = paired_difference(d_err, grp, 2000, 20261202)
                        ci_f = paired_difference(d_fn, grp, 2000, 20261202)
                        paired.append(dict(
                            cohort=c_name, thr_rule=tk, review_budget=frac, candidate=cand, control=ctrl,
                            realistic_err_delta=round(float(d_err.sum()), 1),
                            realistic_fn_delta=round(float(d_fn.sum()), 1),
                            err_pp=round(ci_e['error_rate_delta'] * 100, 2),
                            err_ci95_pp=[round(ci_e['interval_95'][0] * 100, 2), round(ci_e['interval_95'][1] * 100, 2)],
                            fn_pp=round(ci_f['error_rate_delta'] * 100, 2),
                            fn_ci95_pp=[round(ci_f['interval_95'][0] * 100, 2), round(ci_f['interval_95'][1] * 100, 2)],
                        ))

    summary = dict(
        status='complete',
        model='Robust Field-Adaptive Zero-Upload (update 1,000)',
        tau95=tau95,
        selected_disagreement_lambda=best_lam,
        realistic_grader=dict(sensitivity=0.85, specificity=0.95),
        records=records,
        paired_10pct=paired,
        elapsed_seconds=round(time.time() - t0, 1),
        code_sha256=sha256(Path(__file__)),
    )
    (ROBUST_DIR / 'human-review-triage-summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(f'\nSaved human-review-triage-summary.json in {time.time()-t0:.1f}s\n')

    for c_name, _, _, _, _ in cohorts:
        print(f'=== {c_name} @ clinical tau_95={tau95:.3f} (0% vs 10% human review) ===')
        for r in records:
            if r['cohort'] == c_name and r['thr_rule'] == 'thr_95' and r['review_budget'] in (0.0, 0.10):
                print(f"  {r['rule']:25s} (rev={r['reviewed']:3d}): cap_AI_err={r['captured_ai_errors']:3d}(fn={r['captured_ai_fn']:3d},fp={r['captured_ai_fp']:3d}) | ideal_rem={r['ideal_remaining_errors']:4d}(fn={r['ideal_remaining_fn']:3d},fp={r['ideal_remaining_fp']:3d}) | real_85/95_rem={r['realistic_remaining_errors']:5.1f}(fn={r['realistic_remaining_fn']:5.1f},fp={r['realistic_remaining_fp']:5.1f},sens={r['realistic_sensitivity']:.3f},spec={r['realistic_specificity']:.3f})")
        print('  Paired 10% CIs (realistic 85/95 grader):')
        for p in paired:
            if p['cohort'] == c_name and p['thr_rule'] == 'thr_95':
                print(f"    {p['candidate']:24s} vs {p['control']:12s}: d_err={p['realistic_err_delta']:+6.1f} ({p['err_pp']:+.2f} pp {p['err_ci95_pp']}) | d_fn={p['realistic_fn_delta']:+6.1f} ({p['fn_pp']:+.2f} pp {p['fn_ci95_pp']})")


if __name__ == '__main__':
    main()
