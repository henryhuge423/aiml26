"""Certifiable bounded-residual optic-disc updater for sparse multi-resolution fundus screening.

Given a frozen global thumbnail logit z0 and embedding h_g, the local ResNet-50 encoder
and gated residual head produce a strictly bounded additive update:

    Delta(x) = alpha_max * tanh(raw_update(h_g, h_l, z0, m_geo) / alpha_max)
    z_v(x)   = z0(x) + a_v * Delta(x)

Because |Delta(x)| < alpha_max strictly for all inputs, any case whose initial thumbnail
margin satisfies |z0(x) - logit(tau)| >= alpha_max is mathematically guaranteed to retain
the exact same binary classification at threshold tau whether or not local inference or
native-pixel transmission is executed.
"""
import numpy as np
import torch
from torch import nn
from torchvision.models import resnet50


def np_logits(p):
    p = np.clip(np.asarray(p, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    return np.log(p / (1.0 - p))


def cheap_meta_features(z0, width, height, disc_diam_320, is_fallback):
    """Build 5 thumbnail-only metadata features (zero native-pixel leakage)."""
    z0 = np.asarray(z0, dtype=np.float32)
    side = np.maximum(np.asarray(width, dtype=np.float32), np.asarray(height, dtype=np.float32))
    diam = np.asarray(disc_diam_320, dtype=np.float32)
    fb = np.asarray(is_fallback, dtype=np.float32)
    return np.column_stack([
        np.clip(z0 / 5.0, -3.0, 3.0),
        np.log(np.maximum(side, 320.0) / 320.0),
        np.clip(diam / 100.0, 0.0, 3.2),
        fb,
        (side >= 1000.0).astype(np.float32),
    ]).astype(np.float32)


def certified_escalation_mask(z0, threshold_prob, alpha_max):
    """Exact certified band: cases outside this mask CANNOT flip sign at threshold_prob."""
    thr_logit = float(np_logits(threshold_prob))
    return np.abs(np.asarray(z0, dtype=np.float64) - thr_logit) < float(alpha_max)


def budgeted_escalation_mask(z0, threshold_prob, fraction):
    """Select top ceil(fraction * N) cases closest to the active clinical threshold logit."""
    z0 = np.asarray(z0, dtype=np.float64)
    n = len(z0)
    k = int(np.ceil(float(fraction) * n))
    mask = np.zeros(n, dtype=bool)
    if k <= 0:
        return mask
    thr_logit = float(np_logits(threshold_prob))
    order = np.argsort(np.abs(z0 - thr_logit), kind='stable')
    mask[order[:min(k, n)]] = True
    return mask


class ResidualUpdateHead(nn.Module):
    """Full-embedding gated residual fusion head with strictly bounded tanh update."""

    def __init__(self, global_dim=1280, local_dim=2048, meta_dim=5, proj_dim=256,
                 hidden_dim=128, alpha_max=2.5, dropout=0.2):
        super().__init__()
        self.alpha_max = float(alpha_max)
        self.g_proj = nn.Sequential(nn.LayerNorm(global_dim), nn.Linear(global_dim, proj_dim), nn.SiLU())
        self.l_proj = nn.Sequential(nn.LayerNorm(local_dim), nn.Linear(local_dim, proj_dim), nn.SiLU())
        self.m_proj = nn.Sequential(nn.Linear(meta_dim, 32), nn.SiLU())
        fused_dim = proj_dim * 3 + 32
        self.head = nn.Sequential(
            nn.LayerNorm(fused_dim),
            nn.Dropout(dropout),
            nn.Linear(fused_dim, hidden_dim),
            nn.SiLU(),
            nn.Dropout(dropout * 0.5),
            nn.Linear(hidden_dim, 1),
        )
        # Zero-init final projection so update starts identically at the frozen global baseline z0.
        nn.init.zeros_(self.head[-1].weight)
        nn.init.zeros_(self.head[-1].bias)

    def raw_delta(self, h_g, h_l, meta):
        gp = self.g_proj(h_g)
        lp = self.l_proj(h_l)
        mp = self.m_proj(meta)
        fused = torch.cat([gp, lp, gp * lp, mp], dim=-1)
        return self.head(fused).squeeze(-1)

    def bounded_delta(self, h_g, h_l, meta):
        raw = self.raw_delta(h_g, h_l, meta)
        return self.alpha_max * torch.tanh(raw / self.alpha_max)

    def forward(self, z0, h_g, h_l, meta, available=None):
        delta = self.bounded_delta(h_g, h_l, meta)
        if available is None:
            return z0 + delta
        return z0 + available.to(delta.dtype) * delta


class BoundedResidualDiscNet(nn.Module):
    """End-to-end trainable ResNet-50 local encoder paired with ResidualUpdateHead."""

    def __init__(self, global_dim=1280, meta_dim=5, alpha_max=2.5, dropout=0.2):
        super().__init__()
        backbone = resnet50(weights=None)
        self.encoder = nn.Sequential(*list(backbone.children())[:-1])
        self.aux_fc = nn.Linear(2048, 1)  # training-only auxiliary head; unused at certified inference
        self.fusion = ResidualUpdateHead(
            global_dim=global_dim, local_dim=2048, meta_dim=meta_dim,
            alpha_max=alpha_max, dropout=dropout,
        )
        self.alpha_max = float(alpha_max)

    def load_resnet50_weights(self, state_dict):
        """Load weights from a standard torchvision ResNet-50 checkpoint into self.encoder and aux_fc."""
        ref = resnet50(weights=None)
        ref.fc = nn.Linear(2048, 1)
        ref.load_state_dict(state_dict, strict=True)
        self.encoder.load_state_dict(nn.Sequential(*list(ref.children())[:-1]).state_dict(), strict=True)
        self.aux_fc.load_state_dict(ref.fc.state_dict(), strict=True)

    def encode_local(self, x):
        return self.encoder(x).flatten(1)

    def forward(self, x_crop, z0, h_g, meta, available=None, return_aux=False):
        h_l = self.encode_local(x_crop)
        zv = self.fusion(z0, h_g, h_l, meta, available=available)
        if return_aux:
            return zv, self.aux_fc(h_l).squeeze(-1)
        return zv
