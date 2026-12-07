import numpy as np
import pytest
from training.fundus_acquisition import ARC, COFE, FundusAcquisitionSimulator

if not ((COFE / 'utils_de.py').is_file() and ARC.is_file()):
    pytest.skip(
        'Third-party CoFe/ArcNet author degradation code not present under models/degradation_sources_20261113/',
        allow_module_level=True,
    )


def test_author_components_partial_correction_and_replay():
    y,x=np.mgrid[:128,:128]
    rgb=np.stack([80+80*((x%17)<3),60+100*((y%19)<4),40+70*((x%11)<3)],axis=-1).astype(np.uint8)
    rgb[:8]=0
    sim=FundusAcquisitionSimulator()
    parameters=dict(seed=123,scenario=7,active=[True,True,True],remaining=[.35,.4,1.])
    ideal=sim.states(rgb,parameters,'cofe_ideal')
    assert np.array_equal(ideal[7],rgb)
    partial=sim.states(rgb,parameters,'cofe_partial')
    assert np.array_equal(ideal[0],partial[0])
    assert not np.array_equal(partial[7],rgb)
    assert np.array_equal(partial[0],partial[4])
    assert np.array_equal(partial[3],partial[7])
    assert np.array_equal(partial,FundusAcquisitionSimulator().states(rgb,parameters,'cofe_partial'))
    assert not partial[:,:8].any()


def test_arcnet_residual_remains_after_all_acquisition_corrections():
    rng=np.random.default_rng(7)
    rgb=rng.integers(20,200,(128,128,3),dtype=np.uint8)
    sim=FundusAcquisitionSimulator()
    parameters=dict(seed=17,scenario=1,active=[False,False,False],remaining=[.3,.3,.3])
    states=sim.states(rgb,parameters,'arcnet_partial')
    assert np.array_equal(states[0],states[7])
    assert not np.array_equal(states[7],rgb)
    assert np.array_equal(states,sim.states(rgb,parameters,'arcnet_partial'))
