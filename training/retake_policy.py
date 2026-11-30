"""Capture selection and a one-retake decision with explicit assumed costs."""
from __future__ import annotations

import numpy as np


def _finite_nonnegative(name, value):
    array = np.asarray(value, dtype=float)
    if not np.isfinite(array).all() or np.any(array < 0):
        raise ValueError(f'{name} must be finite and nonnegative')
    return array


def capture_action(quality_scores, threshold, *, max_retakes=1):
    """Retain the best observed capture; stop after a bounded number of retakes.

    Scores must already be on the same scale. A failed capture-quality gate
    routes to assessment, never to an automatic disease-negative decision.
    """
    q = np.asarray(quality_scores, dtype=float)
    if q.ndim != 1 or not len(q) or not np.isfinite(q).all():
        raise ValueError('at least one finite observed quality score is required')
    if not np.isfinite(threshold):
        raise ValueError('threshold must be finite')
    if isinstance(max_retakes, bool) or not isinstance(max_retakes, int) or max_retakes < 0:
        raise ValueError('max_retakes must be a nonnegative integer')
    if len(q) > max_retakes + 1:
        raise ValueError('capture count exceeds the allowed budget')
    best = int(np.argmax(q))  # Ties keep the earlier capture.
    action = ('auto' if q[best] >= threshold else
              'retake' if len(q) < max_retakes + 1 else 'refer')
    return {'action': action, 'best_capture_index': best, 'best_quality': float(q[best])}


def three_way_costs(auto_risk, retake_success_probability, risk_after_success, *,
                    retake_cost=1., referral_cost=10., retakes_remaining=1):
    """Choose auto, one retake, or specialist assessment by expected loss.

    Success means a usable new capture with the supplied residual risk.
    Failure goes to specialist assessment. Referral cost is assumed to include
    specialist residual diagnostic loss. Recoverability and residual risk
    require capture data; neither is inferred from q inside this function.
    """
    auto = _finite_nonnegative('auto_risk', auto_risk)
    residual = _finite_nonnegative('risk_after_success', risk_after_success)
    rho = _finite_nonnegative('retake_success_probability', retake_success_probability)
    if np.any(rho > 1):
        raise ValueError('retake_success_probability must lie in [0, 1]')
    c_r = _finite_nonnegative('retake_cost', retake_cost)
    c_s = _finite_nonnegative('referral_cost', referral_cost)
    if c_r.ndim or c_s.ndim:
        raise ValueError('cost parameters must be scalar')
    if isinstance(retakes_remaining, bool) or not isinstance(retakes_remaining, int) or retakes_remaining < 0:
        raise ValueError('retakes_remaining must be a nonnegative integer')
    auto, rho, residual = np.broadcast_arrays(auto, rho, residual)
    referral = np.full(auto.shape, float(c_s))
    retake = float(c_r) + rho * residual + (1 - rho) * referral
    if not retakes_remaining:
        retake = np.full(auto.shape, np.inf)
    costs = np.stack([auto, retake, referral], axis=-1)
    # On equal loss, avoid an additional intervention.
    action = np.asarray(['auto', 'retake', 'refer'])[np.argmin(costs, axis=-1)]
    return {'action': action, 'costs': costs, 'expected_loss': np.min(costs, axis=-1)}
