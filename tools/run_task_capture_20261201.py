"""Train disease-action value models and evaluate single and sequential acquisition."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS', '4')
import cv2
import joblib
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupShuffleSplit
import torch
from torchvision.models import efficientnet_b0
from training.active_capture import ACTIONS, capture_parameters, detail_features, detail_retention
from training.capture_quality import crop_features
from training.data import sha256
from training.disc_quality import to_model
from training.disc_regions import square
from training.disc_segmenter import SegmentedDiscLocator
from training.task_capture import capture_states, action_targets, allocate, outcome

PROTOCOL = ROOT/'configs/task_capture_20261201/protocol.json'
CFG = json.loads(PROTOCOL.read_text())
OUT = ROOT/CFG['run_dir']


def write(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')


def prepare():
    torch.set_num_threads(4)
    cv2.setNumThreads(1)
    OUT.mkdir(parents=True, exist_ok=True)
    app = json.loads((ROOT/CFG['disease_model_config']).read_text())
    artifact = app['artifacts']['disease']
    assert sha256(ROOT/artifact['path']) == artifact['sha256']
    payload = torch.load(ROOT/artifact['path'], map_location='cpu', weights_only=True)
    net = efficientnet_b0(weights=None)
    net.classifier[1] = torch.nn.Linear(net.classifier[1].in_features, 1)
    net.load_state_dict(payload['model'])
    net.to('cuda').eval()
    locator = SegmentedDiscLocator(ROOT/app['artifacts']['locator']['path'], 'cuda')
    mean = torch.tensor([.485,.456,.406], device='cuda')[None,:,None,None]
    std = torch.tensor([.229,.224,.225], device='cuda')[None,:,None,None]
    records = []
    started = time.time()
    for role, manifest in [('policy_train', CFG['policy_training_manifest']), ('evaluation', CFG['evaluation_manifest'])]:
        rows = pd.read_csv(ROOT/manifest).sort_values('sample_id').reset_index(drop=True)
        shard_dir = OUT/'cache'/role
        shard_dir.mkdir(parents=True, exist_ok=True)
        for i, row in enumerate(rows.itertuples()):
            shard = shard_dir/f'{row.sample_id.replace(":", "_")}.npz'
            if not shard.exists():
                path = ROOT/'data'/row.path
                assert sha256(path) == row.sha256
                with Image.open(path) as source:
                    original = np.asarray(source.convert('RGB'))
                    canvas = ImageOps.pad(source.convert('RGB'), (max(source.size),)*2, color=0).resize((320,320), Image.Resampling.BILINEAR)
                location = locator.locate_disc(original)
                if location.status == 'ok':
                    center, diameter = to_model(location.center_xy, location.diameter_px, original.shape[1], original.shape[0])
                    box = square(center, max(4, round(2*diameter)))
                    box = (max(0,box[0]),max(0,box[1]),min(320,box[2]),min(320,box[3]))
                else:
                    box = (96,96,224,224)
                reference = np.asarray(canvas.crop(box).resize((128,128), Image.Resampling.BILINEAR))
                scenarios = CFG['training_scenarios'] if role == 'policy_train' else [int(row.sha256[:8],16)%12]
                base_seed = CFG['training_scenario_seed'] if role == 'policy_train' else CFG['evaluation_scenario_seed']
                all_crops, all_images = [], []
                for scenario in scenarios:
                    seed = base_seed+i*100+scenario if role == 'policy_train' else base_seed+i
                    crops = capture_states(reference, capture_parameters(seed, scenario))
                    all_crops.extend(crops)
                    for crop in crops:
                        view = canvas.copy()
                        view.paste(Image.fromarray(crop).resize((box[2]-box[0],box[3]-box[1]),Image.Resampling.BILINEAR),box[:2])
                        all_images.append(np.asarray(view))
                # Identical cumulative states share one network evaluation.
                unique_images, inverse, seen = [], [], {}
                for image in all_images:
                    key = hashlib.blake2b(image.tobytes()).digest()
                    if key not in seen:
                        seen[key] = len(unique_images)
                        unique_images.append(image)
                    inverse.append(seen[key])
                unique = np.stack(unique_images)
                inverse = np.asarray(inverse)
                scores, embeddings = [], []
                for offset in range(0,len(unique),32):
                    batch = unique[offset:offset+32].reshape(-1,320,320,3).copy()
                    tensor = torch.from_numpy(batch).permute(0,3,1,2).to('cuda').float()/255
                    with torch.inference_mode():
                        features = net.avgpool(net.features((tensor-mean)/std)).flatten(1)
                        p = net.classifier(features).flatten().sigmoid()
                    scores.extend(p.cpu().numpy())
                    embeddings.extend(features.cpu().numpy())
                local = np.stack([detail_features(c) for c in all_crops]).reshape(-1,8,28)
                quality = np.array([detail_retention(reference,c)[1] for c in all_crops]).reshape(-1,8)
                defect = np.stack([crop_features(c) for c in all_crops]).reshape(len(scenarios),8,-1)
                np.savez_compressed(shard, scores=np.asarray(scores)[inverse].reshape(-1,8),
                    embeddings=np.asarray(embeddings)[inverse].reshape(-1,8,1280), local=local,
                    quality=quality, defect=defect, scenarios=np.asarray(scenarios), box=np.asarray(box))
            with np.load(shard) as saved:
                for j, scenario in enumerate(saved['scenarios']):
                    records.append(dict(role=role, sample_id=row.sample_id, related_group=row.related_group,
                        label=int(row.label), scenario=int(scenario), shard=str(shard.relative_to(ROOT)), shard_index=j))
            if (i+1)%50 == 0 or i+1 == len(rows):
                print(f'{role}: {i+1}/{len(rows)} images, elapsed {time.time()-started:.0f}s', flush=True)
                write('status.json', dict(stage='preparing', role=role, images_completed=i+1, images_total=len(rows), elapsed_seconds=time.time()-started))
        pd.DataFrame(records).to_csv(OUT/'scenario-index.csv', index=False)
    table = pd.DataFrame(records)
    groups = [set(g.related_group) for _,g in table.groupby('role')]
    assert groups[0].isdisjoint(groups[1])
    write('protocol-binding.json', dict(protocol_sha256=sha256(PROTOCOL),
        inputs={p:sha256(ROOT/p) for p in [CFG['policy_training_manifest'],CFG['evaluation_manifest'],CFG['disease_model_config']]},
        sources={p:sha256(ROOT/p) for p in ['tools/run_task_capture_20261201.py','training/task_capture.py','training/active_capture.py']},
        disease_checkpoint_sha256=artifact['sha256'], prepare_seconds=time.time()-started))


def load():
    table = pd.read_csv(OUT/'scenario-index.csv')
    columns = {k:[] for k in ['scores','embeddings','local','quality','defect']}
    for _,group in table.groupby('shard', sort=False):
        with np.load(ROOT/group.shard.iloc[0]) as cache:
            for k in columns:
                columns[k].extend(cache[k][group.shard_index.to_numpy()])
    # Index is written in contiguous shard order by prepare().
    data = {k:np.stack(v) for k,v in columns.items()}
    return table, data


def design(data, feature_set, pca=None):
    local = data['local'].reshape(-1,28)
    if feature_set == 'local':
        return local
    scores = np.clip(data['scores'].reshape(-1,1),1e-6,1-1e-6)
    parts = [local, np.log(scores/(1-scores))]
    if feature_set == 'local_embedding':
        parts.append(pca.transform(data['embeddings'].reshape(-1,1280)))
    return np.concatenate(parts,axis=1)


def fit_models(x, target, seeds):
    ensemble = []
    for seed in seeds:
        models = []
        for action in range(3):
            # All seeds use the same state rows; stochastic 85% row subsampling varies fits.
            rng = np.random.default_rng(seed)
            selected = rng.choice(len(x), size=round(.85*len(x)), replace=False)
            model = HistGradientBoostingRegressor(max_iter=CFG['regressor_iterations'],
                max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=5,
                early_stopping=False, random_state=seed+action)
            model.fit(x[selected],target[selected,action])
            models.append(model)
        ensemble.append(models)
    return ensemble


def predict(models, x):
    return np.mean([np.column_stack([m.predict(x) for m in seed]) for seed in models], axis=0).reshape(-1,8,3)


def train():
    started = time.time()
    table,data = load()
    train_rows = table.role.eq('policy_train').to_numpy()
    training = table[train_rows]
    split = GroupShuffleSplit(n_splits=1,test_size=CFG['internal_validation_fraction'],random_state=CFG['seed'])
    inner, hold = next(split.split(training,groups=training.related_group))
    ids = np.flatnonzero(train_rows)
    inner_ids, hold_ids = ids[inner], ids[hold]
    assert set(table.iloc[inner_ids].related_group).isdisjoint(set(table.iloc[hold_ids].related_group))
    app=json.loads((ROOT/CFG['disease_model_config']).read_text())
    threshold=app['disease_threshold']
    pca=PCA(n_components=CFG['pca_components'],svd_solver='randomized',random_state=CFG['seed'])
    pca.fit(data['embeddings'][inner_ids].reshape(-1,1280))
    internal=[]
    for features in CFG['feature_sets']:
        x=design(data,features,pca).reshape(len(table),8,-1)
        for objective in CFG['objectives']:
            target=action_targets(data['scores'],table.label.to_numpy(),threshold,objective)
            models=fit_models(x[inner_ids].reshape(-1,x.shape[-1]),target[inner_ids].reshape(-1,3),[CFG['seed']])
            pred=predict(models,x[hold_ids].reshape(-1,x.shape[-1]))
            states,counts,_=allocate(pred,int(np.ceil(.6*len(hold_ids))))
            metrics=outcome(data['scores'][hold_ids],table.label.to_numpy()[hold_ids],data['quality'][hold_ids],states,threshold)
            internal.append(dict(features=features,objective=objective,**metrics,retakes=int(counts.sum())))
            print(f'Internal comparison: {features}/{objective}: {metrics}',flush=True)
    best=min(internal,key=lambda r:(r['errors'],r['brier']))
    # Selection ends here, before accessing the development outcomes.
    pca.fit(data['embeddings'][train_rows].reshape(-1,1280))
    artifacts={}
    for features in CFG['feature_sets']:
        x=design(data,features,pca).reshape(len(table),8,-1)
        for objective in CFG['objectives']:
            target=action_targets(data['scores'],table.label.to_numpy(),threshold,objective)
            key=f'{features}_{objective}'
            models=fit_models(x[train_rows].reshape(-1,x.shape[-1]),target[train_rows].reshape(-1,3),CFG['regressor_seeds'])
            path=OUT/f'{key}.joblib'
            joblib.dump(dict(models=models,pca=pca if features=='local_embedding' else None,features=features,objective=objective,
                threshold=threshold,protocol=CFG),path)
            artifacts[key]=sha256(path)
            print(f'Trained {key}: 3 seeds x 3 heads x {CFG["regressor_iterations"]} iterations',flush=True)
    write('training-summary.json',dict(status='complete',policy_training_images=int(training.sample_id.nunique()),
        policy_training_scenarios=len(training),training_states=len(training)*8,
        inner_training_images=int(table.iloc[inner_ids].sample_id.nunique()),internal_validation_images=int(table.iloc[hold_ids].sample_id.nunique()),
        internal_validation_scenarios=len(hold_ids),internal_comparisons=internal,selected=f'{best["features"]}_{best["objective"]}',
        selection_rule=CFG['selection_rule'],artifacts=artifacts,model_seeds=CFG['regressor_seeds'],
        total_regression_heads=len(artifacts)*len(CFG['regressor_seeds'])*3,iterations=CFG['regressor_iterations'],
        group_overlap=0,elapsed_seconds=time.time()-started,disease_checkpoint_update=2400,
        disease_model_retrained=False,policy_training_data='AIROGS validation partition reused for acquisition-policy training; group-split internal selection',
        evaluation_data='773 AIROGS development images; historical synthetic scenarios retained'))


def evaluate():
    table,data=load()
    ids=np.flatnonzero(table.role.eq('evaluation').to_numpy())
    labels=table.label.to_numpy()[ids]
    scores,quality=data['scores'][ids],data['quality'][ids]
    app=json.loads((ROOT/CFG['disease_model_config']).read_text())
    threshold=app['disease_threshold']
    summary=json.loads((OUT/'training-summary.json').read_text())
    values={}
    detail=joblib.load(ROOT/'runs/active_capture_20261201/action-gain.joblib')['models']
    x=data['local'][ids].reshape(-1,28)
    values['detail_value']=np.column_stack([m.predict(x) for m in detail[3:]]).reshape(-1,8,3)
    defect=joblib.load(ROOT/'runs/capture_20261201/defect_classifier.joblib')
    probs=defect.predict_proba(data['defect'][ids].reshape(len(ids)*8,-1)).reshape(len(ids),8,-1)
    lookup={'defocus':0,'dark':1,'bright':1,'obstruction':2,'original':0}
    action=np.vectorize(lookup.get)(defect.classes_[probs.argmax(-1)])
    risk=1-probs[:,:,list(defect.classes_).index('original')]
    defect_value=np.zeros((len(ids),8,3))
    for j in range(3):defect_value[:,:,j]=risk*(action==j)
    values['defect_type']=defect_value
    uncertainty=1-np.abs(scores-threshold)
    values['uncertainty_defect']=defect_value*uncertainty[:,:,None]
    quality_est=np.column_stack([m.predict(x) for m in detail[:3]])@np.asarray([.4,.4,.2])
    fixed=np.zeros((len(ids),8,3));fixed[:,:,0]=1-quality_est.reshape(-1,8)
    values['quality_refocus']=fixed
    seed_values={}
    for key in summary['artifacts']:
        payload=joblib.load(OUT/f'{key}.joblib')
        x=design(data,payload['features'],payload['pca']).reshape(len(table),8,-1)[ids].reshape(len(ids)*8,-1)
        values[key]=predict(payload['models'],x)
        seed_values[key]=[predict([models],x) for models in payload['models']]
    records=[]; selections={}
    for sequential in (False,True):
        for budget in CFG['capture_budgets_per_image']:
            if not sequential and budget>1:continue
            k=int(np.ceil(budget*len(ids)))
            for key,value in values.items():
                states,counts,steps=allocate(value,k,sequential=sequential)
                metrics=outcome(scores,labels,quality,states,threshold)
                records.append(dict(method=key,sequential=sequential,budget_per_image=budget,retakes=int(counts.sum()),
                    touched_images=int((counts>0).sum()),**metrics))
                if not sequential and budget==.6:selections[key]=states
    seed_records=[]
    for seed,value in zip(CFG['regressor_seeds'],seed_values[summary['selected']]):
        states,counts,_=allocate(value,int(np.ceil(.6*len(ids))))
        seed_records.append(dict(seed=seed,**outcome(scores,labels,quality,states,threshold),retakes=int(counts.sum())))
    # Verify continuity with the preceding report, using first and single-action states.
    old=pd.read_csv(ROOT/'runs/active_capture_20261201/disease-action-replay.csv').sort_values('sample_id')
    assert old.sample_id.tolist()==table.iloc[ids].sample_id.tolist()
    differences={}
    for column,state in [('first_score',0),('refocus_score',1),('exposure_score',2),('obstruction_score',4),('clean_score',7)]:
        differences[column]=float(np.max(np.abs(old[column].to_numpy()-scores[:,state])))
    from tools.analyze_expansion_results_20261113 import group_weights
    weights=group_weights(table.iloc[ids].related_group.to_numpy(),2000,CFG['seed'])
    chosen=summary['selected']
    effects={}
    chosen_calls=scores[np.arange(len(ids)),selections[chosen]]>threshold
    for baseline in ['detail_value','defect_type','uncertainty_defect']:
        baseline_calls=scores[np.arange(len(ids)),selections[baseline]]>threshold
        diff=(chosen_calls!=labels).astype(int)-(baseline_calls!=labels).astype(int)
        effects[baseline]=dict(error_count_difference=int(diff.sum()),paired_95pct=np.percentile(weights@diff,[2.5,97.5]).tolist())
    stopping=[]
    for cost in [0.,.01,.025,.05,.1]:
        value=values[chosen]
        states,counts,steps=allocate(value,3*len(ids),sequential=True)
        # Adaptive global policy stops when the best currently available gain is below cost.
        end=np.zeros(len(ids),dtype=int);used=0
        for row,action,gain in steps:
            if gain<=cost:break
            end[row]|=1<<action;used+=1
        stopping.append(dict(cost=cost,retakes=used,**outcome(scores,labels,quality,end,threshold)))
    pd.DataFrame(records).to_csv(OUT/'equal-budget.csv',index=False)
    write('evaluation-summary.json',dict(status='complete',images=len(ids),positives=int(labels.sum()),groups=int(table.iloc[ids].related_group.nunique()),
        selected=chosen,threshold=threshold,first_capture=outcome(scores,labels,quality,np.zeros(len(ids),dtype=int),threshold),
        processed_reference=outcome(scores,labels,quality,np.full(len(ids),7,dtype=int),threshold),
        records=records,selected_seed_results=seed_records,selected_minus_baselines=effects,stopping=stopping,
        replay_max_probability_difference=differences,protected_disease_test_inference=0,
        simulation='cumulative removal of selected injected local defects; each image can receive up to three distinct actions',
        inference_inputs='current local features, current disease score, optionally frozen current-image embedding; no future images or disease label',
        bootstrap_repeats=2000,bootstrap_unit='known image association group'))
    write('status.json',dict(stage='complete',selected=chosen,training_complete=True,evaluation_complete=True))
    print(json.dumps(dict(selected=chosen,seed_results=seed_records,effects=effects,replay_difference=differences),indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',choices=['prepare','train','evaluate','all'],default='all')
    args=parser.parse_args()
    if args.stage in ['prepare','all']:prepare()
    if args.stage in ['train','all']:train()
    if args.stage in ['evaluate','all']:evaluate()
