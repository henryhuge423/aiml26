import numpy as np
from training.acquisition_value import targets,planning_values


def test_continuation_value_includes_a_useful_second_action():
    scores=np.full((1,8),.1,dtype=np.float32)
    scores[0,3]=.9
    one,two,future=targets(scores,np.array([1]))
    assert one[0,0,0]==0 and two[0,0,0]>.7
    assert planning_values(one,two)[0,0,0]>.35
    assert future[0,1,1]==scores[0,3]
    assert two[0,1,0]==0


def test_spent_actions_and_last_remaining_action_are_handled():
    scores=np.full((1,8),.1,dtype=np.float32);scores[0,7]=.9
    one,two,_=targets(scores,[1])
    assert np.array_equal(one[:,7],np.zeros((1,3)))
    assert np.array_equal(two[:,7],np.zeros((1,3)))
    value=planning_values(one,two)
    assert np.array_equal(value[:,3],one[:,3])
