"""Unit tests for certifiable bounded-residual optic-disc updating and triage guarantees."""
import numpy as np
import torch
from training.certifiable_resdisc import (
    BoundedResidualDiscNet,
    ResidualUpdateHead,
    budgeted_escalation_mask,
    certified_escalation_mask,
    cheap_meta_features,
    np_logits,
)


def test_zero_init_matches_global_baseline():
    net = BoundedResidualDiscNet(global_dim=16, meta_dim=5, alpha_max=2.5).eval()
    x = torch.randn(4, 3, 64, 64)
    z0 = torch.tensor([-2.5, -0.3, 0.4, 3.1])
    hg = torch.randn(4, 16)
    meta = torch.randn(4, 5)
    with torch.inference_mode():
        zv = net(x, z0, hg, meta)
    assert torch.allclose(zv, z0, atol=1e-6)


def test_strict_bounded_delta_even_under_extreme_weights():
    head = ResidualUpdateHead(global_dim=16, local_dim=32, meta_dim=5, alpha_max=2.2).eval()
    with torch.no_grad():
        head.head[-1].weight.fill_(50.0)
        head.head[-1].bias.fill_(100.0)
    hg = torch.randn(100, 16) * 10
    hl = torch.randn(100, 32) * 10
    meta = torch.randn(100, 5) * 10
    delta = head.bounded_delta(hg, hl, meta)
    assert torch.all(delta.abs() <= 2.2 + 1e-6)


def test_availability_zero_ignores_local_features():
    head = ResidualUpdateHead(global_dim=8, local_dim=16, meta_dim=5, alpha_max=2.5).eval()
    with torch.no_grad():
        head.head[-1].weight.normal_(0, 1.0)
    z0 = torch.tensor([-1.0, 0.2, 1.5])
    hg = torch.randn(3, 8)
    meta = torch.randn(3, 5)
    out1 = head(z0, hg, torch.zeros(3, 16), meta, available=torch.zeros(3))
    out2 = head(z0, hg, torch.randn(3, 16) * 100, meta, available=torch.zeros(3))
    assert torch.allclose(out1, z0) and torch.allclose(out2, z0)


def test_mathematical_certificate_zero_flips_across_clinical_thresholds():
    rng = np.random.default_rng(20261202)
    alpha_max = 2.5
    z0 = rng.normal(0.0, 3.0, size=5000)
    # Worst-case adversarial bounded residual strictly inside (-alpha_max, +alpha_max)
    delta = np.tanh(rng.normal(0.0, 4.0, size=5000)) * (alpha_max - 1e-6)
    zv = z0 + delta
    for tau in [0.1, 0.25, 0.5, 0.72, 0.9]:
        thr = float(np_logits(tau))
        mask = certified_escalation_mask(z0, tau, alpha_max)
        sparse_z = np.where(mask, zv, z0)
        diffs = int(((sparse_z > thr) != (zv > thr)).sum())
        assert diffs == 0, f'Certificate violated at tau={tau}: {diffs} diffs'


def test_budgeted_mask_and_cheap_meta_shape():
    z0 = np.array([-3.0, -0.1, 0.2, 2.5, 0.05])
    mask = budgeted_escalation_mask(z0, 0.5, 0.4)
    assert mask.sum() == 2
    assert mask[4] and mask[1]
    meta = cheap_meta_features(z0, [2000]*5, [1500]*5, [45]*5, [0, 0, 1, 0, 0])
    assert meta.shape == (5, 5) and np.all(np.isfinite(meta))
