import numpy as np
from training.retained_evidence import STATES,STATE_INDEX,transition,allocate,terminal_risks


def test_paid_interpretation_is_retained_but_new_read_is_charged():
    assert len(STATES)==35
    old=STATE_INDEX[(0,0)]
    new=transition(old,0)
    assert STATES[new]==(1,0)
    reread=transition(new,3)
    assert STATES[reread]==(1,1)
    values=np.zeros((1,35,7))
    values[0,0,3]=10
    values[0,old,0]=9
    values[0,new,3]=8
    states,r,c,steps=allocate(values,1,1,mode='greedy')
    assert STATES[states[0]]==(1,0)
    assert r.sum()==1 and c.sum()==1


def test_new_bundle_can_help_when_old_interpretation_is_current():
    state=STATE_INDEX[(0,0)]
    new=transition(state,1,True)
    assert STATES[new]==(2,2)
    probability=np.full((1,35),.1)
    probability[:,new]=.9
    risk=terminal_risks(probability,[1])
    assert risk[0,state,0]>risk[0,state,6]


def test_retained_queue_keeps_exact_dual_budgets():
    rng=np.random.default_rng(8)
    values=rng.normal(size=(4,35,7))
    for mode in ['joint','factorized','greedy']:
        states,r,c,steps=allocate(values,5,3,mode)
        assert r.sum()==5 and c.sum()==3
        assert all((STATES[s][1]<0 or STATES[s][1]&STATES[s][0]==STATES[s][1]) for s in states)
