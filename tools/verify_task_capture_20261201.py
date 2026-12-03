"""Verify trained heads, data roles, exact budgets and primary outcomes."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import joblib
import numpy as np
import pandas as pd
from training.data import sha256
from training.task_capture import allocate, outcome
from tools.run_task_capture_20261201 import load, design, predict

RUN=ROOT/'runs/task_capture_20261201'


def main():
    train=json.loads((RUN/'training-summary.json').read_text())
    summary=json.loads((RUN/'evaluation-summary.json').read_text())
    binding=json.loads((RUN/'protocol-binding.json').read_text())
    assert sha256(ROOT/'configs/task_capture_20261201/protocol.json')==binding['protocol_sha256']
    for p,h in {**binding['inputs'],**binding['sources']}.items():assert sha256(ROOT/p)==h,p
    heads=0
    for key,h in train['artifacts'].items():
        path=RUN/f'{key}.joblib'
        assert sha256(path)==h
        payload=joblib.load(path)
        assert len(payload['models'])==3
        for seed in payload['models']:
            assert len(seed)==3
            for model in seed:
                assert model.n_iter_==150
                heads+=1
    assert heads==train['total_regression_heads']==54
    frame,data=load()
    roles=frame.groupby('role')
    assert set(roles.get_group('policy_train').related_group).isdisjoint(set(roles.get_group('evaluation').related_group))
    assert roles.get_group('policy_train').sample_id.nunique()==767
    assert roles.get_group('evaluation').sample_id.nunique()==773
    selected=train['selected']
    assert selected==summary['selected']
    internal=min(train['internal_comparisons'],key=lambda r:(r['errors'],r['brier']))
    assert selected==f'{internal["features"]}_{internal["objective"]}'
    for record in summary['records']:
        assert record['retakes']==int(np.ceil(record['budget_per_image']*summary['images']))
        assert record['errors']==record['fn']+record['fp']
    old=json.loads((ROOT/'runs/active_capture_20261201/disease-summary.json').read_text())
    assert summary['first_capture']['errors']==old['methods']['first_capture']['errors']
    assert summary['processed_reference']['errors']==old['methods']['clean_processed']['errors']
    ids=np.flatnonzero(frame.role.eq('evaluation').to_numpy())
    prior=pd.read_csv(ROOT/'runs/active_capture_20261201/disease-action-replay.csv').sort_values('sample_id')
    assert prior.sample_id.tolist()==frame.iloc[ids].sample_id.tolist()
    for column,state in [('first_score',0),('refocus_score',1),('exposure_score',2),('obstruction_score',4),('clean_score',7)]:
        assert np.array_equal(prior[column].to_numpy()>summary['threshold'],data['scores'][ids,state]>summary['threshold'])
    payload=joblib.load(RUN/f'{selected}.joblib')
    x=design(data,payload['features'],payload['pca']).reshape(len(frame),8,-1)[ids].reshape(len(ids)*8,-1)
    values=predict(payload['models'],x)
    exports=[]
    for sequential,budget in [(False,.6),(True,1.2)]:
        states,counts,steps=allocate(values,int(np.ceil(budget*len(ids))),sequential)
        actual=outcome(data['scores'][ids],frame.label.to_numpy()[ids],data['quality'][ids],states,payload['threshold'])
        expected=next(r for r in summary['records'] if r['method']==selected and r['sequential']==sequential and r['budget_per_image']==budget)
        for key,value in actual.items():assert np.isclose(value,expected[key]),(key,value,expected[key])
        for j,index in enumerate(ids):
            exports.append(dict(sample_id=frame.iloc[index].sample_id,related_group=frame.iloc[index].related_group,
                label=int(frame.iloc[index].label),sequential=sequential,retakes=int(counts[j]),state=int(states[j]),
                first_score=float(data['scores'][index,0]),final_score=float(data['scores'][index,states[j]])))
    pd.DataFrame(exports).to_csv(RUN/'selected-decisions.csv',index=False)
    record=dict(status='passed',regression_heads=heads,iterations_per_head=150,policy_training_images=767,
        evaluation_images=773,training_evaluation_group_overlap=0,primary_outcomes_recomputed=True,
        single_and_sequential_budgets_verified=True,historical_replay_verified=True,
        historical_single_action_calls_identical=True,max_probability_difference=max(summary['replay_max_probability_difference'].values()),
        protected_test_inference=summary['protected_disease_test_inference'])
    (RUN/'verification.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    print(json.dumps(record,indent=2))


if __name__=='__main__':main()
