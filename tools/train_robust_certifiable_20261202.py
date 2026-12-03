"""Fine-tune Stage-2 certifiable bounded-residual models (Robust-ResGlobal-320 &
Robust-ResDisc-2.0x) with analytic paired optical degradations (blur, non-uniform
illumination, glare spots, cataract-like haze), clean-degraded consistency, and
residual calibration regularization — using LIVE frozen Robust-B0 on both views.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS', '4')

import cv2
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import roc_auc_score, roc_curve
import torch
from torchvision.models import efficientnet_b0
from training.certifiable_resdisc import (
    BoundedResidualDiscNet,
    cheap_meta_features,
    np_logits,
)
from training.native_roi import _resize_extent
from training.data import sha256

MANIFEST = ROOT / 'data/prepared/native_roi_20261202/manifest.csv'
ROBUST_B0_CKPT = ROOT / 'runs/robust_backbone_20261202/best.pt'
CLEAN_STAGE2_DIR = ROOT / 'runs/certifiable_resdisc_20261202'
OUT_BASE = ROOT / 'runs/robust_certifiable_20261202'

# Precompute 320x320 coordinate grid once for fast analytic optical degradation
_YY, _XX = np.mgrid[:320, :320].astype(np.float32)
_HAZE_COLOR = np.array([0.70, 0.63, 0.48], dtype=np.float32)


def sens_at_spec(y, p, target=0.95):
    if len(np.unique(y)) < 2:
        return 0.0
    fpr, tpr, _ = roc_curve(y, p)
    ok = np.where(1.0 - fpr >= target)[0]
    return float(tpr[ok[-1]]) if len(ok) else 0.0


def apply_analytic_degradation(rgb_uint8, rng):
    """Exact analytic optical degradation family used to train Robust B0 (zero CoFe/ArcNet code)."""
    field = rgb_uint8.max(2) > 8
    deg = rgb_uint8.astype(np.float32) / 255.0
    sigma = float(rng.uniform(0.6, 3.0))
    deg = cv2.GaussianBlur(deg, (0, 0), sigma)
    cx = float(rng.uniform(0.0, 320.0))
    cy = float(rng.uniform(0.0, 320.0))
    rad = float(rng.uniform(110.0, 230.0))
    light = 0.45 + 0.55 * np.exp(-((_XX - cx) ** 2 + (_YY - cy) ** 2) / (2.0 * rad * rad))
    deg = deg * light[..., None] * float(rng.uniform(0.65, 1.25))
    if rng.random() < 0.5:
        haze = float(rng.uniform(0.10, 0.45))
        deg = (1.0 - haze) * deg + haze * _HAZE_COLOR
    if rng.random() < 0.35:
        sx = float(rng.uniform(60.0, 260.0))
        sy = float(rng.uniform(60.0, 260.0))
        sr = float(rng.uniform(8.0, 32.0))
        spot = float(rng.uniform(0.20, 0.65)) * np.exp(-((_XX - sx) ** 2 + (_YY - sy) ** 2) / (2.0 * sr * sr))
        deg = (1.0 - spot[..., None]) * deg + spot[..., None]
    deg[~field] = 0.0
    return np.rint(np.clip(deg, 0.0, 1.0) * 255.0).astype(np.uint8)


def crop_view_from_thumb(rgb_uint8, box_320, is_fallback, mode):
    if mode == 'resglobal' or is_fallback:
        return rgb_uint8
    im = Image.fromarray(rgb_uint8)
    cropped = _resize_extent(im, tuple(float(v) for v in box_320), 320)
    return np.asarray(cropped, dtype=np.uint8)


class PairedRobustDataset(torch.utils.data.Dataset):
    def __init__(self, rows, mode, train, val_seed=20261203):
        self.rows = rows.reset_index(drop=True)
        self.mode = mode
        self.train = train
        self.val_seed = val_seed
        self.rng = None
        self.global_paths = self.rows.global_path.tolist()
        self.native_paths = self.rows.native_path.tolist()
        self.boxes = [json.loads(b) for b in self.rows.box_320.tolist()]
        self.fb = (self.rows.locator_fallback.astype(str).str.lower() == 'true').to_numpy()
        self.widths = self.rows.original_width.to_numpy().astype(np.float32)
        self.heights = self.rows.original_height.to_numpy().astype(np.float32)
        self.diams = self.rows.disc_diameter_320.to_numpy().astype(np.float32)
        self.labels = self.rows.label.to_numpy().astype(np.float32)

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        with Image.open(ROOT / self.global_paths[i]) as im:
            clean_th = np.asarray(im.convert('RGB'), dtype=np.uint8).copy()
        box = self.boxes[i]
        fb = bool(self.fb[i])

        if self.train:
            if self.rng is None:
                self.rng = np.random.default_rng(torch.initial_seed() % (2**32))
            rng = self.rng
            flipped = rng.random() < 0.5
            if flipped:
                clean_th = clean_th[:, ::-1].copy()
                box = [320 - box[2], box[1], 320 - box[0], box[3]]
            deg_th = apply_analytic_degradation(clean_th, rng)
            if self.mode == 'resdisc' and (not fb) and rng.random() < 0.5:
                with Image.open(ROOT / self.native_paths[i]) as nim:
                    clean_s2 = np.asarray(nim.convert('RGB'), dtype=np.uint8).copy()
                if flipped:
                    clean_s2 = clean_s2[:, ::-1].copy()
            else:
                clean_s2 = crop_view_from_thumb(clean_th, box, fb, self.mode)
            deg_s2 = crop_view_from_thumb(deg_th, box, fb, self.mode)
        else:
            # Deterministic per-image analytic degradation for clean+degraded validation selection
            rng = np.random.default_rng(self.val_seed + i * 7919)
            deg_th = apply_analytic_degradation(clean_th, rng)
            clean_s2 = crop_view_from_thumb(clean_th, box, fb, self.mode)
            deg_s2 = crop_view_from_thumb(deg_th, box, fb, self.mode)

        thumbs = torch.from_numpy(np.stack([clean_th, deg_th], axis=0)).permute(0, 3, 1, 2)
        s2_views = torch.from_numpy(np.stack([clean_s2, deg_s2], axis=0)).permute(0, 3, 1, 2)
        geo = np.array([self.widths[i], self.heights[i], self.diams[i], float(fb)], dtype=np.float32)
        return thumbs, s2_views, geo, self.labels[i], i


def evaluate_val_paired(net, b0, b0_enc, loader, val_df, mean, std):
    net.eval()
    n = len(val_df)
    p0_c = np.empty(n, dtype=np.float64); p0_d = np.empty(n, dtype=np.float64)
    pv_c = np.empty(n, dtype=np.float64); pv_d = np.empty(n, dtype=np.float64)
    max_d = 0.0
    with torch.inference_mode():
        for thumbs, s2_views, geo, _, idx in loader:
            b = thumbs.shape[0]
            th_flat = thumbs.reshape(b * 2, 3, 320, 320).cuda(non_blocking=True).float() / 255.0
            s2_flat = s2_views.reshape(b * 2, 3, 320, 320).cuda(non_blocking=True).float() / 255.0
            with torch.autocast('cuda'):
                hg = b0_enc((th_flat - mean) / std).flatten(1)
                z0 = b0.classifier[1](hg).flatten()
            geo_np = geo.numpy()
            geo_rep = np.repeat(geo_np, 2, axis=0)
            z0_np = z0.float().cpu().numpy()
            meta = torch.from_numpy(cheap_meta_features(
                z0_np, geo_rep[:, 0], geo_rep[:, 1], geo_rep[:, 2], geo_rep[:, 3]
            )).cuda(non_blocking=True)
            with torch.autocast('cuda'):
                zv = net((s2_flat - mean) / std, z0, hg, meta)
            zv_np = zv.float().cpu().numpy()
            max_d = max(max_d, float(np.max(np.abs(zv_np - z0_np))))
            z0_2 = z0_np.reshape(b, 2); zv_2 = zv_np.reshape(b, 2)
            ii = idx.numpy()
            p0_c[ii] = 1.0 / (1.0 + np.exp(-z0_2[:, 0]))
            p0_d[ii] = 1.0 / (1.0 + np.exp(-z0_2[:, 1]))
            pv_c[ii] = 1.0 / (1.0 + np.exp(-zv_2[:, 0]))
            pv_d[ii] = 1.0 / (1.0 + np.exp(-zv_2[:, 1]))

    y = val_df.label.to_numpy()
    bc = float(np.mean((pv_c - y) ** 2))
    bd = float(np.mean((pv_d - y) ** 2))
    b0c = float(np.mean((p0_c - y) ** 2))
    b0d = float(np.mean((p0_d - y) ** 2))
    return dict(
        selection_brier=0.5 * (bc + bd),
        clean_brier=bc,
        deg_brier=bd,
        b0_clean_brier=b0c,
        b0_deg_brier=b0d,
        clean_auc=float(roc_auc_score(y, pv_c)),
        deg_auc=float(roc_auc_score(y, pv_d)),
        b0_deg_auc=float(roc_auc_score(y, p0_d)),
        clean_err=int(((pv_c > 0.5) != y).sum()),
        deg_err=int(((pv_d > 0.5) != y).sum()),
        b0_deg_err=int(((p0_d > 0.5) != y).sum()),
        clean_s95=sens_at_spec(y, pv_c, 0.95),
        deg_s95=sens_at_spec(y, pv_d, 0.95),
        b0_deg_s95=sens_at_spec(y, p0_d, 0.95),
        clean_deg_mae=float(np.mean(np.abs(pv_c - pv_d))),
        max_abs_delta=max_d,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['resglobal', 'resdisc'], required=True)
    parser.add_argument('--updates', type=int, default=1000)
    parser.add_argument('--eval-every', type=int, default=250)
    parser.add_argument('--batch', type=int, default=8)
    parser.add_argument('--accum', type=int, default=2)
    parser.add_argument('--alpha-max', type=float, default=2.5)
    parser.add_argument('--backbone-lr', type=float, default=3e-5)
    parser.add_argument('--head-lr', type=float, default=1.5e-4)
    parser.add_argument('--consistency-weight', type=float, default=0.25)
    parser.add_argument('--delta-l2', type=float, default=0.015)
    parser.add_argument('--aux-weight', type=float, default=0.15)
    parser.add_argument('--workers', type=int, default=0)
    parser.add_argument('--seed', type=int, default=20261203)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--stop-update', type=int, default=None)
    parser.add_argument('--out', default=None)
    args = parser.parse_args()

    out_dir = Path(args.out) if args.out else (OUT_BASE / args.mode)
    out_dir.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    torch.set_num_threads(4)
    cv2.setNumThreads(1)

    table = pd.read_csv(MANIFEST, keep_default_na=False, low_memory=False)
    train_df = table[table.role.eq('train')].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    train_hashes = set(train_df.actual_source_sha256)
    val_df = table[table.role.eq('validation') & ~table.actual_source_sha256.isin(train_hashes)].drop_duplicates('actual_source_sha256').reset_index(drop=True)

    counts = train_df.groupby(['source', 'label']).size().to_dict()
    sample_w = np.array([1.0 / (counts[(r.source, r.label)] ** 0.25) for r in train_df.itertuples()], dtype=np.float64)
    sample_w = sample_w / sample_w.mean()

    sampler = torch.utils.data.WeightedRandomSampler(
        torch.from_numpy(sample_w), args.updates * args.accum * args.batch, replacement=True,
        generator=torch.Generator().manual_seed(args.seed),
    )
    train_loader = torch.utils.data.DataLoader(
        PairedRobustDataset(train_df, args.mode, train=True),
        batch_size=args.batch, sampler=sampler, num_workers=args.workers, pin_memory=True,
    )
    val_loader = torch.utils.data.DataLoader(
        PairedRobustDataset(val_df, args.mode, train=False),
        batch_size=16, shuffle=False, num_workers=args.workers, pin_memory=True,
    )

    # Frozen Robust B0 (+600) — runs live on BOTH clean and degraded views!
    b0 = efficientnet_b0(weights=None)
    b0.classifier[1] = torch.nn.Linear(1280, 1)
    b0.load_state_dict(torch.load(ROBUST_B0_CKPT, map_location='cpu', weights_only=False)['model'])
    b0.cuda().eval()
    for p in b0.parameters():
        p.requires_grad_(False)
    b0_enc = torch.nn.Sequential(b0.features, b0.avgpool).eval()

    # Initialize from our best clean-trained Stage-2 checkpoint
    init_path = CLEAN_STAGE2_DIR / args.mode / 'best.pt'
    init_ckpt = torch.load(init_path, map_location='cpu', weights_only=False)
    net = BoundedResidualDiscNet(global_dim=1280, meta_dim=5, alpha_max=args.alpha_max, dropout=0.2)
    net.load_state_dict(init_ckpt['model'], strict=True)
    net.cuda()

    optimizer = torch.optim.AdamW([
        {'params': net.encoder.parameters(), 'lr': args.backbone_lr, 'weight_decay': 1e-4},
        {'params': net.aux_fc.parameters(), 'lr': args.backbone_lr * 2.0, 'weight_decay': 1e-4},
        {'params': net.fusion.parameters(), 'lr': args.head_lr, 'weight_decay': 1e-2},
    ])
    warmup = min(100, max(5, args.updates // 10))
    def lr_lambda(step):
        if step < warmup:
            return float(step + 1) / float(warmup)
        prog = float(step - warmup) / float(max(1, args.updates - warmup))
        return 0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * prog))
    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)
    scaler = torch.amp.GradScaler('cuda', init_scale=1024.0)

    mean = torch.tensor([0.485, 0.456, 0.406], device='cuda')[None, :, None, None]
    std = torch.tensor([0.229, 0.224, 0.225], device='cuda')[None, :, None, None]

    # Step 0 baseline OR resume cleanly from saved last.pt / best.pt / validation-curve.json
    start_update = 0
    if args.resume and (out_dir / 'last.pt').exists() and (out_dir / 'validation-curve.json').exists():
        last_ck = torch.load(out_dir / 'last.pt', map_location='cpu', weights_only=False)
        best_ck = torch.load(out_dir / 'best.pt', map_location='cpu', weights_only=False)
        net.load_state_dict(last_ck['model'], strict=True)
        start_update = int(last_ck['update'])
        if 'optimizer' in last_ck:
            optimizer.load_state_dict(last_ck['optimizer'])
        if 'scheduler' in last_ck:
            scheduler.load_state_dict(last_ck['scheduler'])
        else:
            for _ in range(start_update):
                scheduler.step()
        curve = json.loads((out_dir / 'validation-curve.json').read_text(encoding='utf-8'))
        val0 = curve[0]
        selected_update = int(best_ck['update'])
        best_brier = float(best_ck['val_metrics']['selection_brier'])
        best_state = {k: v.detach().cpu().clone() for k, v in best_ck['model'].items()}
        print(f'RESUMED {args.mode} from update={start_update}, best={selected_update} (sel_brier={best_brier:.5f})', flush=True)
    else:
        val0 = evaluate_val_paired(net, b0, b0_enc, val_loader, val_df, mean, std)
        val0['update'] = 0
        curve = [val0]
        best_brier = val0['selection_brier']
        selected_update = 0
        best_state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
        print('val update=0 ' + json.dumps(val0), flush=True)

    stop_at = args.stop_update if args.stop_update is not None else args.updates
    started = time.time()
    loss_acc = 0.0
    optimizer.zero_grad(set_to_none=True)

    # Re-create sampler only for remaining steps so resuming doesn't waste time iterating skipped batches!
    rem_updates = max(0, stop_at - start_update)
    if rem_updates > 0:
        rem_sampler = torch.utils.data.WeightedRandomSampler(
            torch.from_numpy(sample_w), rem_updates * args.accum * args.batch, replacement=True,
            generator=torch.Generator().manual_seed(args.seed + start_update * 31),
        )
        train_loader = torch.utils.data.DataLoader(
            PairedRobustDataset(train_df, args.mode, train=True),
            batch_size=args.batch, sampler=rem_sampler, num_workers=args.workers, pin_memory=True,
        )
    else:
        train_loader = []

    for micro, (thumbs, s2_views, geo, y_b, _) in enumerate(train_loader, 1):
        net.train()
        b = thumbs.shape[0]
        th_flat = thumbs.reshape(b * 2, 3, 320, 320).cuda(non_blocking=True).float() / 255.0
        s2_flat = s2_views.reshape(b * 2, 3, 320, 320).cuda(non_blocking=True).float() / 255.0
        y_rep = y_b.unsqueeze(1).expand(b, 2).reshape(-1).cuda(non_blocking=True)

        with torch.inference_mode(), torch.autocast('cuda'):
            hg = b0_enc((th_flat - mean) / std).flatten(1)
            z0 = b0.classifier[1](hg).flatten()
        # Detach / clone outside inference_mode for autograd
        hg = hg.detach().clone()
        z0 = z0.detach().clone()
        geo_rep = np.repeat(geo.numpy(), 2, axis=0)
        meta = torch.from_numpy(cheap_meta_features(
            z0.float().cpu().numpy(), geo_rep[:, 0], geo_rep[:, 1], geo_rep[:, 2], geo_rep[:, 3]
        )).cuda(non_blocking=True)

        with torch.autocast('cuda'):
            zv, aux_logit = net((s2_flat - mean) / std, z0, hg, meta, return_aux=True)
            loss_bce = torch.nn.functional.binary_cross_entropy_with_logits(zv, y_rep)
            probs_2 = zv.sigmoid().reshape(b, 2)
            loss_cons = (probs_2[:, 0] - probs_2[:, 1]).square().mean()
            delta = zv - z0
            loss_cal = delta.square().mean()
            loss_aux = torch.nn.functional.binary_cross_entropy_with_logits(aux_logit, y_rep)
            loss = (loss_bce + args.consistency_weight * loss_cons + args.delta_l2 * loss_cal + args.aux_weight * loss_aux) / args.accum

        scaler.scale(loss).backward()
        loss_acc += float(loss.item()) * args.accum
        if micro % args.accum != 0:
            continue

        update = start_update + (micro // args.accum)
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(net.parameters(), 5.0)
        scaler.step(optimizer)
        scaler.update()
        optimizer.zero_grad(set_to_none=True)
        scheduler.step()

        if update % 100 == 0 or update == stop_at:
            denom = 100 if update % 100 == 0 else max(1, update % 100)
            print(json.dumps(dict(mode=args.mode, update=update, total=args.updates,
                                  loss=round(loss_acc / denom / args.accum, 4),
                                  elapsed_s=round(time.time() - started, 1))), flush=True)
            loss_acc = 0.0

        if update % args.eval_every == 0 or update == stop_at:
            vm = evaluate_val_paired(net, b0, b0_enc, val_loader, val_df, mean, std)
            vm['update'] = update
            curve.append(vm)
            print(f'val update={update} ' + json.dumps(vm), flush=True)
            if vm['selection_brier'] < best_brier:
                best_brier = vm['selection_brier']
                selected_update = update
                best_state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
                torch.save(dict(model=best_state, update=selected_update, alpha_max=args.alpha_max,
                                mode=args.mode, val_metrics=vm), out_dir / 'best.pt')
            torch.save(dict(model={k: v.detach().cpu().clone() for k, v in net.state_dict().items()},
                            optimizer=optimizer.state_dict(), scheduler=scheduler.state_dict(),
                            update=update, alpha_max=args.alpha_max, mode=args.mode,
                            val_metrics=vm), out_dir / 'last.pt')
            (out_dir / 'validation-curve.json').write_text(json.dumps(curve, indent=2), encoding='utf-8')

    if stop_at < args.updates:
        print(f'PAUSED robust_{args.mode} at {stop_at}/{args.updates} (best={selected_update} brier={best_brier:.5f})', flush=True)
        return

    if not (out_dir / 'best.pt').exists():
        torch.save(dict(model=best_state, update=selected_update, alpha_max=args.alpha_max,
                        mode=args.mode, val_metrics=curve[0]), out_dir / 'best.pt')

    summary = dict(
        status='complete',
        mode=args.mode,
        alpha_max=args.alpha_max,
        train_images=len(train_df),
        validation_images=len(val_df),
        selected_update=selected_update,
        final_update=args.updates,
        best_selection_brier=best_brier,
        baseline_selection_brier=val0['selection_brier'],
        curve=curve,
        init_checkpoint=init_path.relative_to(ROOT).as_posix(),
        init_sha256=sha256(init_path),
        best_sha256=sha256(out_dir / 'best.pt'),
        last_sha256=sha256(out_dir / 'last.pt'),
        elapsed_seconds=round(time.time() - started, 1),
        objective='0.5*(BCE_clean+BCE_deg) + 0.25*consistency + 0.015*delta_L2 + 0.15*aux_BCE',
        code_sha256=sha256(Path(__file__)),
    )
    (out_dir / 'training-summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(f'DONE robust_{args.mode} selected={selected_update}/{args.updates} best_sel_brier={best_brier:.5f}', flush=True)


if __name__ == '__main__':
    main()
