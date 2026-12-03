import numpy as np

from tools.evaluate_publication_acquisition_20261202 import paired_difference


def test_paired_difference_resamples_entire_association_groups():
    # The two positive differences belong to one group and always move together.
    result = paired_difference(np.array([1, 1, -1]), ['a', 'a', 'b'], draws=2000, seed=42)
    assert result['groups'] == 2
    assert result['error_rate_delta'] == 1 / 3
    assert result['interval_95'] == [-1, 1]


def test_paired_difference_keeps_exact_zero_when_policies_agree():
    result = paired_difference(np.array([0, 0, 0]), ['a', 'b', 'b'], draws=100, seed=42)
    assert result['interval_95'] == [0, 0]
