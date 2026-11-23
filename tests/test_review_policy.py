import itertools
import unittest

import numpy as np
from training.review_policy import capacity_selection, expected_review_gain, prior_shift_probability


class ReviewPolicyTests(unittest.TestCase):
    def test_weighted_capacity_matches_explicit_repeated_photographs(self):
        order=np.array([2,0,3,1])
        weights=np.array([[2,3,1,2],[1,0,4,2]],float)
        capacity=np.array([3,4],float)
        selected=capacity_selection(order,weights,capacity)
        for i,w in enumerate(weights):
            repeated=np.repeat(order,w[order].astype(int))[:int(capacity[i])]
            explicit=np.array([(repeated==j).sum() for j in order])
            np.testing.assert_array_equal(selected[i],explicit)
        fractional=capacity_selection([0,1],np.array([[.3,.7]]),np.array([.5]))
        np.testing.assert_allclose(fractional,[[.3,.2]])
    def test_gain_ranking_minimizes_expected_final_cost_at_fixed_capacity(self):
        p = np.array([.02, .20, .48, .55, .80, .98])
        called = np.array([False, False, False, True, True, True])
        gain = expected_review_gain(p, called, sensitivity=.86, specificity=.964,
                                    false_negative_cost=10)
        before = np.where(called, 1-p, 10*p)
        after = 10*p*.14+(1-p)*.036
        costs = {subset: before.sum() + sum(after[i]-before[i] for i in subset)
                 for subset in itertools.combinations(range(len(p)), 2)}
        selected = tuple(sorted(np.argsort(-gain)[:2]))
        self.assertAlmostEqual(costs[selected], min(costs.values()))

    def test_review_can_increase_misses_when_replacing_correct_positive_calls(self):
        gain = expected_review_gain(np.array([1., 1.]), np.array([False, True]),
                                    sensitivity=.86, specificity=1, false_negative_cost=1,
                                    false_positive_cost=0)
        np.testing.assert_allclose(gain, [.86, -.14])

    def test_perfect_reader_gain_is_conditional_error_probability(self):
        gain = expected_review_gain(np.array([.2, .8]), np.array([False, True]))
        np.testing.assert_allclose(gain, [.2, .2])

    def test_prior_correction_reproduces_target_prevalence_for_uninformative_scores(self):
        np.testing.assert_allclose(prior_shift_probability([.5, 0, 1], .5, .032), [.032, 0, 1])
        np.testing.assert_allclose(prior_shift_probability([.2, .8], .3, .3), [.2, .8])
        with self.assertRaises(ValueError):
            prior_shift_probability([.2], .5, 0)

    def test_invalid_probabilities_and_reader_parameters_are_rejected(self):
        for p, se, sp in [([np.nan], .86, .964), ([1.1], .86, .964), ([.5], 1.1, .964)]:
            with self.assertRaises(ValueError):
                expected_review_gain(p, [False], sensitivity=se, specificity=sp)


if __name__ == '__main__':
    unittest.main()
