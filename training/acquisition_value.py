"""Joint immediate and continuation value prediction for observed fundus captures."""
import numpy as np
import torch
from torch import nn


class AcquisitionValueNet(nn.Module):
    def __init__(self,inputs):
        super().__init__()
        self.representation=nn.Sequential(nn.Linear(inputs,256),nn.LayerNorm(256),nn.SiLU(),nn.Dropout(.1),nn.Linear(256,128),nn.SiLU())
        self.head=nn.Linear(128,10)

    def forward(self,x):return self.head(self.representation(x))


def targets(scores,labels,discount=.9):
    loss=(np.asarray(scores)-np.asarray(labels)[:,None])**2
    one=np.zeros((*loss.shape,3),dtype=np.float32)
    two=np.zeros_like(one);next_scores=np.zeros_like(one)
    for state in range(8):
        for action in range(3):
            after=state|(1<<action)
            one[:,state,action]=loss[:,state]-loss[:,after]
            next_scores[:,state,action]=scores[:,after]
    for state in range(8):
        for action in range(3):
            after=state|(1<<action)
            available=[a for a in range(3) if not after&(1<<a)]
            extra=np.maximum(one[:,after,available].max(1),0) if available else np.zeros(len(scores))
            two[:,state,action]=one[:,state,action]+discount*extra
            if state&(1<<action):two[:,state,action]=0
    return one,two,next_scores


def planning_values(one,two):
    """Compare immediate benefit to expected two-step benefit per capture."""
    value=np.array(one,copy=True)
    for state in range(8):
        if state.bit_count()<2:value[:,state]=np.maximum(value[:,state],.5*two[:,state])
    return value
