import numpy as np
import pytest

from training.task_capture import capture_states, action_targets, allocate, outcome
from training.active_capture import capture_parameters, simulate_capture


def test_cumulative_corrections_preserve_remaining_defects():
    rng = np.random.default_rng(7)
    reference = rng.integers(0,256,(128,128,3),dtype=np.uint8)
    p = capture_parameters(11,7)
    states = capture_states(reference,p)
    assert np.array_equal(states[0],simulate_capture(reference,p))
    assert np.array_equal(states[1],simulate_capture(reference,p,'refocus'))
    assert np.array_equal(states[2],simulate_capture(reference,p,'exposure'))
    assert np.array_equal(states[4],simulate_capture(reference,p,'obstruction'))
    assert np.array_equal(states[7],reference)
    assert not np.array_equal(states[3],reference)


def test_task_value_rewards_rescuing_positive_and_avoids_harming_negative():
    scores = np.full((2,8),.2)
    scores[:,1] = .8
    targets = action_targets(scores,np.array([1,0]),.6,'brier')
    assert targets[0,0,0] == pytest.approx(.6)
    assert targets[1,0,0] == pytest.approx(-.6)
    assert targets[0,1,0] == 0
    error = action_targets(scores,np.array([1,0]),.6,'error')
    assert error[0,0,0] == 1 and error[1,0,0] == -1


def test_sequential_allocation_reobserves_and_never_repeats_actions():
    values = np.zeros((2,8,3))
    values[0,0,0] = 3
    values[0,1,1] = 4
    values[1,0,2] = 2
    states, counts, steps = allocate(values,3,sequential=True)
    assert states.tolist() == [3,4]
    assert counts.tolist() == [2,1]
    assert [(r,a) for r,a,_ in steps] == [(0,0),(0,1),(1,2)]
    single, counts, _ = allocate(values,2)
    assert single.tolist() == [1,4] and counts.tolist() == [1,1]
    with pytest.raises(ValueError):allocate(values,3)


def test_budget_allocation_uses_predictions_only_and_outcomes_use_labels():
    values = np.full((2,8,3),-.5)
    values[1,0,2] = .1
    states,counts,_ = allocate(values,1)
    assert states.tolist() == [0,4] and counts.sum() == 1
    scores = np.full((2,8),.2)
    scores[1,4] = .8
    result=outcome(scores,[0,1],np.ones((2,8)),states,.6)
    assert result['errors'] == 0 and result['brier'] == pytest.approx(.04)
