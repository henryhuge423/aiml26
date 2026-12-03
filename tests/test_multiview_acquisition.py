import numpy as np
from training.multiview_acquisition import (HISTORIES, HISTORY_INDEX, CHILDREN, seen_states,
    observed_design, auxiliary_design, marginal_targets, allocate_history, forget_memory)


def test_future_photographs_cannot_change_an_observed_history():
    rng = np.random.default_rng(19)
    embedding = rng.normal(size=(2, 8, 3))
    scores = rng.uniform(.1, .9, size=(2, 8))
    quality = rng.uniform(size=(2, 8, 12))
    history = HISTORY_INDEX[(1,)]
    before = observed_design(embedding, scores, quality)[:, history]
    np.testing.assert_allclose(forget_memory(observed_design(embedding, scores, quality)),
                               observed_design(embedding, scores, quality, memory=False))
    unseen = [state for state in range(8) if state not in seen_states((1,))]
    embedding[:, unseen] = 100
    scores[:, unseen] = .99
    quality[:, unseen] = 0
    after = observed_design(embedding, scores, quality)[:, history]
    np.testing.assert_array_equal(before, after)
    assert auxiliary_design(embedding[:, 0], scores[:, 0]).shape[-1] == before.shape[-1]


def test_memory_retains_order_and_does_not_repeat_actions():
    assert len(HISTORIES) == 16
    assert seen_states((0, 1)) == [0, 1, 3]
    assert seen_states((1, 0)) == [0, 2, 3]
    values = np.zeros((1, 16, 3))
    values[0, 0, 1] = 2
    values[0, HISTORY_INDEX[(1,)], 0] = 3
    values[0, HISTORY_INDEX[(1, 0)], 2] = 1
    history, counts, steps = allocate_history(values, 3)
    assert history[0] == HISTORY_INDEX[(1, 0, 2)]
    assert counts[0] == 3
    assert [step[1] for step in steps] == [1, 0, 2]
    assert np.all(CHILDREN[history] == -1)


def test_marginal_value_can_be_negative_and_supports_stopping():
    probability = np.full((1, 16), .8)
    probability[0, HISTORY_INDEX[(0,)]] = .2
    values = marginal_targets(probability, [1])
    assert values[0, 0, 0] < 0
    assert np.all(values[0, HISTORY_INDEX[(0, 1, 2)]] == 0)
    history, counts, steps = allocate_history(-np.ones((1, 16, 3)), 3, stop_nonpositive=True)
    assert history[0] == counts[0] == 0
    assert steps == []


def test_cost_objective_values_a_corrected_miss_and_penalizes_a_new_false_alarm():
    from tools.train_cost_sensitive_acquisition_20261202 import risk_targets
    probability = np.full((2,16),.4)
    probability[:,HISTORY_INDEX[(0,)]] = .6
    target = risk_targets(probability,[1,0],4)
    assert target[0,0,0] > 4
    assert target[1,0,0] < -1
    assert np.all(target[:,HISTORY_INDEX[(0,1,2)]] == 0)
