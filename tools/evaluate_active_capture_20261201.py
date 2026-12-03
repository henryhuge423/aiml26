"""Equal-capacity acquisition comparisons, real-pair scores and disease intervention replay."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import cv2
import joblib
import numpy as np
import pandas as pd
from PIL import Image,ImageOps
import torch
from torchvision.models import efficientnet_b0
from training.active_capture import ACTIONS,ActionGainPredictor,detail_features,detail_retention,capture_parameters,simulate_capture
from training.capture_quality import crop_features
from training.data import sha256
from training.disc_segmenter import SegmentedDiscLocator
from training.disc_quality import to_model
from training.disc_regions import square
from tools.analyze_expansion_results_20261113 import group_weights

OUT=ROOT/'runs/active_capture_20261201'


def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')


def selection(scores,k):
    return np.argsort(-np.asarray(scores),kind='stable')[:k]


def capacity():
    cache=np.load(OUT/'validation-scenarios.npz')
    predictor=ActionGainPredictor(OUT/'action-gain.joblib')
    predictions=np.column_stack([model.predict(cache['features']) for model in predictor.models])
    defect=joblib.load(ROOT/'runs/capture_20261201/defect_classifier.joblib')
    probabilities=defect.predict_proba(np.asarray([crop_features(view[0]) for view in cache['views']]))
    labels=defect.classes_[probabilities.argmax(1)]
    defect_actions=np.asarray([{'defocus':0,'dark':1,'bright':1,'obstruction':2}.get(label,0) for label in labels])
    defect_risk=1-probabilities[:,list(defect.classes_).index('original')]
    learned_actions=predictions[:,3:].argmax(1)
    frame=pd.read_csv(OUT/'acquisition-scenarios.csv')
    frame=frame.loc[frame.role.eq('validation')].reset_index(drop=True)
    target=cache['targets'][:,3:]
    records=[];effects={}
    for fraction in (.3,.6,.9):
        k=int(np.ceil(fraction*len(frame)))
        gains={}
        for method,scores,actions in [
            ('quality_refocus',1-predictions[:,:3]@np.asarray([.4,.4,.2]),np.zeros(len(frame),dtype=int)),
            ('defect_type',defect_risk,defect_actions),
            ('learned_gain',predictions[:,3:].max(1),learned_actions),
            ('oracle',target.max(1),target.argmax(1))]:
            chosen=selection(scores,k)
            gain=np.zeros(len(frame));gain[chosen]=target[chosen,actions[chosen]]
            gains[method]=gain
            records.append(dict(fraction=fraction,method=method,retakes=k,scenarios=len(frame),
                mean_gain=float(gain.mean()),mean_net_gain=float(gain.mean()-.025*k/len(frame)),
                resulting_detail=float(frame.first_detail.mean()+gain.mean())))
        weights=group_weights(frame.related_group.to_numpy(),2000,20261201)
        difference=gains['learned_gain']-gains['defect_type']
        effects[str(fraction)]=dict(mean=float(difference.mean()),paired_95pct=np.percentile((weights@difference)/weights.sum(1),[2.5,97.5]).tolist())
    pd.DataFrame(records).to_csv(OUT/'equal-budget.csv',index=False)
    write('equal-budget-summary.json',dict(evaluation='103 held-out Chaksu images, 1236 synthetic scenarios',records=records,
        learned_minus_defect=effects,bootstrap_unit='known image association groups',bootstrap_repeats=2000,
        cost_per_retake=.025,actions='correct only the selected injected component'))
    print('Equal-budget evaluation complete',flush=True)


def real_pairs():
    torch.set_num_threads(4)
    predictor=ActionGainPredictor(OUT/'action-gain.joblib')
    locator=SegmentedDiscLocator(ROOT/'runs/capture_20261201/segmentation/best.pt','cuda')
    key=pd.read_csv(ROOT/'runs/capture_disc_20261130/coordinator-key.csv',dtype={'pair_id':str})
    results=[]
    for row in key.itertuples():
        with Image.open(ROOT/'data/review/capture-disc-20261130/images'/(row.image_id+'.png')) as image:
            rgb=np.asarray(image.convert('RGB'))
        result=predictor.analyze(rgb,locator.locate_disc(rgb))
        results.append(dict(image_id=row.image_id,source=row.source,pair_id=row.pair_id,reference_grade=row.reference_grade,
            detail_index=result['detail_index'],expected_gain=result['expected_gain'],recommended_action=result['recommended_action']))
    table=pd.DataFrame(results)
    table.to_csv(OUT/'real-action-scores.csv',index=False)
    summary={}
    for source,group in table.groupby('source'):
        pairs=group.pivot(index='pair_id',columns='reference_grade',values='detail_index')
        available=pairs.notna().all(1)
        summary[source]=dict(pairs=len(pairs),scored_pairs=int(available.sum()),
            higher_reference_selected=int((pairs.loc[available,'high']>pairs.loc[available,'low']).sum()),
            mean_low_score=float(pairs.low.mean()),mean_high_score=float(pairs.high.mean()),
            low_actions=group[group.reference_grade.eq('low')].recommended_action.value_counts().to_dict())
    write('real-pair-summary.json',dict(sources=summary,evaluation='78 real same-eye reference quality pairs',
        use='automatic ranking and action-score demonstration; paired grades are supplied by the existing datasets'))
    print('Real-pair action scores complete',flush=True)


def disease():
    torch.set_num_threads(4);cv2.setNumThreads(1)
    config=json.loads((ROOT/'configs/capture_20261201/app-models.json').read_text())
    artifact=config['artifacts']['disease']
    assert sha256(ROOT/artifact['path'])==artifact['sha256']
    payload=torch.load(ROOT/artifact['path'],map_location='cpu',weights_only=True)
    network=efficientnet_b0(weights=None)
    network.classifier[1]=torch.nn.Linear(network.classifier[1].in_features,1)
    network.load_state_dict(payload['model']);network.to('cuda').eval()
    locator=SegmentedDiscLocator(ROOT/'runs/capture_20261201/segmentation/best.pt','cuda')
    predictor=ActionGainPredictor(OUT/'action-gain.joblib')
    defect=joblib.load(ROOT/'runs/capture_20261201/defect_classifier.joblib')
    rows=pd.read_csv(ROOT/'runs/disc_quality_20261122/baseline_20261115_boundary.csv').sort_values('sample_id')
    outputs=[]
    mean=torch.tensor([.485,.456,.406])[None,:,None,None]
    std=torch.tensor([.229,.224,.225])[None,:,None,None]
    for i,row in enumerate(rows.itertuples()):
        with Image.open(ROOT/'data'/row.path) as image:
            original=np.asarray(image.convert('RGB'))
            canvas=ImageOps.pad(image.convert('RGB'),(max(image.size),)*2,color=0).resize((320,320),Image.Resampling.BILINEAR)
        location=locator.locate_disc(original)
        if location.status=='ok':
            center,diameter=to_model(location.center_xy,location.diameter_px,original.shape[1],original.shape[0])
            box=square(center,max(4,round(2*diameter)))
            box=(max(0,box[0]),max(0,box[1]),min(320,box[2]),min(320,box[3]))
        else:box=(96,96,224,224)
        reference=np.asarray(canvas.crop(box).resize((128,128),Image.Resampling.BILINEAR))
        scenario=int(int(sha256(ROOT/'data'/row.path)[:8],16)%12)
        parameters=capture_parameters(20261201+i,scenario)
        first=simulate_capture(reference,parameters)
        crops=[reference,first]+[simulate_capture(reference,parameters,action) for action in ACTIONS]
        images=[]
        for crop in crops:
            view=canvas.copy();view.paste(Image.fromarray(crop).resize((box[2]-box[0],box[3]-box[1]),Image.Resampling.BILINEAR),box[:2]);images.append(np.asarray(view))
        tensors=torch.from_numpy(np.stack(images)).permute(0,3,1,2).float()/255
        with torch.inference_mode():scores=network(((tensors-mean)/std).to('cuda')).flatten().sigmoid().cpu().tolist()
        active=predictor.predict_crop(first)
        probs=defect.predict_proba([crop_features(first)])[0]
        label=defect.classes_[probs.argmax()]
        first_quality=detail_retention(reference,first)[1]
        gains=[detail_retention(reference,view)[1]-first_quality for view in crops[2:]]
        outputs.append(dict(sample_id=row.sample_id,related_group=row.related_group,label=int(row.label),scenario=scenario,
            clean_score=scores[0],first_score=scores[1],refocus_score=scores[2],exposure_score=scores[3],obstruction_score=scores[4],
            predicted_action=active['recommended_action'],predicted_gain=active['expected_gain'],predicted_detail=active['detail_index'],
            defect_action={'defocus':'refocus','dark':'exposure','bright':'exposure','obstruction':'obstruction'}.get(label,'refocus'),
            defect_risk=float(1-probs[list(defect.classes_).index('original')]),first_detail=first_quality,
            **{action+'_gain':float(gain) for action,gain in zip(ACTIONS,gains)}))
        if (i+1)%100==0:print(f'Disease intervention replay {i+1}/773',flush=True)
    table=pd.DataFrame(outputs)
    table.to_csv(OUT/'disease-action-replay.csv',index=False)
    threshold=config['disease_threshold']
    def metrics(p):
        call=p>threshold;y=table.label.to_numpy()
        return dict(fn=int(((y==1)&~call).sum()),fp=int(((y==0)&call).sum()),errors=int((call!=y).sum()))
    methods={'clean_processed':metrics(table.clean_score.to_numpy()),'first_capture':metrics(table.first_score.to_numpy())}
    k=int(np.ceil(.6*len(table)))
    for name,key,action in [('quality_refocus','predicted_detail',None),('defect_type','defect_risk','defect_action'),('learned_gain','predicted_gain','predicted_action')]:
        chosen=selection(-table[key] if name=='quality_refocus' else table[key],k)
        score=table.first_score.to_numpy().copy();gain=np.zeros(len(table))
        for j in chosen:
            selected=table.iloc[j][action] if action else 'refocus'
            score[j]=table.iloc[j][selected+'_score'];gain[j]=table.iloc[j][selected+'_gain']
        methods[name]=dict(**metrics(score),retakes=k,mean_detail_gain=float(gain.mean()))
    write('disease-summary.json',dict(evaluation='773 AIROGS-light-v2 development images, one predefined local synthetic scenario each',
        images=len(table),positives=int(table.label.sum()),threshold=threshold,seed=20261115,checkpoint_update=2400,
        methods=methods,matched_retakes=k,actions='correct selected synthetic local defect component; other components remain',
        processed_reference='local crop resized to 128 and pasted back; shared across all versions',protected_disease_test_inference=0))
    print(json.dumps(methods,indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--disease',action='store_true');args=parser.parse_args()
    if args.disease:disease()
    else:capacity();real_pairs()
