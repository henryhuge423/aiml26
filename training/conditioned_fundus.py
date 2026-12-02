"""Learn what local anatomical evidence adds to an existing whole-image judgment."""
import torch
from torch import nn


class ConditionedFundus(nn.Module):
    def __init__(self,global_features,local_features,hidden=64):
        super().__init__()
        self.global_head=nn.Sequential(nn.Linear(global_features,hidden),nn.SiLU(),nn.Dropout(.1),nn.Linear(hidden,1))
        self.local_update=nn.Sequential(nn.Linear(global_features+local_features,hidden),nn.SiLU(),nn.Dropout(.1),nn.Linear(hidden,1))
        nn.init.zeros_(self.global_head[-1].weight)
        nn.init.zeros_(self.global_head[-1].bias)
        nn.init.zeros_(self.local_update[-1].weight)
        nn.init.zeros_(self.local_update[-1].bias)

    def forward(self,global_inputs,local_inputs,primary_logit,available):
        baseline=primary_logit+self.global_head(global_inputs).squeeze(-1)
        update=self.local_update(torch.cat([global_inputs,local_inputs],dim=-1)).squeeze(-1)
        return baseline+available*update
