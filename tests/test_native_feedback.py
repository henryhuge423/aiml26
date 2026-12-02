import numpy as np
from training.native_feedback import allocate_feedback


def test_observes_only_paid_low_resolution_cases_and_charges_upgrades():
    initial=np.array([5,4,3,2,1],float)
    direct=np.array([0,1,3,4,2],float)
    observed=[]
    def after(ids):
        observed.extend(ids.tolist())
        return np.array([8,0],float)
    state,probes,_=allocate_feedback(initial,direct,after,4,2)
    assert observed==[0,1]
    np.testing.assert_array_equal(state,[3,1,0,2,0])
    assert np.array([0,1,1,2])[state].sum()==4
    assert (state>=2).sum()==2


def test_all_native_requires_no_unpaid_probe_information():
    state,probes,_=allocate_feedback(np.ones(3),np.arange(3),lambda _:1/0,2,2)
    assert len(probes)==0
    np.testing.assert_array_equal(state,[0,2,2])
