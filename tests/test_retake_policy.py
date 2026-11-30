import numpy as np
import pytest

from training.retake_policy import capture_action, three_way_costs


def test_failed_retake_keeps_first_better_photo_and_routes_to_assessment():
    assert capture_action([.4], .6)['action'] == 'retake'
    result = capture_action([.4, .2], .6)
    assert result['action'] == 'refer'
    assert result['best_capture_index'] == 0
    assert capture_action([.4, .8], .6)['action'] == 'auto'


def test_budget_and_boundary():
    assert capture_action([.6], .6)['action'] == 'auto'
    assert capture_action([.4], .6, max_retakes=0)['action'] == 'refer'
    with pytest.raises(ValueError):
        capture_action([.1, .2, .3], .6)


def test_recoverability_changes_decision_at_fixed_current_risk():
    result = three_way_costs([20, 20, .2], [0, 1, 1], 0)
    assert list(result['action']) == ['refer', 'retake', 'auto']
    assert np.allclose(result['expected_loss'], [10, 1, .2])


def test_success_can_still_leave_substantial_diagnostic_loss():
    assert three_way_costs(20, 1, 12)['action'] == 'refer'
    assert three_way_costs(20, 1, 0, retakes_remaining=0)['action'] == 'refer'
    assert three_way_costs(1, 1, 0)['action'] == 'auto'


@pytest.mark.parametrize('kwargs', [dict(auto_risk=-1), dict(retake_success_probability=1.1),
                                  dict(risk_after_success=float('nan')), dict(retake_cost=-1)])
def test_invalid_inputs(kwargs):
    inputs = dict(auto_risk=1, retake_success_probability=.5, risk_after_success=0)
    inputs.update(kwargs)
    with pytest.raises(ValueError):
        three_way_costs(**inputs)
