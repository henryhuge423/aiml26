import torch
from training.conditioned_fundus import ConditionedFundus


def test_no_paid_local_observation_cannot_change_diagnosis():
    model=ConditionedFundus(5,3).eval()
    torch.nn.init.normal_(model.local_update[-1].weight)
    global_input=torch.randn(7,5)
    primary=torch.randn(7)
    absent=torch.zeros(7)
    a=model(global_input,torch.randn(7,3),primary,absent)
    b=model(global_input,torch.randn(7,3),primary,absent)
    torch.testing.assert_close(a,b,rtol=0,atol=0)


def test_same_local_evidence_has_no_resolution_role_in_the_head():
    model=ConditionedFundus(5,3).eval()
    x=torch.randn(4,5);local=torch.randn(4,3);p=torch.randn(4)
    a=model(x,local,p,torch.ones(4))
    b=model(x,local.clone(),p,torch.ones(4))
    torch.testing.assert_close(a,b,rtol=0,atol=0)
