"""Select expensive interpretation using only already-observed cheap image information."""
import numpy as np
import torch
from torch import nn


class SharedReadout(nn.Module):
    def __init__(self,inputs):
        super().__init__()
        self.weight=nn.Sequential(nn.Linear(inputs,32),nn.SiLU(),nn.Linear(32,1))

    def forward(self,features,probabilities,mask):
        logits=self.weight(features).squeeze(-1).masked_fill(~mask,-1e9)
        weights=logits.softmax(-1)
        return (weights*probabilities).sum(-1)


def cheap_views(data,primary,pca,camera):
    ids=np.arange(len(primary))
    encoding=pca.transform(data['embeddings'].reshape(-1,1280)).reshape(len(primary),8,-1)
    first=np.concatenate([data['features'][:,0],encoding[:,0]],axis=-1)
    new=np.concatenate([data['features'][ids,camera],encoding[ids,camera]],axis=-1)
    return np.stack([first,new],axis=1),np.column_stack([primary[:,0],primary[ids,camera]])


def decoder_inputs(views,primary,secondary):
    """Shared decoder for no extra reader, either frame, or both distinct frames."""
    images=len(views)
    probabilities=[]
    features=[]
    masks=[]
    identical=np.all(views[:,0]==views[:,1],axis=1)&(primary[:,0]==primary[:,1])
    for reader in [-1,0,1,2]:
        p=np.column_stack([primary,secondary])
        descriptors=np.concatenate([views,views],axis=1)
        types=np.broadcast_to([0,0,1,1],(images,4))
        x=np.concatenate([p[...,None],descriptors,types[...,None]],axis=-1)
        mask=np.broadcast_to([True,True,reader in [0,2],reader in [1,2]],(images,4)).copy()
        mask[identical,1]=False
        if reader==2:mask[identical,3]=False
        probabilities.append(p)
        features.append(x)
        masks.append(mask)
    return np.stack(features,axis=1).astype(np.float32),np.stack(probabilities,axis=1).astype(np.float32),np.stack(masks,axis=1)


def decode(payload,views,primary,secondary):
    features,probability,mask=decoder_inputs(views,primary,secondary)
    shape=probability.shape[:2]
    x=torch.from_numpy(((features-payload['mean'])/payload['scale']).reshape(-1,4,features.shape[-1]).astype(np.float32))
    p=torch.from_numpy(probability.reshape(-1,4))
    m=torch.from_numpy(mask.reshape(-1,4))
    network=SharedReadout(features.shape[-1]).eval()
    outputs=[]
    with torch.inference_mode():
        for state in payload['states']:
            network.load_state_dict(state)
            prediction=[]
            for start in range(0,len(x),4096):
                prediction.append(network(x[start:start+4096],p[start:start+4096],m[start:start+4096]).numpy())
            outputs.append(np.concatenate(prediction))
    return np.mean(outputs,axis=0).reshape(shape)


def risk_inputs(views,primary):
    # Symmetric free information; selected-image descriptor contains no R50 output.
    context=np.concatenate([views.mean(1),np.abs(views[:,1]-views[:,0]),
        primary.min(1)[:,None],primary.max(1)[:,None]],axis=-1)
    rows=[]
    for selected in [-1,0,1,2]:
        descriptor=np.zeros_like(views[:,0]) if selected<0 else views.mean(1) if selected==2 else views[:,selected]
        score=np.zeros((len(views),1)) if selected<0 else primary.mean(1)[:,None] if selected==2 else primary[:,selected,None]
        rows.append(np.concatenate([context,descriptor,score,np.full((len(views),1),0 if selected<0 else 2 if selected==2 else 1)],axis=-1))
    return np.stack(rows,axis=1).astype(np.float32)


def select_reads(predicted_risk,capacity,rule='learned',quality=None):
    risk=np.asarray(predicted_risk)
    if rule=='latest':choice=np.ones(len(risk),dtype=int)
    elif rule=='first':choice=np.zeros(len(risk),dtype=int)
    elif rule=='quality':choice=np.argmax(quality,axis=1)
    else:choice=np.argmin(risk[:,1:3],axis=1)
    gain=risk[:,0]-risk[np.arange(len(risk)),choice+1]
    selected=np.argsort(-gain,kind='stable')[:capacity]
    state=np.zeros(len(risk),dtype=int)
    state[selected]=choice[selected]+1
    return state,choice,gain
