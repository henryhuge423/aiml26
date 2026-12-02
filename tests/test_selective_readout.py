import numpy as np
import torch
from training.selective_readout import SharedReadout,decoder_inputs,risk_inputs,select_reads


def test_identical_images_and_reader_outputs_have_identical_diagnosis():
    torch.manual_seed(5)
    view=np.ones((3,2,7),dtype=np.float32)
    primary=np.full((3,2),.7,dtype=np.float32)
    secondary=np.full((3,2),.3,dtype=np.float32)
    x,p,m=decoder_inputs(view,primary,secondary)
    model=SharedReadout(x.shape[-1]).eval()
    with torch.inference_mode():
        result=model(torch.from_numpy(x.reshape(-1,4,x.shape[-1])),torch.from_numpy(p.reshape(-1,4)),torch.from_numpy(m.reshape(-1,4))).reshape(3,4)
    torch.testing.assert_close(result[:,1],result[:,2],rtol=0,atol=0)
    before=risk_inputs(view,primary)
    np.testing.assert_array_equal(before[:,1],before[:,2])


def test_risk_input_does_not_contain_uncomputed_reader_scores():
    rng=np.random.default_rng(6)
    views=rng.normal(size=(4,2,7))
    primary=rng.uniform(size=(4,2))
    # The risk function takes only views and primary scores, no secondary argument.
    assert risk_inputs(views,primary).shape[1]==4
    state,choice,gain=select_reads(np.array([[.8,.1,.3],[.2,.3,.1],[.7,.5,.4]]),2)
    assert state.tolist()==[1,0,2]
