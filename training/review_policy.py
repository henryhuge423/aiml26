"""Expected value of human replacement, conditional on the automatic call."""
from __future__ import annotations

import numpy as np
from scipy.special import expit, logit


def capacity_selection(order, weights, capacity):
    """Allocate integer or weighted review capacity without using outcomes."""
    order = np.asarray(order, dtype=int)
    weights = np.asarray(weights, dtype=float)
    capacity = np.asarray(capacity, dtype=float)
    if weights.ndim != 2 or capacity.shape != (len(weights),):
        raise ValueError('weights must be a matrix with one capacity per row')
    if not np.isfinite(weights).all() or np.any(weights < 0) or not np.isfinite(capacity).all() or np.any(capacity < 0):
        raise ValueError('weights and capacity must be finite and nonnegative')
    if len(np.unique(order)) != len(order) or np.any(order < 0) or np.any(order >= weights.shape[1]):
        raise ValueError('order must contain unique, in-range photo indices')
    ordered = weights[:, order]
    before = np.cumsum(ordered, axis=1)-ordered
    return np.minimum(ordered, np.maximum(0, capacity[:, None]-before))


def prior_shift_probability(probability, calibration_prevalence, target_prevalence):
    """Bayes odds correction under unchanged class-conditional observations."""
    if not 0 < calibration_prevalence < 1 or not 0 < target_prevalence < 1:
        raise ValueError('prevalence must be strictly between zero and one')
    p = np.asarray(probability, dtype=float)
    if not np.isfinite(p).all() or np.any((p < 0) | (p > 1)):
        raise ValueError('probabilities must be finite and in [0, 1]')
    result = expit(logit(np.clip(p, 1e-12, 1-1e-12)) + logit(target_prevalence) - logit(calibration_prevalence))
    return np.where(p == 0, 0, np.where(p == 1, 1, result))


def expected_review_gain(probability, positive_call, *, sensitivity=1., specificity=1.,
                         false_negative_cost=1., false_positive_cost=1.):
    """Expected reduction in weighted errors when a reader replaces one call.

    Reader sensitivity/specificity must describe the selected case stratum for
    clinical use. Constant values support transparent sensitivity experiments.
    Negative gains mean expected deterioration, even if capacity is available.
    """
    p = np.asarray(probability, dtype=float)
    called = np.asarray(positive_call, dtype=bool)
    if p.shape != called.shape:
        raise ValueError('probabilities and calls must have the same shape')
    if not np.isfinite(p).all() or np.any((p < 0) | (p > 1)):
        raise ValueError('probabilities must be finite and in [0, 1]')
    values = (sensitivity, specificity, false_negative_cost, false_positive_cost)
    if not np.isfinite(values).all() or not 0 <= sensitivity <= 1 or not 0 <= specificity <= 1:
        raise ValueError('invalid reader accuracy or error cost')
    if false_negative_cost < 0 or false_positive_cost < 0:
        raise ValueError('error costs must be nonnegative')
    before = np.where(called, false_positive_cost*(1-p), false_negative_cost*p)
    after = false_negative_cost*p*(1-sensitivity) + false_positive_cost*(1-p)*(1-specificity)
    return before-after
