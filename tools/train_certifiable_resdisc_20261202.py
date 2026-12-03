"""Train end-to-end certifiable bounded-residual optic-disc updater (ResDisc-2.0x)
and its matched full-field thumbnail control (ResGlobal-320).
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

import numpy as np
import pandas as pd
from PIL import Image, ImageEnhance
from sklearn.metrics import roc_auc_score, roc_curve
import torch
from training.certifiable_resdisc import (
    BoundedResidualDiscNet,
    cheap_meta_features,
    np_logits,
)
from training.data import sha256

MANIFEST = ROOT / 'data/prepared/native_roi_20261202/manifest.csv'
BASE_RUN = ROOT / 'runs/native_roi_20261202'
INIT_LOCAL = BASE_RUN / 'reader/best.pt'
INIT_GLOBAL = ROOT / 'runs/research_followup_20261121/seed20261115/resnet50/validation_checkpoints/update_002400.pt'


def sens_at_spec(y, p, target=0.95):
    if len(np.unique(y)) < 2:
        return 0.0
    fpr, tpr, _ = roc_curve(y, p)
    ok = np.where(1.0 - fpr >= target)[0]
    return float(tpr[ok[-1]]) if len(ok) else 0.0


class ResidualDataset(torch.utils.data.Dataset):
    def __init__(self, rows, z0, hg, meta, mode, train):
        self.rows = rows.reset_index(drop=True)
        self.z0 = z0.astype(np.float32)
        self.hg = hg.astype(np.float32)
        self.meta = meta.astype(np.float32)
        self.mode = mode  # 'resdisc' or 'resglobal'
        self.train = train
        self.rng = None
        self.fb = (self.rows.locator_fallback.astype(str).str.lower() == 'true').to_numpy()
        self.global_paths = self.rows.global_path.tolist()
        self.native_paths = self.rows.native_path.tolist()
        self.low_paths = self.rows.low_path.tolist()
        self.labels = self.rows.label.to_numpy().astype(np.float32)

    def __len__(self):
        return len(self.rows)

    def _load(self, rel_path, augment):
        with Image.open(ROOT / rel_path) as im:
            im = im.convert('RGB')
            if augment:
                if self.rng.random() < 0.5:
                    im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                im = im.rotate(float(self.rng.uniform(-15.0, 15.0)), resample=Image.Resampling.BILINEAR)
                im = ImageEnhance.Brightness(im).enhance(float(self.rng.uniform(0.88, 1.12)))
                im = ImageEnhance.Contrast(im).enhance(float(self.rng.uniform(0.90, 1.10)))
            return np.asarray(im, dtype=np.uint8).copy()

    def __getitem__(self, i):
        if self.rng is None:
            self.rng = np.random.default_rng(torch.initial_seed() % (2**32))
        if self.mode == 'resglobal':
            if self.train:
                arr = self._load(self.global_paths[i], augment=True)
                views = arr[None]
            else:
                arr = self._load(self.global_paths[i], augment=False)
                views = arr[None]
        else:
            # resdisc: fallback always reuses global_path (zero native bytes); non-fallback uses 2.0x native/low.
            if self.fb[i]:
                arr = self._load(self.global_paths[i], augment=self.train)
                views = arr[None] if self.train else np.stack([arr, arr], axis=0)
            elif self.train:
                path = self.native_paths[i] if int(self.rng.integers(2)) == 0 else self.low_paths[i]
                views = self._load(path, augment=True)[None]
            else:
                hi = self._load(self.native_paths[i], augment=False)
                lo = self._load(self.low_paths[i], augment=False)
                views = np.stack([hi, lo], axis=0)
        tensor = torch.from_numpy(views).permute(0, 3, 1, 2)
        return tensor, self.z0[i], self.hg[i], self.meta[i], self.labels[i], i


def evaluate_val(net, loader, val_df, z0_val, mode, mean, std):
    net.eval()
    n = len(val_df)
    n_views = 1 if mode == 'resglobal' else 2
    preds = np.empty((n, n_views), dtype=np.float64)
    deltas = np.empty((n, n_views), dtype=np.float64)
    with torch.inference_mode():
        for views, z0_b, hg_b, meta_b, _, idx_b in loader:
            b, v = views.shape[0], views.shape[1]
            x = views.reshape(b * v, 3, 320, 320).cuda(non_blocking=True).float() / 255.0
            z0_rep = z0_b.unsqueeze(1).expand(b, v).reshape(-1).cuda(non_blocking=True)
            hg_rep = hg_b.unsqueeze(1).expand(b, v, -1).reshape(b * v, -1).cuda(non_blocking=True)
            mt_rep = meta_b.unsqueeze(1).expand(b, v, -1).reshape(b * v, -1).cuda(non_blocking=True)
            with torch.autocast('cuda'):
                zv = net((x - mean) / std, z0_rep, hg_rep, mt_rep)
            zv_np = zv.float().cpu().numpy().reshape(b, v)
            z0_np = z0_b.numpy()[:, None]
            idx_np = idx_b.numpy()
            deltas[idx_np] = zv_np - z0_np
            preds[idx_np] = 1.0 / (1.0 + np.exp(-zv_np))
    y = val_df.label.to_numpy()
    side = np.maximum(val_df.original_width.to_numpy(), val_df.original_height.to_numpy())
    fb = (val_df.locator_fallback.astype(str).str.lower() == 'true').to_numpy()
    hires = (side >= 1000) & (~fb)
    out = {}
    if mode == 'resglobal':
        p = preds[:, 0]
        out['selection_brier'] = float(np.mean((p - y) ** 2))
        out['val_brier'] = out['selection_brier']
        out['val_auc'] = float(roc_auc_score(y, p))
        out['val_err'] = int(((p > 0.5) != y).sum())
        out['val_s95'] = sens_at_spec(y, p, 0.95)
        out['hires_brier'] = float(np.mean((p[hires] - y[hires]) ** 2))
        out['hires_auc'] = float(roc_auc_score(y[hires], p[hires]))
        out['max_abs_delta'] = float(np.max(np.abs(deltas[:, 0])))
    else:
        pn, pl = preds[:, 0], preds[:, 1]
        bn = float(np.mean((pn - y) ** 2))
        bl = float(np.mean((pl - y) ** 2))
        out['selection_brier'] = 0.5 * (bn + bl)
        out['native_brier'] = bn
        out['low_brier'] = bl
        out['native_auc'] = float(roc_auc_score(y, pn))
        out['low_auc'] = float(roc_auc_score(y, pl))
        out['native_err'] = int(((pn > 0.5) != y).sum())
        out['low_err'] = int(((pl > 0.5) != y).sum())
        out['native_s95'] = sens_at_spec(y, pn, 0.95)
        out['hires_native_brier'] = float(np.mean((pn[hires] - y[hires]) ** 2))
        out['hires_low_brier'] = float(np.mean((pl[hires] - y[hires]) ** 2))
        out['hires_native_auc'] = float(roc_auc_score(y[hires], pn[hires]))
        out['hires_low_auc'] = float(roc_auc_score(y[hires], pl[hires]))
        out['max_abs_delta'] = float(np.max(np.abs(deltas)))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['resdisc', 'resglobal'], required=True)
    parser.add_argument('--updates', type=int, default=1500)
    parser.add_argument('--eval-every', type=int, default=300)
    parser.add_argument('--batch', type=int, default=16)
    parser.add_argument('--accum', type=int, default=2)
    parser.add_argument('--alpha-max', type=float, default=2.5)
    parser.add_argument('--backbone-lr', type=float, default=5e-5)
    parser.add_argument('--head-lr', type=float, default=3e-4)
    parser.add_argument('--aux-weight', type=float, default=0.25)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--seed', type=int, default=20261202)
    parser.add_argument('--out', default=None)
    args = parser.parse_args()

    out_dir = Path(args.out) if args.out else (ROOT / 'runs/certifiable_resdisc_20261202' / args.mode)
    out_dir.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    torch.set_num_threads(4)

    table = pd.read_csv(MANIFEST, keep_default_na=False, low_memory=False)
    idx_df = pd.read_csv(BASE_RUN / 'evidence-index.csv', keep_default_na=False)
    lookup = dict(zip(idx_df.sha256, range(len(idx_df))))
    table['ei'] = table.sha256.map(lookup)
    with np.load(BASE_RUN / 'evidence.npz') as f:
        embeddings = f['embeddings'].astype(np.float32)
        primary_p = f['primary'].astype(np.float32)

    train_df = table[table.role.eq('train')].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    train_hashes = set(train_df.actual_source_sha256)
    val_df = table[table.role.eq('validation') & ~table.actual_source_sha256.isin(train_hashes)].drop_duplicates('actual_source_sha256').reset_index(drop=True)

    def build_arrays(df):
        ei = df.ei.to_numpy()
        z0 = np_logits(primary_p[ei]).astype(np.float32)
        hg = embeddings[ei]
        fb = (df.locator_fallback.astype(str).str.lower() == 'true').to_numpy()
        meta = cheap_meta_features(z0, df.original_width.to_numpy(), df.original_height.to_numpy(),
                                   df.disc_diameter_320.to_numpy(), fb)
        return z0, hg, meta

    z0_tr, hg_tr, meta_tr = build_arrays(train_df)
    z0_va, hg_va, meta_va = build_arrays(val_df)

    # Gentle fourth-root source balancing + mild boundary emphasis (1.75x if |z0|<3.0 or wrong)
    counts = train_df.groupby(['source', 'label']).size().to_dict()
    src_w = np.array([1.0 / (counts[(r.source, r.label)] ** 0.25) for r in train_df.itertuples()], dtype=np.float64)
    y_tr = train_df.label.to_numpy()
    hard = (np.abs(z0_tr) < 3.0) | ((z0_tr > 0.0) != (y_tr == 1))
    sample_w = src_w * np.where(hard, 1.75, 1.0)
    sample_w = sample_w / sample_w.mean()

    total_micro = args.updates * args.accum
    sampler = torch.utils.data.WeightedRandomSampler(
        torch.from_numpy(sample_w), total_micro * args.batch, replacement=True,
        generator=torch.Generator().manual_seed(args.seed),
    )
    train_ds = ResidualDataset(train_df, z0_tr, hg_tr, meta_tr, args.mode, train=True)
    val_ds = ResidualDataset(val_df, z0_va, hg_va, meta_va, args.mode, train=False)
    train_loader = torch.utils.data.DataLoader(
        train_ds, batch_size=args.batch, sampler=sampler, num_workers=args.workers,
        pin_memory=True, persistent_workers=args.workers > 0,
    )
    val_loader = torch.utils.data.DataLoader(
        val_ds, batch_size=32, shuffle=False, num_workers=args.workers,
        pin_memory=True, persistent_workers=args.workers > 0,
    )

    init_path = INIT_LOCAL if args.mode == 'resdisc' else INIT_GLOBAL
    net = BoundedResidualDiscNet(global_dim=1280, meta_dim=5, alpha_max=args.alpha_max, dropout=0.2)
    init_ckpt = torch.load(init_path, map_location='cpu', weights_only=False)
    net.load_resnet50_weights(init_ckpt['model'])
    net.cuda()

    optimizer = torch.optim.AdamW([
        {'params': net.encoder.parameters(), 'lr': args.backbone_lr, 'weight_decay': 1e-4},
        {'params': net.aux_fc.parameters(), 'lr': args.backbone_lr * 2.0, 'weight_decay': 1e-4},
        {'params': net.fusion.parameters(), 'lr': args.head_lr, 'weight_decay': 1e-2},
    ])
    warmup = min(150, max(10, args.updates // 10))
    def lr_lambda(step):
        if step < warmup:
            return float(step + 1) / float(warmup)
        progress = float(step - warmup) / float(max(1, args.updates - warmup))
        return 0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * progress))
    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)
    scaler = torch.amp.GradScaler('cuda', init_scale=1024.0)

    mean = torch.tensor([0.485, 0.456, 0.406], device='cuda')[None, :, None, None]
    std = torch.tensor([0.229, 0.224, 0.225], device='cuda')[None, :, None, None]

    # Step 0 exact analytical baseline (zero-init guarantees zv == z0)
    y_va = val_df.label.to_numpy()
    p0_va = 1.0 / (1.0 + np.exp(-z0_va.astype(np.float64)))
    side_va = np.maximum(val_df.original_width.to_numpy(), val_df.original_height.to_numpy())
    fb_va = (val_df.locator_fallback.astype(str).str.lower() == 'true').to_numpy()
    hires_va = (side_va >= 1000) & (~fb_va)
    b0_va = float(np.mean((p0_va - y_va) ** 2))
    a0_va = float(roc_auc_score(y_va, p0_va))
    e0_va = int(((p0_va > 0.5) != y_va).sum())
    s0_va = sens_at_spec(y_va, p0_va, 0.95)
    hb0 = float(np.mean((p0_va[hires_va] - y_va[hires_va]) ** 2))
    ha0 = float(roc_auc_score(y_va[hires_va], p0_va[hires_va]))
    if args.mode == 'resglobal':
        val0 = dict(update=0, selection_brier=b0_va, val_brier=b0_va, val_auc=a0_va, val_err=e0_va,
                    val_s95=s0_va, hires_brier=hb0, hires_auc=ha0, max_abs_delta=0.0)
    else:
        val0 = dict(update=0, selection_brier=b0_va, native_brier=b0_va, low_brier=b0_va,
                    native_auc=a0_va, low_auc=a0_va, native_err=e0_va, low_err=e0_va, native_s95=s0_va,
                    hires_native_brier=hb0, hires_low_brier=hb0, hires_native_auc=ha0, hires_low_auc=ha0,
                    max_abs_delta=0.0)
    curve = [val0]
    best_brier = val0['selection_brier']
    selected_update = 0
    best_state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
    print('val update=0 ' + json.dumps(val0), flush=True)

    started = time.time()
    loss_acc = 0.0
    rng = np.random.default_rng(args.seed + 17)
    optimizer.zero_grad(set_to_none=True)

    for micro, (views, z0_b, hg_b, meta_b, y_b, _) in enumerate(train_loader, 1):
        net.train()
        x = views[:, 0].cuda(non_blocking=True).float() / 255.0
        z0_raw = z0_b.cuda(non_blocking=True)
        hg = hg_b.cuda(non_blocking=True)
        meta = meta_b.cuda(non_blocking=True)
        y = y_b.cuda(non_blocking=True)

        # Logit-margin attenuation + jitter during training ONLY to counter frozen-base train overconfidence
        b = len(y)
        scales = rng.uniform(0.45, 0.90, size=b).astype(np.float32)
        drop = rng.random(size=b) < 0.15
        scales[drop] = 0.0
        jitter = rng.normal(0.0, 0.35, size=b).astype(np.float32)
        z0_noisy = z0_raw * torch.from_numpy(scales).cuda(non_blocking=True) + torch.from_numpy(jitter).cuda(non_blocking=True)

        with torch.autocast('cuda'):
            zv, aux_logit = net((x - mean) / std, z0_noisy, hg, meta, return_aux=True)
            loss_main = torch.nn.functional.binary_cross_entropy_with_logits(zv, y)
            loss_aux = torch.nn.functional.binary_cross_entropy_with_logits(aux_logit, y)
            loss = (loss_main + args.aux_weight * loss_aux) / args.accum

        scaler.scale(loss).backward()
        loss_acc += float(loss.item()) * args.accum
        if micro % args.accum != 0:
            continue

        update = micro // args.accum
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(net.parameters(), 5.0)
        scaler.step(optimizer)
        scaler.update()
        optimizer.zero_grad(set_to_none=True)
        scheduler.step()

        if update % 100 == 0 or update == args.updates:
            elapsed = time.time() - started
            print(json.dumps(dict(mode=args.mode, update=update, total=args.updates,
                                  loss=round(loss_acc / (100 if update % 100 == 0 else (update % 100)) / args.accum, 4),
                                  elapsed_s=round(elapsed, 1))), flush=True)
            loss_acc = 0.0

        if update % args.eval_every == 0 or update == args.updates:
            val_metrics = evaluate_val(net, val_loader, val_df, z0_va, args.mode, mean, std)
            val_metrics['update'] = update
            curve.append(val_metrics)
            print(f'val update={update} ' + json.dumps(val_metrics), flush=True)
            if val_metrics['selection_brier'] < best_brier:
                best_brier = val_metrics['selection_brier']
                selected_update = update
                best_state = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
                torch.save(dict(model=best_state, update=selected_update, alpha_max=args.alpha_max,
                                mode=args.mode, val_metrics=val_metrics), out_dir / 'best.pt')
            torch.save(dict(model={k: v.detach().cpu().clone() for k, v in net.state_dict().items()},
                            update=update, alpha_max=args.alpha_max, mode=args.mode,
                            val_metrics=val_metrics), out_dir / 'last.pt')
            (out_dir / 'validation-curve.json').write_text(json.dumps(curve, indent=2), encoding='utf-8')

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
        baseline_val_brier=val0['selection_brier'],
        curve=curve,
        init_checkpoint=init_path.relative_to(ROOT).as_posix(),
        init_sha256=sha256(init_path),
        best_sha256=sha256(out_dir / 'best.pt'),
        last_sha256=sha256(out_dir / 'last.pt'),
        elapsed_seconds=round(time.time() - started, 1),
        code_sha256=sha256(Path(__file__)),
    )
    (out_dir / 'training-summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print('DONE ' + args.mode + f' selected={selected_update}/{args.updates} best_brier={best_brier:.5f}', flush=True)


if __name__ == '__main__':
    main()
