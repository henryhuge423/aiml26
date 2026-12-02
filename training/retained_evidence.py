"""Acquire new photographs while retaining an already-paid interpretation."""
import heapq
import numpy as np
import torch
from torch import nn

STATES=[(camera,paid) for camera in range(8) for paid in [-1,*[j for j in range(8) if j&camera==j]]]
STATE_INDEX={state:i for i,state in enumerate(STATES)}
OLD_PAID=[i for i,(camera,paid) in enumerate(STATES) if paid>=0 and paid!=camera]


def transition(state,action,bundle=False):
    camera,paid=STATES[int(state)]
    if action==3:
        return STATE_INDEX[(camera,camera)] if paid!=camera else -1
    if camera&(1<<action):
        return -1
    new=camera|(1<<action)
    return STATE_INDEX[(new,new if bundle else paid)]


def gate_inputs(data,primary,pair,secondary,pca):
    embedding=pca.transform(data['embeddings'].reshape(-1,1280)).reshape(len(primary),8,-1)
    selected=[0,2,9,16,28,30,37,44,56,59,62,65]
    features=data['features'][:,:,selected]
    inputs=[]
    for state in OLD_PAID:
        camera,paid=STATES[state]
        current=primary[:,camera]
        previous=pair[:,paid]
        bits=np.broadcast_to([(camera>>a)&1 for a in range(3)]+[(paid>>a)&1 for a in range(3)],(len(primary),6))
        probabilities=np.column_stack([current,previous,primary[:,paid],secondary[:,paid],
            current-previous,current-primary[:,paid],np.abs(current-.5),np.abs(previous-.5)])
        inputs.append(np.concatenate([probabilities,features[:,camera],features[:,paid],
            features[:,camera]-features[:,paid],embedding[:,camera],bits],axis=-1))
    return np.stack(inputs,axis=1).astype(np.float32)


class RetentionGate(nn.Module):
    def __init__(self,inputs):
        super().__init__()
        self.network=nn.Sequential(nn.Linear(inputs,32),nn.SiLU(),nn.Linear(32,1))

    def forward(self,x):return self.network(x).squeeze(-1)


def retained_probabilities(payload,data,primary,pair,secondary,pca):
    x=gate_inputs(data,primary,pair,secondary,pca)
    flat=((x.reshape(-1,x.shape[-1])-payload['mean'])/payload['scale']).astype(np.float32)
    model=RetentionGate(flat.shape[1]).eval()
    weights=[]
    with torch.inference_mode():
        for state in payload['states']:
            model.load_state_dict(state)
            weight=[]
            for start in range(0,len(flat),4096):
                weight.append(model(torch.from_numpy(flat[start:start+4096])).sigmoid().numpy())
            weights.append(np.concatenate(weight))
    weights=np.mean(weights,axis=0).reshape(x.shape[:2])
    probabilities=np.empty((len(primary),len(STATES)),dtype=np.float32)
    for i,(camera,paid) in enumerate(STATES):
        probabilities[:,i]=primary[:,camera] if paid<0 else pair[:,paid]
    for position,state in enumerate(OLD_PAID):
        camera,paid=STATES[state]
        weight=weights[:,position]
        probabilities[:,state]=weight*pair[:,paid]+(1-weight)*primary[:,camera]
    return probabilities


def policy_inputs(data,primary,pair,secondary,probability,pca):
    encoding=pca.transform(data['embeddings'].reshape(-1,1280)).reshape(len(primary),8,-1)
    features=data['features']
    inputs=[]
    for state,(camera,paid) in enumerate(STATES):
        old=camera if paid<0 else paid
        current=primary[:,camera]
        last=pair[:,paid] if paid>=0 else np.zeros(len(primary))
        extra=secondary[:,paid] if paid>=0 else np.zeros(len(primary))
        mask=np.broadcast_to([(camera>>a)&1 for a in range(3)]+[(old>>a)&1 for a in range(3)]+[int(paid>=0),int(paid==camera)],(len(primary),8))
        inputs.append(np.concatenate([features[:,camera],features[:,camera]-features[:,old],encoding[:,camera],
            np.column_stack([current,last,extra,primary[:,old],probability[:,state],primary[:,0],current-primary[:,0]]),mask],axis=-1))
    return np.stack(inputs,axis=1).astype(np.float32)


def terminal_risks(probability,labels):
    y=np.asarray(labels)[:,None]
    loss=((probability>.5)!=y).astype(np.float32)+.1*(probability-y)**2
    targets=[]
    for state in range(len(STATES)):
        after=[transition(state,a) for a in range(4)]
        bundles=[transition(state,a,True) for a in range(3)]
        targets.append(np.column_stack([loss[:,state],*[loss[:,j if j>=0 else state] for j in after+bundles]]))
    return np.stack(targets,axis=1)


class TerminalRiskNet(nn.Module):
    def __init__(self,inputs):
        super().__init__()
        self.network=nn.Sequential(nn.Linear(inputs,256),nn.LayerNorm(256),nn.SiLU(),nn.Dropout(.1),
            nn.Linear(256,128),nn.SiLU(),nn.Linear(128,8))

    def forward(self,x):return self.network(x)


def predict_risk_values(payload,inputs):
    x=((inputs.reshape(-1,inputs.shape[-1])-payload['mean'])/payload['scale']).astype(np.float32)
    model=TerminalRiskNet(x.shape[-1]).eval()
    predictions=[]
    with torch.inference_mode():
        for state in payload['states']:
            model.load_state_dict(state)
            outputs=[]
            for start in range(0,len(x),2048):
                outputs.append(1.1*model(torch.from_numpy(x[start:start+2048])).sigmoid().numpy())
            predictions.append(np.concatenate(outputs))
    risk=np.mean(predictions,axis=0).reshape(*inputs.shape[:2],8)
    return risk[:,:,:1]-risk[:,:,1:]


def allocate(values,r_budget,c_budget,mode='joint',order=None,stop=False,prices=(0.,0.)):
    images=len(values)
    if values.shape!=(images,len(STATES),7) or not 0<=r_budget<=3*images or not 0<=c_budget<=images:
        raise ValueError('invalid retained-evidence budgets')
    state=np.zeros(images,dtype=int)
    r=np.zeros(images,dtype=int)
    c=np.zeros(images,dtype=int)
    versions=np.zeros(images,dtype=int)
    heaps=[[] for _ in range(7)]
    steps=[]
    remaining_r,remaining_c=r_budget,c_budget
    def push(row):
        current=int(state[row])
        camera,paid=STATES[current]
        for option in range(7 if mode!='greedy' else 4):
            action=option-4 if option>=4 else option
            if transition(current,action,option>=4)<0:
                continue
            gain=float(values[row,current,option])
            if option>=4 and mode=='factorized':
                reference=current if paid!=camera else STATE_INDEX[(camera,-1)]
                gain=float(values[row,current,action]+values[row,reference,3])
            gain-=prices[1] if option==3 else prices[0] if option<4 else sum(prices)
            heapq.heappush(heaps[option],(-gain,row,int(versions[row])))
    for row in range(images):push(row)
    while remaining_r or remaining_c:
        allow_r=remaining_r>0 and (order!='reader_first' or remaining_c==0)
        allow_c=remaining_c>0 and (order!='camera_first' or remaining_r==0)
        choices=[]
        for option,heap in enumerate(heaps):
            eligible=(allow_c if option==3 else allow_r) if option<4 else mode!='greedy' and order is None and remaining_r and remaining_c
            if not eligible:continue
            while heap and heap[0][2]!=versions[heap[0][1]]:heapq.heappop(heap)
            if not heap:continue
            negative,row,_=heap[0]
            factor=remaining_c if option==3 else remaining_r if option<4 else 1/(1/remaining_r+1/remaining_c)
            choices.append((-negative*factor,-row,-option))
        if not choices:raise ValueError('no feasible retained action')
        score,negative_row,negative_option=max(choices)
        if stop and score<=0:
            if order=='camera_first' and remaining_r:
                remaining_r=0
                continue
            if order=='reader_first' and remaining_c:
                remaining_c=0
                continue
            break
        row,option=-negative_row,-negative_option
        before=int(state[row])
        action=option-4 if option>=4 else option
        state[row]=transition(before,action,option>=4)
        rr=int(option!=3)
        cc=int(option>=3)
        r[row]+=rr
        c[row]+=cc
        remaining_r-=rr
        remaining_c-=cc
        steps.append((row,action,rr,cc,before,int(state[row])))
        versions[row]+=1
        push(row)
    return state,r,c,steps
