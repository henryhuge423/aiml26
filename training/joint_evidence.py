"""Choose physical acquisition or an additional reader with explicit dual budgets."""
import heapq
import numpy as np
import torch
from torch import nn

CAMERA_MASKS=np.repeat(np.arange(8),2)
READ_FLAGS=np.tile([0,1],8)


def next_state(state,action):
    camera,read=divmod(int(state),2)
    if action==3:
        return 2*camera+1 if not read else -1
    if camera&(1<<action):
        return -1
    # A new photograph requires a new additional-reader call.
    return 2*(camera|(1<<action))


def loss_grid(primary,pair,labels):
    probability=np.stack([primary,pair],axis=-1).reshape(len(primary),16)
    label=np.asarray(labels)[:,None]
    return ((probability>.5)!=label).astype(np.float32)+.1*(probability-label)**2


def action_targets(primary,pair,labels):
    loss=loss_grid(primary,pair,labels)
    immediate=np.zeros((len(primary),16,4),dtype=np.float32)
    joint=np.zeros((len(primary),16,3),dtype=np.float32)
    recoverable=np.zeros((len(primary),16),dtype=np.float32)
    for state in range(16):
        camera=state//2
        available=[]
        for future in range(16):
            if ((future//2)&camera)==camera:
                available.append(future)
        recoverable[:,state]=loss[:,state]-loss[:,available].min(1)
        for action in range(4):
            after=next_state(state,action)
            if after>=0:
                immediate[:,state,action]=loss[:,state]-loss[:,after]
                if action<3:
                    joint[:,state,action]=loss[:,state]-loss[:,after+1]
    return np.concatenate([immediate,joint,recoverable[...,None]],axis=-1)


def observed_inputs(data,pca,primary,pair,secondary,response=True):
    embedding=pca.transform(data['embeddings'].reshape(-1,1280)).reshape(len(primary),8,-1)
    features=data['features']
    inputs=[]
    for state in range(16):
        camera,read=divmod(state,2)
        current=primary[:,camera]
        current_logit=np.log(np.clip(current,1e-5,1-1e-5)/np.clip(1-current,1e-5,1-1e-5))
        extra=secondary[:,camera] if read else np.zeros(len(primary))
        final=pair[:,camera] if read else current
        changes=features[:,camera]-features[:,0] if response else np.zeros_like(features[:,camera])
        initial=primary[:,0] if response else current
        mask=np.broadcast_to([(camera>>action)&1 for action in range(3)]+[read],(len(primary),4))
        inputs.append(np.concatenate([features[:,camera],embedding[:,camera],changes,
            current_logit[:,None],final[:,None],extra[:,None],initial[:,None],
            (current-initial)[:,None],np.abs(final-current)[:,None],mask],axis=-1))
    return np.stack(inputs,axis=1).astype(np.float32)


class JointValueNet(nn.Module):
    def __init__(self,inputs,outputs=8):
        super().__init__()
        self.network=nn.Sequential(nn.Linear(inputs,256),nn.LayerNorm(256),nn.SiLU(),nn.Dropout(.1),
            nn.Linear(256,128),nn.SiLU(),nn.Linear(128,outputs))

    def forward(self,x):
        return self.network(x)


def predict_values(payload,inputs):
    shape=inputs.shape[:2]
    x=((inputs.reshape(-1,inputs.shape[-1])-payload['mean'])/payload['scale']).astype(np.float32)
    net=JointValueNet(x.shape[-1]).eval()
    predictions=[]
    with torch.inference_mode():
        for state in payload['states']:
            net.load_state_dict(state)
            outputs=[]
            for start in range(0,len(x),2048):
                outputs.append(net(torch.from_numpy(x[start:start+2048])).numpy())
            predictions.append(np.concatenate(outputs)*payload['target_scale']+payload['target_mean'])
    return np.mean(predictions,axis=0).reshape(*shape,8)


def allocate_joint(values,retake_budget,read_budget,joint=False,order=None,stop_nonpositive=False,prices=(0.,0.)):
    """Each planned bundle reserves both resources and observes its two outcomes."""
    values=np.asarray(values)
    images=len(values)
    if values.shape!=(images,16,8) or not 0<=retake_budget<=3*images or not 0<=read_budget<=images:
        raise ValueError('invalid value grid or dual budgets')
    states=np.zeros(images,dtype=int)
    retakes=np.zeros(images,dtype=int)
    reads=np.zeros(images,dtype=int)
    steps=[]
    remaining_r,remaining_c=retake_budget,read_budget
    versions=np.zeros(images,dtype=int)
    heaps=[[] for _ in range(7)]
    def push(row):
        state=int(states[row])
        camera,read=divmod(state,2)
        for option in range(7 if joint else 4):
            action=option-4 if option>=4 else option
            if option==3 and read:
                continue
            if option!=3 and camera&(1<<action):
                continue
            gain=values[row,state,option if option<4 else 4+action]
            if option>=4 and joint=='additive':
                gain=values[row,state,action]+values[row,2*camera,3]
            gain-=prices[1] if option==3 else prices[0] if option<4 else sum(prices)
            heapq.heappush(heaps[option],(-float(gain),row,int(versions[row])))
    for row in range(images):
        push(row)
    while remaining_r or remaining_c:
        allow_r=remaining_r>0 and (order!='read_then_capture' or remaining_c==0)
        allow_c=remaining_c>0 and (order!='capture_then_read' or remaining_r==0)
        candidates=[]
        for option,heap in enumerate(heaps):
            allowed=(allow_c if option==3 else allow_r) if option<4 else joint and order is None and remaining_r and remaining_c
            if not allowed:
                continue
            while heap and heap[0][2]!=versions[heap[0][1]]:
                heapq.heappop(heap)
            if not heap:
                continue
            negative,row,_=heap[0]
            factor=remaining_c if option==3 else remaining_r if option<4 else 1/(1/remaining_r+1/remaining_c)
            candidates.append((-negative*factor,-row,-option))
        if not candidates:
            raise ValueError('dual-budget queue has no feasible action')
        score,negative_row,negative_option=max(candidates)
        if stop_nonpositive and score<=0:
            if order=='capture_then_read' and remaining_r:
                remaining_r=0
                continue
            if order=='read_then_capture' and remaining_c:
                remaining_c=0
                continue
            break
        row,option=-negative_row,-negative_option
        before=int(states[row])
        if option>=4:
            action=option-4
            after=next_state(before,action)
            states[row]=after+1
            retakes[row]+=1
            reads[row]+=1
            remaining_r-=1
            remaining_c-=1
            steps.append((row,action,1,1,before,int(states[row])))
        else:
            states[row]=next_state(before,option)
            if option==3:
                reads[row]+=1
                remaining_c-=1
            else:
                retakes[row]+=1
                remaining_r-=1
            steps.append((row,option,int(option<3),int(option==3),before,int(states[row])))
        versions[row]+=1
        push(row)
    return states,retakes,reads,steps
