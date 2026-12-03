"""Comprehensive multi-stratum, clinical operating-point, and certifiable sparse evaluation
for ResDisc-2.0x vs. matched ResGlobal-320 vs. global_b0 and legacy global_pair.
"""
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
from PIL import Image
from sklearn.metrics import roc_auc_score, roc_curve
import torch
from tools.evaluate_publication_acquisition_20261202 import paired_difference
from training.certifiable_resdisc import (
    BoundedResidualDiscNet,
    budgeted_escalation_mask,
    certified_escalation_mask,
    cheap_meta_features,
    np_logits,
)
from training.data import sha256

MANIFEST = ROOT / 'data/prepared/native_roi_20261202/manifest.csv'
BASE_RUN = ROOT / 'runs/native_roi_20261202'
OUT_RUN = ROOT / 'runs/certifiable_resdisc_20261202'


def sens_at_spec(y, p, target=0.95):
    if len(np.unique(y)) < 2:
        return None
    fpr, tpr, _ = roc_curve(y, p)
    ok = np.where(1.0 - fpr >= target)[0]
    return float(tpr[ok[-1]]) if len(ok) else 0.0


def calc_metrics(y, p, thr=0.5):
    call = p > thr
    fn = int(((y == 1) & (~call)).sum())
    fp = int(((y == 0) & call).sum())
    tp = int(((y == 1) & call).sum())
    tn = int(((y == 0) & (~call)).sum())
    pos = int((y == 1).sum())
    neg = int((y == 0).sum())
    return dict(
        images=int(len(y)),
        positives=pos,
        negatives=neg,
        threshold=float(thr),
        errors=fn + fp,
        error_rate=float((fn + fp) / max(1, len(y))),
        fn=fn,
        fp=fp,
        sensitivity=float(tp / pos) if pos > 0 else None,
        specificity=float(tn / neg) if neg > 0 else None,
        weighted_err_2=2 * fn + fp,
        weighted_err_4=4 * fn + fp,
        brier=float(np.mean((p - y) ** 2)),
        auc=float(roc_auc_score(y, p)) if len(np.unique(y)) == 2 else None,
        sens_at_95spec=sens_at_spec(y, p, 0.95),
        sens_at_90spec=sens_at_spec(y, p, 0.90),
    )


def fit_val_thresholds(y_val, p_val):
    """Fit clinical screening thresholds STRICTLY on validation photos."""
    negs = p_val[y_val == 0]
    thr95 = float(np.quantile(negs, 0.95))
    thr90 = float(np.quantile(negs, 0.90))
    grid = np.linspace(0.05, 0.95, 181)
    best_w2, best_t2 = float('inf'), 0.5
    best_w4, best_t4 = float('inf'), 0.5
    for t in grid:
        call = p_val > t
        fn = int(((y_val == 1) & (~call)).sum())
        fp = int(((y_val == 0) & call).sum())
        if 2 * fn + fp < best_w2:
            best_w2, best_t2 = 2 * fn + fp, float(t)
        if 4 * fn + fp < best_w4:
            best_w4, best_t4 = 4 * fn + fp, float(t)
    return dict(thr_05=0.5, thr_95=thr95, thr_90=thr90, thr_w2=best_t2, thr_w4=best_t4)


class EvalDataset(torch.utils.data.Dataset):
    def __init__(self, rows, z0, hg, meta, mode):
        self.rows = rows.reset_index(drop=True)
        self.z0 = z0.astype(np.float32)
        self.hg = hg.astype(np.float32)
        self.meta = meta.astype(np.float32)
        self.mode = mode
        self.fb = (self.rows.locator_fallback.astype(str).str.lower() == 'true').to_numpy()
        self.global_paths = self.rows.global_path.tolist()
        self.native_paths = self.rows.native_path.tolist()
        self.low_paths = self.rows.low_path.tolist()

    def __len__(self):
        return len(self.rows)

    def _load(self, rel_path):
        with Image.open(ROOT / rel_path) as im:
            return np.asarray(im.convert('RGB'), dtype=np.uint8).copy()

    def __getitem__(self, i):
        if self.mode == 'resglobal':
            views = self._load(self.global_paths[i])[None]
        elif self.fb[i]:
            arr = self._load(self.global_paths[i])
            views = np.stack([arr, arr], axis=0)
        else:
            views = np.stack([self._load(self.native_paths[i]), self._load(self.low_paths[i])], axis=0)
        return torch.from_numpy(views).permute(0, 3, 1, 2), self.z0[i], self.hg[i], self.meta[i], i


def infer_model(ckpt_path, df, z0, hg, meta, mode, workers=4):
    payload = torch.load(ckpt_path, map_location='cpu', weights_only=False)
    alpha_max = float(payload['alpha_max'])
    net = BoundedResidualDiscNet(global_dim=1280, meta_dim=5, alpha_max=alpha_max, dropout=0.2)
    net.load_state_dict(payload['model'], strict=True)
    net.cuda().eval()
    ds = EvalDataset(df, z0, hg, meta, mode)
    loader = torch.utils.data.DataLoader(ds, batch_size=32, shuffle=False, num_workers=workers, pin_memory=True)
    mean = torch.tensor([0.485, 0.456, 0.406], device='cuda')[None, :, None, None]
    std = torch.tensor([0.229, 0.224, 0.225], device='cuda')[None, :, None, None]
    n_views = 1 if mode == 'resglobal' else 2
    z_out = np.empty((len(df), n_views), dtype=np.float64)
    with torch.inference_mode():
        for views, z0_b, hg_b, meta_b, idx_b in loader:
            b, v = views.shape[0], views.shape[1]
            x = views.reshape(b * v, 3, 320, 320).cuda(non_blocking=True).float() / 255.0
            z0_rep = z0_b.unsqueeze(1).expand(b, v).reshape(-1).cuda(non_blocking=True)
            hg_rep = hg_b.unsqueeze(1).expand(b, v, -1).reshape(b * v, -1).cuda(non_blocking=True)
            mt_rep = meta_b.unsqueeze(1).expand(b, v, -1).reshape(b * v, -1).cuda(non_blocking=True)
            with torch.autocast('cuda'):
                zv = net((x - mean) / std, z0_rep, hg_rep, mt_rep)
            z_out[idx_b.numpy()] = zv.float().cpu().numpy().reshape(b, v)
    return z_out, alpha_max, int(payload['update'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    started = time.time()

    table = pd.read_csv(MANIFEST, keep_default_na=False, low_memory=False)
    idx_df = pd.read_csv(BASE_RUN / 'evidence-index.csv', keep_default_na=False)
    lookup = dict(zip(idx_df.sha256, range(len(idx_df))))
    table['ei'] = table.sha256.map(lookup)
    with np.load(BASE_RUN / 'evidence.npz') as f:
        embeddings = f['embeddings'].astype(np.float32)
        primary_p = f['primary'].astype(np.float64)
        global_sec_p = f['global_secondary'].astype(np.float64)

    # Legacy global_pair logistic fusion (fit on val only, from existing canonical_conditioned)
    rm = joblib.load(BASE_RUN / 'canonical_conditioned/request-models.joblib')
    legacy_gp_all = rm['readers']['global_pair'].predict_proba(
        np.column_stack([np_logits(primary_p), np_logits(global_sec_p)])
    )[:, 1]

    train_hashes = set(table.loc[table.role.eq('train'), 'actual_source_sha256'])
    val_df = table[table.role.eq('validation') & ~table.actual_source_sha256.isin(train_hashes)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    val_hashes = set(val_df.actual_source_sha256)

    # Deduplicated union of all validation + evaluation unique actual_source_sha256 so each photo runs once!
    eval_union = table[table.role.isin(['validation', 'disease_evaluation', 'publication_evaluation']) & ~table.actual_source_sha256.isin(train_hashes)].drop_duplicates('actual_source_sha256').reset_index(drop=True)

    ei_u = eval_union.ei.to_numpy()
    z0_u = np_logits(primary_p[ei_u]).astype(np.float32)
    hg_u = embeddings[ei_u]
    fb_u = (eval_union.locator_fallback.astype(str).str.lower() == 'true').to_numpy()
    meta_u = cheap_meta_features(z0_u, eval_union.original_width.to_numpy(), eval_union.original_height.to_numpy(),
                                 eval_union.disc_diameter_320.to_numpy(), fb_u)

    print(f'Running exact GPU inference on {len(eval_union)} unique val+eval photos...', flush=True)
    z_disc, alpha_disc, upd_disc = infer_model(OUT_RUN / 'resdisc/best.pt', eval_union, z0_u, hg_u, meta_u, 'resdisc', args.workers)
    z_glob, alpha_glob, upd_glob = infer_model(OUT_RUN / 'resglobal/best.pt', eval_union, z0_u, hg_u, meta_u, 'resglobal', args.workers)
    assert abs(alpha_disc - alpha_glob) < 1e-6

    # Check strict bound on EVERY photo
    max_delta_disc = float(np.max(np.abs(z_disc - z0_u[:, None])))
    max_delta_glob = float(np.max(np.abs(z_glob - z0_u[:, None])))
    assert max_delta_disc < alpha_disc + 1e-5, f'Bound violated: {max_delta_disc}'
    assert max_delta_glob < alpha_glob + 1e-5, f'Bound violated: {max_delta_glob}'
    print(f'Strict bound verified: max|Delta_disc|={max_delta_disc:.4f}, max|Delta_glob|={max_delta_glob:.4f} < {alpha_disc}', flush=True)

    # Save cached logits/probs for downstream unified Stage 1+2 and plotting
    u_map = dict(zip(eval_union.actual_source_sha256, range(len(eval_union))))
    sig = lambda z: 1.0 / (1.0 + np.exp(-z))
    p_map = dict(
        global_b0=sig(z0_u.astype(np.float64)),
        legacy_global_pair=legacy_gp_all[ei_u],
        resglobal_320=sig(z_glob[:, 0]),
        resdisc_low=sig(z_disc[:, 1]),
        resdisc_native=sig(z_disc[:, 0]),
    )
    z_map = dict(
        global_b0=z0_u.astype(np.float64),
        resglobal_320=z_glob[:, 0],
        resdisc_low=z_disc[:, 1],
        resdisc_native=z_disc[:, 0],
    )
    np.savez(OUT_RUN / 'eval-predictions.npz',
             actual_source_sha256=eval_union.actual_source_sha256.to_numpy(),
             z0=z0_u, z_resdisc_native=z_disc[:, 0], z_resdisc_low=z_disc[:, 1],
             z_resglobal=z_glob[:, 0], legacy_global_pair=legacy_gp_all[ei_u])

    # Fit clinical thresholds STRICTLY on 2,046 validation photos
    val_u_ids = np.array([u_map[h] for h in val_df.actual_source_sha256])
    y_val = val_df.label.to_numpy()
    val_thresholds = {m: fit_val_thresholds(y_val, p_map[m][val_u_ids]) for m in p_map}
    # Common clinical thresholds derived from global B0 on validation (for fair shared-threshold triage!)
    shared_val_thresholds = val_thresholds['global_b0']

    stratum_results = []
    paired_results = []
    certified_results = []
    source_rows = []
    budget_rows = []

    for scope in ['disease_evaluation', 'publication_evaluation']:
        df = table[table.role.eq(scope) & ~table.actual_source_sha256.isin(train_hashes | val_hashes)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
        uid = np.array([u_map[h] for h in df.actual_source_sha256])
        y = df.label.to_numpy()
        grp = df.related_group.to_numpy()
        side = np.maximum(df.original_width.to_numpy(), df.original_height.to_numpy())
        fb = (df.locator_fallback.astype(str).str.lower() == 'true').to_numpy()
        no_mir = (df.source != 'glaucoma_third_party_mirror').to_numpy()

        strata = [
            ('ALL', np.ones(len(df), dtype=bool)),
            ('HIRES_CLINICAL', (side >= 1000) & (~fb) & no_mir),
            ('LOWRES_FULLFIELD', (side < 1000) & (~fb) & no_mir),
            ('FALLBACK_PRECROP', fb & no_mir),
        ]
        if (~no_mir).any():
            strata.append(('G1020_MIRROR', ~no_mir))

        # 1. Stratum metrics at thr=0.5 AND at validation-calibrated clinical thresholds
        for s_name, mask in strata:
            if mask.sum() == 0:
                continue
            ym = y[mask]; gm = grp[mask]
            for m_name in ['global_b0', 'legacy_global_pair', 'resglobal_320', 'resdisc_low', 'resdisc_native']:
                pm = p_map[m_name][uid][mask]
                for thr_key in ['thr_05', 'thr_95', 'thr_90', 'thr_w2', 'thr_w4']:
                    # Evaluate BOTH model-specific calibrated threshold AND shared global threshold
                    thr_val = val_thresholds[m_name][thr_key]
                    rec = calc_metrics(ym, pm, thr=thr_val)
                    rec.update(scope=scope, stratum=s_name, model=m_name, thr_rule=thr_key, calibration='own_val')
                    stratum_results.append(rec)
                    if thr_key != 'thr_05':
                        thr_sh = shared_val_thresholds[thr_key]
                        rec2 = calc_metrics(ym, pm, thr=thr_sh)
                        rec2.update(scope=scope, stratum=s_name, model=m_name, thr_rule=thr_key, calibration='shared_global_val')
                        stratum_results.append(rec2)

            # Paired bootstrap CIs at thr=0.5 and shared thr_95 / thr_w2 on ALL and HIRES_CLINICAL
            if s_name in ('ALL', 'HIRES_CLINICAL', 'LOWRES_FULLFIELD', 'FALLBACK_PRECROP'):
                for thr_key in ['thr_05', 'thr_95', 'thr_w2']:
                    t_use = shared_val_thresholds[thr_key]
                    for cand, ctrl in [
                        ('resdisc_native', 'global_b0'),
                        ('resdisc_native', 'resdisc_low'),
                        ('resdisc_native', 'resglobal_320'),
                        ('resdisc_native', 'legacy_global_pair'),
                        ('resglobal_320', 'global_b0'),
                    ]:
                        pa = p_map[cand][uid][mask]; pb = p_map[ctrl][uid][mask]
                        d_err = ((pa > t_use) != ym).astype(int) - ((pb > t_use) != ym).astype(int)
                        d_fn = (((ym == 1) & (pa <= t_use)).astype(int) - ((ym == 1) & (pb <= t_use)).astype(int))
                        d_brier = (pa - ym) ** 2 - (pb - ym) ** 2
                        ci_err = paired_difference(d_err, gm, 2000, 20261202)
                        ci_brier = paired_difference(d_brier, gm, 2000, 20261202)
                        paired_results.append(dict(
                            scope=scope, stratum=s_name, thr_rule=thr_key, threshold=t_use,
                            candidate=cand, control=ctrl,
                            errors_delta=int(d_err.sum()), fn_delta=int(d_fn.sum()),
                            error_rate_delta=ci_err['error_rate_delta'],
                            error_rate_ci95=ci_err['interval_95'],
                            brier_delta=ci_brier['error_rate_delta'],
                            brier_ci95=ci_brier['interval_95'],
                        ))

        # 2. Mathematical Certificate Verification at ALL 5 clinical thresholds (using shared threshold tau)
        z0_s = z_map['global_b0'][uid]
        for thr_key, tau in shared_val_thresholds.items():
            cert_mask = certified_escalation_mask(z0_s, tau, alpha_disc)
            for m_name in ['resdisc_native', 'resdisc_low', 'resglobal_320']:
                zm = z_map[m_name][uid]
                z_sparse = np.where(cert_mask, zm, z0_s)
                p_sparse = sig(z_sparse)
                p_full = sig(zm)
                diffs = int(((p_sparse > tau) != (p_full > tau)).sum())
                assert diffs == 0, f'CERTIFIED THEOREM VIOLATED: {scope} {thr_key} {m_name} diffs={diffs}'
                calls = int(cert_mask.sum())
                pkts = int((cert_mask & (~fb)).sum()) if m_name == 'resdisc_native' else 0
                full_pkts = int((~fb).sum()) if m_name == 'resdisc_native' else 0
                rec = calc_metrics(y, p_sparse, thr=tau)
                rec.update(
                    scope=scope, thr_rule=thr_key, model=m_name,
                    alpha_max=alpha_disc,
                    certified_calls=calls,
                    certified_call_pct=round(100.0 * calls / len(df), 2),
                    call_reduction_pct=round(100.0 * (1.0 - calls / len(df)), 2),
                    certified_native_packets=pkts,
                    full_native_packets=full_pkts,
                    packet_reduction_pct=round(100.0 * (1.0 - pkts / max(1, full_pkts)), 2) if full_pkts else 0.0,
                    binary_diffs_vs_all_read=diffs,
                    # Also evaluate on HIRES_CLINICAL subset
                    hires_auc=float(roc_auc_score(y[(side >= 1000) & (~fb) & no_mir], p_sparse[(side >= 1000) & (~fb) & no_mir])),
                    hires_s95=sens_at_spec(y[(side >= 1000) & (~fb) & no_mir], p_sparse[(side >= 1000) & (~fb) & no_mir], 0.95),
                    hires_errors=int(((p_sparse[(side >= 1000) & (~fb) & no_mir] > tau) != y[(side >= 1000) & (~fb) & no_mir]).sum()),
                )
                certified_results.append(rec)

        # 3. Budgeted triage curves at thr=0.50 and thr=thr_95
        for thr_key in ['thr_05', 'thr_95']:
            tau = shared_val_thresholds[thr_key]
            for frac in [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60, 1.0]:
                bmask = budgeted_escalation_mask(z0_s, tau, frac)
                for m_name in ['resdisc_native', 'resdisc_low', 'resglobal_320']:
                    zm = z_map[m_name][uid]
                    p_sp = sig(np.where(bmask, zm, z0_s))
                    p_fl = sig(zm)
                    diffs = int(((p_sp > tau) != (p_fl > tau)).sum())
                    pkts = int((bmask & (~fb)).sum()) if m_name == 'resdisc_native' else 0
                    m_all = calc_metrics(y, p_sp, thr=tau)
                    hmask = (side >= 1000) & (~fb) & no_mir
                    m_hi = calc_metrics(y[hmask], p_sp[hmask], thr=tau)
                    budget_rows.append(dict(
                        scope=scope, thr_rule=thr_key, fraction=frac, model=m_name,
                        calls=int(bmask.sum()), native_packets=pkts,
                        diffs_vs_full=diffs,
                        errors=m_all['errors'], fn=m_all['fn'], fp=m_all['fp'],
                        brier=m_all['brier'], auc=m_all['auc'], s95=m_all['sens_at_95spec'],
                        hires_errors=m_hi['errors'], hires_fn=m_hi['fn'], hires_fp=m_hi['fp'],
                        hires_brier=m_hi['brier'], hires_auc=m_hi['auc'], hires_s95=m_hi['sens_at_95spec'],
                    ))

        # 4. Per-source breakdown at thr=0.5
        for src, g in df.groupby('source'):
            ix = g.index.to_numpy()
            yg = y[ix]
            row = dict(scope=scope, source=src, images=int(len(g)), positives=int(yg.sum()),
                       median_px=int(np.median(side[ix])), fallback_count=int(fb[ix].sum()))
            for m_name in ['global_b0', 'legacy_global_pair', 'resglobal_320', 'resdisc_low', 'resdisc_native']:
                pg = p_map[m_name][uid][ix]
                row[f'{m_name}_err'] = int(((pg > 0.5) != yg).sum())
                row[f'{m_name}_fn'] = int(((yg == 1) & (pg <= 0.5)).sum())
                row[f'{m_name}_brier'] = round(float(np.mean((pg - yg) ** 2)), 4)
                row[f'{m_name}_auc'] = round(float(roc_auc_score(yg, pg)), 4) if len(np.unique(yg)) == 2 else None
            source_rows.append(row)

    pd.DataFrame(source_rows).to_csv(OUT_RUN / 'source-breakdown.csv', index=False)
    pd.DataFrame(budget_rows).to_csv(OUT_RUN / 'budget-curves.csv', index=False)

    summary = dict(
        status='complete',
        alpha_max=alpha_disc,
        resdisc_selected_update=upd_disc,
        resglobal_selected_update=upd_glob,
        max_observed_abs_delta=dict(resdisc=max_delta_disc, resglobal=max_delta_glob),
        validation_thresholds=val_thresholds,
        shared_validation_thresholds=shared_val_thresholds,
        stratum_results=stratum_results,
        paired_contrasts=paired_results,
        certified_sparse_results=certified_results,
        elapsed_seconds=round(time.time() - started, 1),
        code_sha256=sha256(Path(__file__)),
    )
    (OUT_RUN / 'evaluation-summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(f'Saved evaluation-summary.json in {time.time() - started:.1f}s', flush=True)

    # Print crisp executive readout for verification
    for scope in ['disease_evaluation', 'publication_evaluation']:
        print(f'\n==================== {scope} ====================')
        for s_name in ['ALL', 'HIRES_CLINICAL', 'LOWRES_FULLFIELD', 'FALLBACK_PRECROP']:
            rows_s = [r for r in stratum_results if r['scope'] == scope and r['stratum'] == s_name and r['thr_rule'] == 'thr_05']
            if not rows_s:
                continue
            print(f'--- Stratum: {s_name} (N={rows_s[0]["images"]}) @ thr=0.5 ---')
            for r in rows_s:
                print(f"  {r['model']:20s}: err={r['errors']:4d} (fn={r['fn']:3d}, fp={r['fp']:3d}) brier={r['brier']:.4f} auc={r['auc']:.4f} s95={r['sens_at_95spec']:.3f}")
        print('--- Certified Sparse Operating Points (0 binary diffs guaranteed!) ---')
        for r in certified_results:
            if r['scope'] == scope and r['model'] == 'resdisc_native':
                print(f"  {r['thr_rule']:7s} (tau={r['threshold']:.3f}): calls={r['certified_call_pct']:5.1f}% (-{r['call_reduction_pct']:4.1f}%) pkts={r['certified_native_packets']:4d} (-{r['packet_reduction_pct']:4.1f}%) | err={r['errors']:4d} fn={r['fn']:3d} fp={r['fp']:3d} | diffs={r['binary_diffs_vs_all_read']}")


if __name__ == '__main__':
    main()
