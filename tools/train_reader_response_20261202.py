"""Learn diagnostic interaction with dense supervision of future reader responses."""
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS','4')
import joblib
import numpy as np
from sklearn.model_selection import GroupShuffleSplit
import torch
from training.joint_evidence import JointValueNet,observed_inputs,action_targets
from tools.train_joint_evidence_20261202 import RUN,load_data,reader_probabilities,weight_rows
from tools.train_joint_interactions_20261202 import decomposed_targets,evaluate


def teacher_targets(primary,pair,labels):
    decomposed=decomposed_targets(primary,pair,labels)
    recoverable=action_targets(primary,pair,labels)[:,:,7:8]
    target=np.concatenate([decomposed,recoverable],axis=-1)
    future=np.zeros((len(primary),16,7),dtype=np.float32)
    for state in range(16):
        camera=state//2
        for action in range(3):
            after=camera|(1<<action)
            future[:,state,action]=primary[:,after]
            future[:,state,action+3]=pair[:,after]
        future[:,state,6]=pair[:,camera]
    return target,future


def predict_response(payload,inputs,return_forecast=False):
    x=((inputs.reshape(-1,inputs.shape[-1])-payload['mean'])/payload['scale']).astype(np.float32)
    model=JointValueNet(x.shape[-1],15).eval()
    results=[]
    forecasts=[]
    with torch.inference_mode():
        for state in payload['states']:
            model.load_state_dict(state)
            outputs=[]
            forecast=[]
            for start in range(0,len(x),2048):
                prediction=model(torch.from_numpy(x[start:start+2048]))
                outputs.append(prediction[:,:8].numpy())
                forecast.append(prediction[:,14].sigmoid().numpy())
            results.append(np.concatenate(outputs)*payload['target_scale']+payload['target_mean'])
            forecasts.append(np.concatenate(forecast))
    raw=np.mean(results,axis=0).reshape(*inputs.shape[:2],8)
    values=raw.copy()
    for state in range(16):
        values[:,state,4:7]=raw[:,state,4:7]+raw[:,state,:3]+raw[:,2*(state//2),3,None]
    if return_forecast:
        return values,np.mean(forecasts,axis=0).reshape(inputs.shape[:2])
    return values


def fit(x,targets,future,rows,auxiliary,seed,updates,validation=None):
    torch.manual_seed(seed)
    flat=x.reshape(-1,x.shape[-1])
    target=targets.reshape(-1,8)
    mean=flat.mean(0)
    scale=flat.std(0).clip(.05)
    tm=target.mean(0)
    ts=target.std(0).clip(.05)
    tx=torch.from_numpy(((flat-mean)/scale).astype(np.float32))
    ty=torch.from_numpy(((target-tm)/ts).astype(np.float32))
    tf=torch.from_numpy(future.reshape(-1,7).astype(np.float32))
    weight=np.repeat(weight_rows(rows)/16,16)
    rng=np.random.default_rng(seed)
    net=JointValueNet(x.shape[-1],15)
    optimizer=torch.optim.AdamW(net.parameters(),lr=4e-4,weight_decay=1e-3)
    best=None
    selected=updates
    chosen=None
    records=[]
    for update in range(1,updates+1):
        ids=rng.choice(len(tx),256,replace=True,p=weight)
        net.train()
        prediction=net(tx[ids])
        loss=torch.nn.functional.mse_loss(prediction[:,:7],ty[ids,:7])+.1*torch.nn.functional.mse_loss(prediction[:,7],ty[ids,7])
        loss+=auxiliary*torch.nn.functional.binary_cross_entropy_with_logits(prediction[:,8:],tf[ids])
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(),5)
        optimizer.step()
        if update%200==0 or update==updates:
            state={key:value.detach().clone() for key,value in net.state_dict().items()}
            payload=dict(mean=mean,scale=scale,target_mean=tm,target_scale=ts,states=[state])
            record=dict(update=update,loss=float(loss.item()))
            if validation is not None:
                vx,primary,pair,vrows=validation
                value=predict_response(payload,vx)
                metrics=evaluate(value,primary,pair,vrows,True)
                record.update(metrics)
                record['additive']=evaluate(value,primary,pair,vrows,'additive')
                record['stage']=stage_outcome(value,primary,pair,vrows)
                criterion=(metrics['errors'],metrics['risk'])
                if best is None or criterion<best:
                    best=criterion
                    chosen=state
                    selected=update
            else:
                chosen=state
            records.append(record)
            print(f'future-reader weight={auxiliary} '+json.dumps(record),flush=True)
    return dict(mean=mean,scale=scale,target_mean=tm,target_scale=ts,state=chosen,selected_updates=selected,curve=records)


def stage_outcome(values,primary,pair,table):
    from training.joint_evidence import allocate_joint
    probability=np.stack([primary,pair],axis=-1).reshape(-1,16)
    errors=0
    for _,group in table.groupby(['domain','source']):
        ids=group.index.to_numpy()
        states,_,_,_=allocate_joint(values[ids],int(np.ceil(.6*len(ids))),int(np.ceil(.6*len(ids))),False,'capture_then_read')
        errors+=int(((probability[ids,states]>.5)!=table.label.to_numpy()[ids]).sum())
    return dict(errors=errors)


def main():
    torch.set_num_threads(4)
    out=RUN/'reader_response'
    out.mkdir(exist_ok=True)
    rows,data=load_data(RUN/'scenario-index-policy_train.csv')
    inner,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(rows,groups=rows.related_group))
    internal=joblib.load(RUN/'internal-response.joblib')
    primary,pair,secondary=reader_probabilities(internal['readers'],data)
    inputs=observed_inputs(data,internal['pca'],primary,pair,secondary)
    target,future=teacher_targets(primary,pair,rows.label.to_numpy())
    best=None
    results=[]
    for auxiliary in [.1,.3]:
        fitted=fit(inputs[inner],target[inner],future[inner],rows.iloc[inner].reset_index(drop=True),auxiliary,20261202,1600,
            validation=(inputs[hold],primary[hold],pair[hold],rows.iloc[hold].reset_index(drop=True)))
        result=dict(auxiliary=auxiliary,selected_updates=fitted['selected_updates'],curve=fitted['curve'])
        results.append(result)
        selected_record=next(r for r in fitted['curve'] if r['update']==fitted['selected_updates'])
        criterion=(selected_record['errors'],selected_record['risk'])
        if best is None or criterion<best:
            best=criterion
            chosen_aux=auxiliary
            updates=fitted['selected_updates']
            joblib.dump(fitted,out/'internal-best.joblib')
    readers=joblib.load(RUN/'readers.joblib')
    primary,pair,secondary=reader_probabilities(readers['calibrators'],data)
    inputs=observed_inputs(data,readers['pca'],primary,pair,secondary)
    target,future=teacher_targets(primary,pair,rows.label.to_numpy())
    fits=[fit(inputs,target,future,rows,chosen_aux,seed,updates) for seed in [20261202,20261203,20261204]]
    payload={key:fits[0][key] for key in ['mean','scale','target_mean','target_scale']}
    payload['states']=[fitted['state'] for fitted in fits]
    joblib.dump(payload,out/'values.joblib')
    summary=dict(status='complete',auxiliary_weight=chosen_aux,selected_updates=updates,internal_results=results,
        supervision='cross-action diagnostic interaction plus dense forecasts of primary and additional-reader response after camera interventions',
        policy_input='already observed primary image and paid additional-reader scores only',evaluation_used_for_fitting=False)
    (out/'training-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')


if __name__=='__main__':
    main()
