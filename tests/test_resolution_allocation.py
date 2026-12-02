import itertools
import numpy as np
from training.resolution_allocation import allocate_resolution,staged_resolution


def test_matches_brute_force_with_two_budgets():
    rng=np.random.default_rng(8)
    for _ in range(5):
        gains=rng.normal(size=(6,2))
        states=allocate_resolution(gains,4,2)
        score=lambda s:sum(gains[i,v-1] for i,v in enumerate(s) if v)
        feasible=[s for s in itertools.product(range(3),repeat=6) if sum(v>0 for v in s)==4 and sum(v==2 for v in s)==2]
        assert np.isclose(score(states),max(map(score,feasible)))


def test_no_and_full_native_packets():
    gains=np.array([[2,3],[5,6],[1,8]],float)
    np.testing.assert_array_equal(allocate_resolution(gains,2,0),[1,1,0])
    np.testing.assert_array_equal(allocate_resolution(gains,2,2),[0,2,2])
    np.testing.assert_array_equal(allocate_resolution(gains,0,0),[0,0,0])


def test_joint_can_change_cases_to_use_native_slots():
    gains=np.array([[1,12],[0,11],[9,9]],float)
    joint=allocate_resolution(gains,2,1)
    staged=staged_resolution(gains,2,1)
    score=lambda s:sum(gains[i,v-1] for i,v in enumerate(s) if v)
    assert score(joint)==21
    assert score(staged)==12
