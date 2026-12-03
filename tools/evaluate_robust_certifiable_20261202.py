"""Strict 5-benchmark adversarial evaluation of Paired-Degradation Robust Stage-2
Bounded-Residual Models (Robust-ResGlobal-320, Robust-ResDisc-2.0x, and Robust Field-Adaptive
Zero-Upload) against Global Robust B0 and Clean-Trained Stage-2 baselines:

  1. Clean multi-stratum regression & calibration check (8,454 unique eval images)
  2. CoFe optical degradation across all 6,217 cross-source first shots (18 sources)
  3. ArcNet persistent cataract haze across all 6,217 cross-source first shots (18 sources)
  4. Real clinical same-eye low- vs. high-quality consistency (120 Real Fundus + 18 HRF = 138 real pairs)
  5. Practical latency & compute audit (CPU & GPU ms/eye) + 0-diff mathematical certificate checks
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, roc_curve
import torch
from torchvision.models import efficientnet_b0
from tools.evaluate_publication_acquisition_20261202 import paired_difference
from training.certifiable_resdisc import (
    BoundedResidualDiscNet,
    certified_escalation_mask,
    cheap_meta_features,
    np_logits,
)
from training.native_roi import _resize_extent
from training.data import sha256

MANIFEST = ROOT / 'data/prepared/native_roi_20261202/manifest.csv'
PUB_MANIFEST = ROOT / 'data/prepared/publication_acquisition_20261201/manifest.csv'
PUB_CACHE = ROOT / 'runs/publication_acquisition_20261201/cache/evaluation'
ROBUST_B0_CKPT = ROOT / 'runs/robust_backbone_20261202/best.pt'
CLEAN_DIR = ROOT / 'runs/certifiable_resdisc_20261202'
ROBUST_DIR = ROOT / 'runs/robust_certifiable_20261202'


def sig(z):
    return 1.0 / (1.0 + np.exp(-np.asarray(z, dtype=np.float64)))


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
    pos = int((y == 1).sum())
    neg = int((y == 0).sum())
    return dict(
        images=int(len(y)),
        threshold=float(thr),
        errors=fn + fp,
        error_rate=float((fn + fp) / max(1, len(y))),
        fn=fn,
        fp=fp,
        sensitivity=float((pos - fn) / pos) if pos else None,
        specificity=float((neg - fp) / neg) if neg else None,
        brier=float(np.mean((p - y) ** 2)),
        auc=float(roc_auc_score(y, p)) if len(np.unique(y)) == 2 else None,
        sens_at_95spec=sens_at_spec(y, p, 0.95),
        sens_at_90spec=sens_at_spec(y, p, 0.90),
    )


def load_stage2(ckpt_path):
    ck = torch.load(ckpt_path, map_location='cpu', weights_only=False)
    net = BoundedResidualDiscNet(global_dim=1280, meta_dim=5, alpha_max=float(ck['alpha_max']), dropout=0.2)
    net.load_state_dict(ck['model'], strict=True)
    return net.cuda().eval(), float(ck['alpha_max']), int(ck['update'])


def run_batch_stage2(thumbs_u8, boxes, fbs, widths, heights, diams, b0, b0_enc, models_dict, mean, std):
    """Run frozen Robust B0 + all Stage-2 models (zero-upload) on a batch of 320x320 RGB thumbnails."""
    b = len(thumbs_u8)
    t_th = torch.from_numpy(thumbs_u8).permute(0, 3, 1, 2).contiguous().cuda().float() / 255.0
    # Prepare disc-cropped 320x320 views from received thumbnails (0 extra bytes!)
    disc_u8 = np.empty_like(thumbs_u8)
    for i in range(b):
        if fbs[i]:
            disc_u8[i] = thumbs_u8[i]
        else:
            im = Image.fromarray(thumbs_u8[i])
            disc_u8[i] = np.asarray(_resize_extent(im, tuple(float(v) for v in boxes[i]), 320), dtype=np.uint8)
    t_disc = torch.from_numpy(disc_u8).permute(0, 3, 1, 2).contiguous().cuda().float() / 255.0

    with torch.inference_mode(), torch.autocast('cuda'):
        hg = b0_enc((t_th - mean) / std).flatten(1)
        z0 = b0.classifier[1](hg).flatten()
        z0_np = z0.float().cpu().numpy()
        meta = torch.from_numpy(cheap_meta_features(z0_np, widths, heights, diams, fbs)).cuda()
        out = {'global_b0': z0_np}
        for name, (net, uses_disc) in models_dict.items():
            inp = t_disc if uses_disc else t_th
            zv = net((inp - mean) / std, z0, hg, meta)
            out[name] = zv.float().cpu().numpy()
    return out


def eval_clean_cohort(table, b0, b0_enc, models_dict, mean, std, alpha_max):
    """Benchmark 1: Clean 8,454 unique eval images + 2,046 val images (0 overlap)."""
    train_h = set(table.loc[table.role.eq('train'), 'actual_source_sha256'])
    val_df = table[table.role.eq('validation') & ~table.actual_source_sha256.isin(train_h)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    val_h = set(val_df.actual_source_sha256)
    union_df = table[table.role.isin(['validation', 'disease_evaluation', 'publication_evaluation']) & ~table.actual_source_sha256.isin(train_h)].drop_duplicates('actual_source_sha256').reset_index(drop=True)

    n = len(union_df)
    z_all = {k: np.empty(n, dtype=np.float64) for k in ['global_b0'] + list(models_dict.keys())}
    boxes_all = [json.loads(b) for b in union_df.box_320.tolist()]
    fbs_all = (union_df.locator_fallback.astype(str).str.lower() == 'true').to_numpy()
    ws = union_df.original_width.to_numpy().astype(np.float32)
    hs = union_df.original_height.to_numpy().astype(np.float32)
    ds = union_df.disc_diameter_320.to_numpy().astype(np.float32)
    paths = union_df.global_path.tolist()

    t0 = time.time()
    for start in range(0, n, 32):
        end = min(n, start + 32)
        batch_imgs = np.stack([np.asarray(Image.open(ROOT / paths[i]).convert('RGB'), dtype=np.uint8) for i in range(start, end)])
        res = run_batch_stage2(batch_imgs, boxes_all[start:end], fbs_all[start:end],
                               ws[start:end], hs[start:end], ds[start:end], b0, b0_enc, models_dict, mean, std)
        for k, v in res.items():
            z_all[k][start:end] = v
    print(f'[Benchmark 1 Clean] Inferred {n} unique val+eval photos in {time.time()-t0:.1f}s', flush=True)

    # Add field-adaptive zero-upload composites (full-field -> resglobal, fallback -> resdisc)
    z_all['clean_adaptive'] = np.where(fbs_all, z_all['clean_resdisc'], z_all['clean_resglobal'])
    z_all['robust_adaptive'] = np.where(fbs_all, z_all['robust_resdisc'], z_all['robust_resglobal'])

    # Verify strict mathematical bound across all 10,500 images
    max_deltas = {}
    for k in z_all:
        if k == 'global_b0':
            continue
        md = float(np.max(np.abs(z_all[k] - z_all['global_b0'])))
        assert md < alpha_max + 1e-4, f'Bound violated for {k}: {md}'
        max_deltas[k] = round(md, 4)

    u_map = dict(zip(union_df.actual_source_sha256, range(n)))
    val_uid = np.array([u_map[h] for h in val_df.actual_source_sha256])
    y_val = val_df.label.to_numpy()
    p0_val = sig(z_all['global_b0'][val_uid])
    shared_thr = dict(
        thr_05=0.5,
        thr_95=float(np.quantile(p0_val[y_val == 0], 0.95)),
        thr_90=float(np.quantile(p0_val[y_val == 0], 0.90)),
    )

    clean_records = []
    clean_paired = []
    for scope in ['disease_evaluation', 'publication_evaluation']:
        df = table[table.role.eq(scope) & ~table.actual_source_sha256.isin(train_h | val_h)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
        uid = np.array([u_map[h] for h in df.actual_source_sha256])
        y = df.label.to_numpy(); grp = df.related_group.to_numpy()
        side = np.maximum(df.original_width.to_numpy(), df.original_height.to_numpy())
        fb = (df.locator_fallback.astype(str).str.lower() == 'true').to_numpy()
        no_mir = (df.source != 'glaucoma_third_party_mirror').to_numpy()
        z0 = z_all['global_b0'][uid]

        strata = [
            ('ALL', np.ones(len(df), bool)),
            ('HIRES_CLINICAL', (side >= 1000) & (~fb) & no_mir),
            ('LOWRES_FULLFIELD', (side < 1000) & (~fb) & no_mir),
            ('FALLBACK_PRECROP', fb & no_mir),
        ]
        for s_name, mask in strata:
            ym = y[mask]; gm = grp[mask]
            for tk, tau in shared_thr.items():
                if s_name != 'ALL' and tk != 'thr_05':
                    continue
                cm = certified_escalation_mask(z0[mask], tau, alpha_max)
                for mk in ['global_b0', 'clean_resglobal', 'clean_adaptive', 'robust_resglobal', 'robust_resdisc', 'robust_adaptive']:
                    zf = z_all[mk][uid][mask]
                    zs = z0[mask] if mk == 'global_b0' else np.where(cm, zf, z0[mask])
                    pf, ps = sig(zf), sig(zs)
                    diffs = int(((ps > tau) != (pf > tau)).sum())
                    assert diffs == 0
                    rec = calc_metrics(ym, pf, thr=tau)
                    rec.update(scope=scope, stratum=s_name, thr_rule=tk, model=mk,
                               cert_call_pct=0.0 if mk == 'global_b0' else round(100.0 * cm.mean(), 2),
                               diffs_vs_all_read=diffs)
                    clean_records.append(rec)
                if s_name in ('ALL', 'HIRES_CLINICAL'):
                    for cand, ctrl in [('robust_adaptive', 'global_b0'),
                                       ('robust_adaptive', 'clean_adaptive'),
                                       ('robust_resglobal', 'clean_resglobal')]:
                        pa, pb = sig(z_all[cand][uid][mask]), sig(z_all[ctrl][uid][mask])
                        d_err = ((pa > tau) != ym).astype(int) - ((pb > tau) != ym).astype(int)
                        d_fn = (((ym == 1) & (pa <= tau)).astype(int) - ((ym == 1) & (pb <= tau)).astype(int))
                        d_br = (pa - ym) ** 2 - (pb - ym) ** 2
                        ci_e = paired_difference(d_err, gm, 2000, 20261202)
                        ci_b = paired_difference(d_br, gm, 2000, 20261202)
                        clean_paired.append(dict(
                            scope=scope, stratum=s_name, thr_rule=tk, candidate=cand, control=ctrl,
                            d_err=int(d_err.sum()), d_fn=int(d_fn.sum()),
                            err_pp=round(ci_e['error_rate_delta'] * 100, 2),
                            err_ci95_pp=[round(ci_e['interval_95'][0] * 100, 2), round(ci_e['interval_95'][1] * 100, 2)],
                            d_brier=round(ci_b['error_rate_delta'], 4),
                            brier_ci95=[round(ci_b['interval_95'][0], 4), round(ci_b['interval_95'][1], 4)],
                        ))
    return dict(shared_thresholds=shared_thr, max_deltas=max_deltas, records=clean_records, paired=clean_paired), shared_thr


def eval_degraded_6217(table, b0, b0_enc, models_dict, mean, std, alpha_max, shared_thr):
    """Benchmarks 2 & 3: CoFe optical degradation and ArcNet persistent cataract haze on ALL 6,217 photos."""
    pub_m = pd.read_csv(PUB_MANIFEST, keep_default_na=False)
    ev_rows = pub_m[pub_m.role.eq('evaluation')].reset_index(drop=True)

    # Map sample_id -> native_roi manifest metadata (width, height, disc_diameter_320, box_320, locator_fallback)
    m_pub = table[table.role.eq('publication_evaluation')].drop_duplicates('sample_id').set_index('sample_id')
    n = len(ev_rows)
    y = ev_rows.label.to_numpy()
    grp = ev_rows.related_group.to_numpy()
    no_mir = (ev_rows.source != 'glaucoma_third_party_mirror').to_numpy()

    boxes = []; fbs = []; ws = []; hs = []; ds = []
    for sid in ev_rows.sample_id:
        if sid in m_pub.index:
            r = m_pub.loc[sid]
            boxes.append(json.loads(r.box_320))
            fbs.append(str(r.locator_fallback).lower() == 'true')
            ws.append(float(r.original_width)); hs.append(float(r.original_height))
            ds.append(float(r.disc_diameter_320))
        else:
            boxes.append([0, 0, 320, 320]); fbs.append(True); ws.append(320.0); hs.append(320.0); ds.append(45.0)
    fbs = np.asarray(fbs, dtype=bool)
    ws = np.asarray(ws, dtype=np.float32); hs = np.asarray(hs, dtype=np.float32); ds = np.asarray(ds, dtype=np.float32)

    domain_out = {}
    for domain in ['cofe_partial', 'arcnet_partial']:
        t0 = time.time()
        z_dom = {k: np.empty(n, dtype=np.float64) for k in ['global_b0'] + list(models_dict.keys())}
        sids = ev_rows.sample_id.tolist()
        for start in range(0, n, 32):
            end = min(n, start + 32)
            imgs = []
            for i in range(start, end):
                npz_p = PUB_CACHE / sids[i].replace(':', '_') / f'{domain}.npz'
                with np.load(npz_p) as f:
                    imgs.append(f['views'][0].copy())  # exact state-0 degraded first shot!
            batch_imgs = np.stack(imgs)
            res = run_batch_stage2(batch_imgs, boxes[start:end], fbs[start:end],
                                   ws[start:end], hs[start:end], ds[start:end], b0, b0_enc, models_dict, mean, std)
            for k, v in res.items():
                z_dom[k][start:end] = v
        print(f'[Benchmark {domain}] Inferred {n} degraded photos in {time.time()-t0:.1f}s', flush=True)

        z_dom['clean_adaptive'] = np.where(fbs, z_dom['clean_resdisc'], z_dom['clean_resglobal'])
        z_dom['robust_adaptive'] = np.where(fbs, z_dom['robust_resdisc'], z_dom['robust_resglobal'])

        z0 = z_dom['global_b0']
        recs = []; paired = []
        for s_name, mask in [('ALL_6217', np.ones(n, bool)), ('NO_MIRROR_5213', no_mir)]:
            ym = y[mask]; gm = grp[mask]
            for tk in ['thr_05', 'thr_95']:
                tau = shared_thr[tk]
                cm = certified_escalation_mask(z0[mask], tau, alpha_max)
                for mk in ['global_b0', 'clean_resglobal', 'clean_adaptive', 'robust_resglobal', 'robust_resdisc', 'robust_adaptive']:
                    zf = z_dom[mk][mask]
                    zs = z0[mask] if mk == 'global_b0' else np.where(cm, zf, z0[mask])
                    pf, ps = sig(zf), sig(zs)
                    diffs = int(((ps > tau) != (pf > tau)).sum())
                    assert diffs == 0, f'Certificate violated on {domain} {tk} {mk}: {diffs}'
                    # Report BOTH 100% all-read probability metrics AND certified-sparse metrics!
                    m_full = calc_metrics(ym, pf, thr=tau)
                    m_sp = calc_metrics(ym, ps, thr=tau)
                    m_full.update(
                        domain=domain, stratum=s_name, thr_rule=tk, model=mk,
                        cert_call_pct=0.0 if mk == 'global_b0' else round(100.0 * cm.mean(), 2),
                        sparse_brier=round(m_sp['brier'], 4),
                        sparse_auc=round(m_sp['auc'], 4),
                        sparse_s95=round(m_sp['sens_at_95spec'], 4),
                        diffs_vs_all_read=diffs,
                    )
                    recs.append(m_full)
                for cand, ctrl in [('robust_adaptive', 'global_b0'),
                                   ('robust_adaptive', 'clean_adaptive'),
                                   ('robust_resglobal', 'global_b0'),
                                   ('robust_resglobal', 'clean_resglobal')]:
                    pa, pb = sig(z_dom[cand][mask]), sig(z_dom[ctrl][mask])
                    d_err = ((pa > tau) != ym).astype(int) - ((pb > tau) != ym).astype(int)
                    d_fn = (((ym == 1) & (pa <= tau)).astype(int) - ((ym == 1) & (pb <= tau)).astype(int))
                    d_br = (pa - ym) ** 2 - (pb - ym) ** 2
                    ci_e = paired_difference(d_err, gm, 2000, 20261202)
                    ci_b = paired_difference(d_br, gm, 2000, 20261202)
                    paired.append(dict(
                        domain=domain, stratum=s_name, thr_rule=tk, candidate=cand, control=ctrl,
                        d_err=int(d_err.sum()), d_fn=int(d_fn.sum()),
                        err_pp=round(ci_e['error_rate_delta'] * 100, 2),
                        err_ci95_pp=[round(ci_e['interval_95'][0] * 100, 2), round(ci_e['interval_95'][1] * 100, 2)],
                        d_brier=round(ci_b['error_rate_delta'], 4),
                        brier_ci95=[round(ci_b['interval_95'][0], 4), round(ci_b['interval_95'][1], 4)],
                    ))
        domain_out[domain] = dict(records=recs, paired=paired)
    return domain_out


def eval_real_clinical_pairs(b0, b0_enc, models_dict, mean, std, shared_thr):
    """Benchmark 4: Real clinical same-eye low- vs. high-quality consistency (120 Real Fundus + 18 HRF)."""
    pairs = pd.read_csv(ROOT / 'docs/progress/2026-11-29/paired-replay.csv', dtype={'pair_id': str})
    n = len(pairs)
    low_imgs, high_imgs = [], []
    ws, hs = [], []
    with ZipFile(ROOT / 'data/external/real_fundus/Real_Fundus.zip') as zf:
        for r in pairs.itertuples():
            for grade, dest in [('low', low_imgs), ('high', high_imgs)]:
                rel = getattr(r, grade + '_image')
                if r.source == 'Real Fundus':
                    stream = zf.open(rel)
                else:
                    stream = (ROOT / 'data/external_quality/hrf_same_eye_quality_pairs' / rel).open('rb')
                with stream, Image.open(stream) as im:
                    rgb = im.convert('RGB')
                    if grade == 'low':
                        ws.append(float(rgb.size[0])); hs.append(float(rgb.size[1]))
                    side = max(rgb.size)
                    th = ImageOps.pad(rgb, (side, side), color=0).resize((320, 320), Image.Resampling.BILINEAR)
                    dest.append(np.asarray(th, dtype=np.uint8))

    low_arr = np.stack(low_imgs); high_arr = np.stack(high_imgs)
    boxes = [[0, 0, 320, 320]] * n
    fbs = np.zeros(n, dtype=bool)  # real full-field pairs -> ResGlobal-320 route!
    ws = np.asarray(ws, dtype=np.float32); hs = np.asarray(hs, dtype=np.float32)
    ds = np.full(n, 45.0, dtype=np.float32)

    z_low = {k: np.empty(n, dtype=np.float64) for k in ['global_b0'] + list(models_dict.keys())}
    z_high = {k: np.empty(n, dtype=np.float64) for k in ['global_b0'] + list(models_dict.keys())}
    for start in range(0, n, 32):
        end = min(n, start + 32)
        rl = run_batch_stage2(low_arr[start:end], boxes[start:end], fbs[start:end],
                              ws[start:end], hs[start:end], ds[start:end], b0, b0_enc, models_dict, mean, std)
        rh = run_batch_stage2(high_arr[start:end], boxes[start:end], fbs[start:end],
                              ws[start:end], hs[start:end], ds[start:end], b0, b0_enc, models_dict, mean, std)
        for k in rl:
            z_low[k][start:end] = rl[k]
            z_high[k][start:end] = rh[k]

    tau05, tau95 = 0.5, shared_thr['thr_95']
    results = []
    for src_name, mask in [('ALL_138', np.ones(n, bool)),
                           ('Real Fundus (120)', (pairs.source == 'Real Fundus').to_numpy()),
                           ('HRF same-eye (18)', (pairs.source == 'HRF same-eye').to_numpy())]:
        for mk in ['global_b0', 'clean_resglobal', 'robust_resglobal']:
            pl, ph = sig(z_low[mk][mask]), sig(z_high[mk][mask])
            zl, zh = z_low[mk][mask], z_high[mk][mask]
            rho = float(spearmanr(pl, ph).statistic)
            results.append(dict(
                cohort=src_name, pairs=int(mask.sum()), model=mk,
                prob_mae=round(float(np.mean(np.abs(pl - ph))), 4),
                logit_mae=round(float(np.mean(np.abs(zl - zh))), 4),
                flip_rate_05_pct=round(100.0 * float(np.mean((pl > tau05) != (ph > tau05))), 2),
                flips_05=int(((pl > tau05) != (ph > tau05)).sum()),
                flip_rate_95_pct=round(100.0 * float(np.mean((pl > tau95) != (ph > tau95))), 2),
                flips_95=int(((pl > tau95) != (ph > tau95)).sum()),
                spearman_rho=round(rho, 4),
            ))
    print('[Benchmark 4 Real Clinical Pairs] Complete (138 pairs)', flush=True)
    return results


def eval_practical_latency(b0, b0_enc, rob_rg):
    """Benchmark 5: Practical clinic inference latency (CPU single-eye + GPU batch-32)."""
    x_gpu = torch.randn(32, 3, 320, 320, device='cuda')
    meta_gpu = torch.zeros(32, 5, device='cuda')
    with torch.inference_mode(), torch.autocast('cuda'):
        for _ in range(3):
            hg = b0_enc(x_gpu).flatten(1); z0 = b0.classifier[1](hg).flatten()
            _ = rob_rg(x_gpu, z0, hg, meta_gpu)
    torch.cuda.synchronize(); t0 = time.time()
    with torch.inference_mode(), torch.autocast('cuda'):
        for _ in range(20):
            hg = b0_enc(x_gpu).flatten(1); z0 = b0.classifier[1](hg).flatten()
    torch.cuda.synchronize()
    gpu_b0_ms = (time.time() - t0) / (20 * 32) * 1000.0

    torch.cuda.synchronize(); t0 = time.time()
    with torch.inference_mode(), torch.autocast('cuda'):
        for _ in range(20):
            _ = rob_rg(x_gpu, z0, hg, meta_gpu)
    torch.cuda.synchronize()
    gpu_s2_ms = (time.time() - t0) / (20 * 32) * 1000.0

    # CPU single-patient latency (simulating low-cost rural laptop without GPU)
    b0_cpu = efficientnet_b0(weights=None); b0_cpu.classifier[1] = torch.nn.Linear(1280, 1); b0_cpu.eval()
    s2_cpu = BoundedResidualDiscNet(global_dim=1280, meta_dim=5, alpha_max=2.5).eval()
    x_cpu = torch.randn(1, 3, 320, 320)
    m_cpu = torch.zeros(1, 5)
    with torch.inference_mode():
        _ = b0_cpu(x_cpu); _ = s2_cpu(x_cpu, torch.zeros(1), torch.zeros(1, 1280), m_cpu)
    t0 = time.time()
    with torch.inference_mode():
        for _ in range(15):
            _ = b0_cpu(x_cpu)
    cpu_b0_ms = (time.time() - t0) / 15 * 1000.0
    t0 = time.time()
    with torch.inference_mode():
        for _ in range(15):
            _ = s2_cpu(x_cpu, torch.zeros(1), torch.zeros(1, 1280), m_cpu)
    cpu_s2_ms = (time.time() - t0) / 15 * 1000.0

    return dict(
        gpu_b0_ms_per_eye=round(gpu_b0_ms, 2),
        gpu_stage2_r50_ms_per_eye=round(gpu_s2_ms, 2),
        cpu_b0_ms_per_eye=round(cpu_b0_ms, 1),
        cpu_stage2_r50_ms_per_eye=round(cpu_s2_ms, 1),
        cpu_1000_eyes_all_r50_sec=round((cpu_b0_ms + cpu_s2_ms), 1),
        cpu_1000_eyes_cert31pct_sec=round((cpu_b0_ms + 0.313 * cpu_s2_ms), 1),
    )


def main():
    t_start = time.time()
    table = pd.read_csv(MANIFEST, keep_default_na=False, low_memory=False)
    b0 = efficientnet_b0(weights=None)
    b0.classifier[1] = torch.nn.Linear(1280, 1)
    b0.load_state_dict(torch.load(ROBUST_B0_CKPT, map_location='cpu', weights_only=False)['model'])
    b0.cuda().eval()
    b0_enc = torch.nn.Sequential(b0.features, b0.avgpool).eval()

    c_rg, a1, u_crg = load_stage2(CLEAN_DIR / 'resglobal/best.pt')
    c_rd, a2, u_crd = load_stage2(CLEAN_DIR / 'resdisc/best.pt')
    r_rg, a3, u_rrg = load_stage2(ROBUST_DIR / 'resglobal/best.pt')
    r_rd, a4, u_rrd = load_stage2(ROBUST_DIR / 'resdisc/best.pt')
    alpha_max = a3
    assert abs(a1 - alpha_max) < 1e-6 and abs(a2 - alpha_max) < 1e-6 and abs(a4 - alpha_max) < 1e-6

    models_dict = {
        'clean_resglobal': (c_rg, False),
        'clean_resdisc': (c_rd, True),
        'robust_resglobal': (r_rg, False),
        'robust_resdisc': (r_rd, True),
    }
    mean = torch.tensor([0.485, 0.456, 0.406], device='cuda')[None, :, None, None]
    std = torch.tensor([0.229, 0.224, 0.225], device='cuda')[None, :, None, None]

    b1_clean, shared_thr = eval_clean_cohort(table, b0, b0_enc, models_dict, mean, std, alpha_max)
    b23_deg = eval_degraded_6217(table, b0, b0_enc, models_dict, mean, std, alpha_max, shared_thr)
    b4_real = eval_real_clinical_pairs(b0, b0_enc, models_dict, mean, std, shared_thr)
    b5_lat = eval_practical_latency(b0, b0_enc, r_rg)

    summary = dict(
        status='complete',
        alpha_max=alpha_max,
        checkpoints=dict(clean_resglobal=u_crg, clean_resdisc=u_crd,
                         robust_resglobal=u_rrg, robust_resdisc=u_rrd),
        benchmark1_clean=b1_clean,
        benchmark2_cofe_6217=b23_deg['cofe_partial'],
        benchmark3_arcnet_6217=b23_deg['arcnet_partial'],
        benchmark4_real_pairs_138=b4_real,
        benchmark5_latency=b5_lat,
        elapsed_seconds=round(time.time() - t_start, 1),
        code_sha256=sha256(Path(__file__)),
    )
    (ROBUST_DIR / 'five-benchmark-audit.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(f'\nSaved five-benchmark-audit.json in {time.time()-t_start:.1f}s\n')

    # Print transparent executive audit readout
    print('=== BENCHMARK 1: CLEAN REGRESSION & CALIBRATION (Disease ALL 6,965 & HIRES 2,453 @ thr_05 & thr_95) ===')
    for r in b1_clean['records']:
        if r['scope'] == 'disease_evaluation' and r['stratum'] in ('ALL', 'HIRES_CLINICAL') and r['thr_rule'] in ('thr_05', 'thr_95'):
            print(f"  {r['stratum']:14s} {r['thr_rule']:6s} {r['model']:17s} | err={r['errors']:4d} (fn={r['fn']:3d}, fp={r['fp']:3d}) brier={r['brier']:.4f} auc={r['auc']:.4f} s95={r['sens_at_95spec']:.3f} calls={r['cert_call_pct']:4.1f}% diffs={r['diffs_vs_all_read']}")

    for dom_k, dom_lbl in [('cofe_partial', 'BENCHMARK 2: CoFe OPTICAL DEGRADATION (6,217)'),
                           ('arcnet_partial', 'BENCHMARK 3: ArcNet PERSISTENT CATARACT HAZE (6,217)')]:
        print(f'\n=== {dom_lbl} ===')
        for r in b23_deg[dom_k]['records']:
            if r['stratum'] == 'ALL_6217':
                print(f"  {r['thr_rule']:6s} {r['model']:17s} | err={r['errors']:4d} (fn={r['fn']:4d}, fp={r['fp']:3d}) brier={r['brier']:.4f} (sp={r['sparse_brier']:.4f}) auc={r['auc']:.4f} s95={r['sens_at_95spec']:.3f} (sp={r['sparse_s95']:.3f}) calls={r['cert_call_pct']:4.1f}% diffs={r['diffs_vs_all_read']}")
        print('  Paired CIs (ALL_6217):')
        for c in b23_deg[dom_k]['paired']:
            if c['stratum'] == 'ALL_6217':
                print(f"    {c['thr_rule']:6s} {c['candidate']:16s} vs {c['control']:16s}: d_err={c['d_err']:+4d} d_fn={c['d_fn']:+4d} ({c['err_pp']:+.2f} pp {c['err_ci95_pp']}) d_brier={c['d_brier']:+.4f} {c['brier_ci95']}")

    print('\n=== BENCHMARK 4: REAL CLINICAL SAME-EYE LOW vs HIGH QUALITY CONSISTENCY (138 REAL PAIRS) ===')
    for r in b4_real:
        print(f"  {r['cohort']:18s} {r['model']:17s} | prob_MAE={r['prob_mae']:.4f} logit_MAE={r['logit_mae']:.3f} flips@0.5={r['flips_05']:2d}({r['flip_rate_05_pct']:4.1f}%) flips@95={r['flips_95']:2d}({r['flip_rate_95_pct']:4.1f}%) rho={r['spearman_rho']:.4f}")

    print('\n=== BENCHMARK 5: PRACTICAL CLINIC LATENCY ===')
    print(json.dumps(b5_lat, indent=2))


if __name__ == '__main__':
    main()
