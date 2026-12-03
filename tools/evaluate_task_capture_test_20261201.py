"""Evaluate the selected acquisition policy once on the reserved AIROGS test split."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS','4')
import cv2
import joblib
import numpy as np
import pandas as pd
from PIL import Image,ImageOps
import torch
from torchvision.models import efficientnet_b0
from training.data import sha256
from training.active_capture import capture_parameters,detail_features,detail_retention
from training.capture_quality import crop_features
from training.disc_quality import to_model
from training.disc_regions import square
from training.disc_segmenter import SegmentedDiscLocator
from training.task_capture import capture_states,allocate,outcome
from tools.run_task_capture_20261201 import design,predict
from tools.analyze_expansion_results_20261113 import group_weights

RUN=ROOT/'runs/task_capture_test_20261201'
TRAIN=ROOT/'runs/task_capture_20261201'


def write(name,value):
    (RUN/name).write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')


def main():
    started=time.time()
    RUN.mkdir(parents=True,exist_ok=True)
    cache=RUN/'cache';cache.mkdir(exist_ok=True)
    training=json.loads((TRAIN/'training-summary.json').read_text())
    selected=training['selected']
    checkpoint=TRAIN/f'{selected}.joblib'
    assert sha256(checkpoint)==training['artifacts'][selected]
    payload=joblib.load(checkpoint)
    app=json.loads((ROOT/'configs/capture_20261201/app-models.json').read_text())
    manifest=ROOT/'data/prepared/expanded_20261113/manifest.csv'
    all_rows=pd.read_csv(manifest)
    rows=all_rows[(all_rows['split']=='test') & (all_rows.source=='airogs-light-v2')].sort_values('sample_id').reset_index(drop=True)
    prior=pd.read_csv(TRAIN/'scenario-index.csv')
    assert set(rows.related_group).isdisjoint(set(prior.related_group))
    assert len(rows)==770
    rows.to_csv(RUN/'test-manifest.csv',index=False)
    protocol=dict(selected=selected,checkpoint_sha256=sha256(checkpoint),training_summary_sha256=sha256(TRAIN/'training-summary.json'),
        manifest_sha256=sha256(manifest),test_manifest_sha256=sha256(RUN/'test-manifest.csv'),
        evaluation='770 reserved AIROGS-light-v2 test images; 385 referable and 385 nonreferable; 770 association groups',
        threshold=app['disease_threshold'],scenario_seed=20261201,scenario_definition='sha256 prefix modulo 12; seed plus sorted image index',
        budgets_per_image=[.3,.6,.9,1.2,1.8],selection='fixed development-independent internal selection; no test fitting',
        implementation_sha256=sha256(Path(__file__)),disease_checkpoint_update=2400)
    binding=RUN/'protocol-binding.json'
    if binding.exists():assert json.loads(binding.read_text())==protocol
    else:write('protocol-binding.json',protocol)
    torch.set_num_threads(4);cv2.setNumThreads(1)
    model=efficientnet_b0(weights=None)
    model.classifier[1]=torch.nn.Linear(model.classifier[1].in_features,1)
    artifact=app['artifacts']['disease']
    assert sha256(ROOT/artifact['path'])==artifact['sha256']
    model.load_state_dict(torch.load(ROOT/artifact['path'],map_location='cpu',weights_only=True)['model'])
    model.to('cuda').eval()
    locator=SegmentedDiscLocator(ROOT/app['artifacts']['locator']['path'],'cuda')
    mean=torch.tensor([.485,.456,.406],device='cuda')[None,:,None,None]
    std=torch.tensor([.229,.224,.225],device='cuda')[None,:,None,None]
    saved={k:[] for k in ['scores','local','embeddings','quality','defect']}
    for i,row in enumerate(rows.itertuples()):
        path=cache/f'{row.sample_id.replace(":","_")}.npz'
        if not path.exists():
            imagepath=ROOT/'data'/row.path
            assert sha256(imagepath)==row.sha256
            with Image.open(imagepath) as image:
                original=np.asarray(image.convert('RGB'))
                canvas=ImageOps.pad(image.convert('RGB'),(max(image.size),)*2,color=0).resize((320,320),Image.Resampling.BILINEAR)
            location=locator.locate_disc(original)
            if location.status=='ok':
                center,diameter=to_model(location.center_xy,location.diameter_px,original.shape[1],original.shape[0])
                box=square(center,max(4,round(2*diameter)))
                box=(max(0,box[0]),max(0,box[1]),min(320,box[2]),min(320,box[3]))
            else:box=(96,96,224,224)
            reference=np.asarray(canvas.crop(box).resize((128,128),Image.Resampling.BILINEAR))
            crops=capture_states(reference,capture_parameters(20261201+i,int(row.sha256[:8],16)%12))
            images=[];inverse=[];seen={}
            for crop in crops:
                view=canvas.copy();view.paste(Image.fromarray(crop).resize((box[2]-box[0],box[3]-box[1]),Image.Resampling.BILINEAR),box[:2])
                image=np.asarray(view);key=hashlib.blake2b(image.tobytes()).digest()
                if key not in seen:seen[key]=len(images);images.append(image)
                inverse.append(seen[key])
            tensor=torch.from_numpy(np.stack(images)).permute(0,3,1,2).to('cuda').float()/255
            with torch.inference_mode():
                embedding=model.avgpool(model.features((tensor-mean)/std)).flatten(1)
                p=model.classifier(embedding).flatten().sigmoid()
            np.savez_compressed(path,scores=p.cpu().numpy()[inverse],embeddings=embedding.cpu().numpy()[inverse],
                local=np.stack([detail_features(c) for c in crops]),quality=np.array([detail_retention(reference,c)[1] for c in crops]),
                defect=np.stack([crop_features(c) for c in crops]))
        with np.load(path) as values:
            for key in saved:saved[key].append(values[key])
        if (i+1)%100==0 or i+1==len(rows):
            print(f'Reserved test: {i+1}/770 images, elapsed {time.time()-started:.0f}s',flush=True)
            write('status.json',dict(stage='preparing',images_completed=i+1,images_total=len(rows)))
    data={k:np.stack(v) for k,v in saved.items()}
    scores,quality,labels=data['scores'],data['quality'],rows.label.to_numpy()
    x=design(data,payload['features'],payload['pca'])
    values={'screening_value':predict(payload['models'],x)}
    detail=joblib.load(ROOT/'runs/active_capture_20261201/action-gain.joblib')['models']
    values['detail_value']=np.column_stack([m.predict(data['local'].reshape(-1,28)) for m in detail[3:]]).reshape(-1,8,3)
    defect=joblib.load(ROOT/'runs/capture_20261201/defect_classifier.joblib')
    probabilities=defect.predict_proba(data['defect'].reshape(len(rows)*8,-1)).reshape(len(rows),8,-1)
    lookup={'original':0,'defocus':0,'dark':1,'bright':1,'obstruction':2}
    actions=np.vectorize(lookup.get)(defect.classes_[probabilities.argmax(-1)])
    risk=1-probabilities[:,:,list(defect.classes_).index('original')]
    values['defect_type']=np.stack([risk*(actions==a) for a in range(3)],axis=-1)
    values['uncertainty_defect']=values['defect_type']*(1-np.abs(scores-payload['threshold']))[:,:,None]
    records=[];selections={};decisions=[]
    for sequential in [False,True]:
        for budget in protocol['budgets_per_image']:
            if not sequential and budget>1:continue
            for method,value in values.items():
                states,counts,steps=allocate(value,int(np.ceil(budget*len(rows))),sequential)
                records.append(dict(method=method,sequential=sequential,budget_per_image=budget,retakes=int(counts.sum()),
                    touched_images=int((counts>0).sum()),**outcome(scores,labels,quality,states,payload['threshold'])))
                if budget==.6:selections[(method,sequential)]=states
                if method=='screening_value' and budget==.6:
                    for j,row in enumerate(rows.itertuples()):
                        decisions.append(dict(sample_id=row.sample_id,related_group=row.related_group,label=row.label,sequential=sequential,
                            retakes=int(counts[j]),state=int(states[j]),first_score=float(scores[j,0]),final_score=float(scores[j,states[j]])))
    weights=group_weights(rows.related_group.to_numpy(),2000,20261201)
    effects={}
    for sequential in [False,True]:
        task=(scores[np.arange(len(rows)),selections[('screening_value',sequential)]]>payload['threshold'])!=labels
        baseline=(scores[np.arange(len(rows)),selections[('detail_value',sequential)]]>payload['threshold'])!=labels
        diff=task.astype(int)-baseline.astype(int)
        effects['sequential' if sequential else 'single']=dict(error_count_difference=int(diff.sum()),paired_95pct=np.percentile(weights@diff,[2.5,97.5]).tolist())
    pd.DataFrame(records).to_csv(RUN/'equal-budget.csv',index=False)
    pd.DataFrame(decisions).to_csv(RUN/'selected-decisions.csv',index=False)
    result=dict(status='complete',evaluation=protocol['evaluation'],images=len(rows),positives=int(labels.sum()),groups=rows.related_group.nunique(),
        selected=selected,threshold=payload['threshold'],records=records,selected_minus_detail=effects,
        first_capture=outcome(scores,labels,quality,np.zeros(len(rows),dtype=int),payload['threshold']),
        processed_reference=outcome(scores,labels,quality,np.full(len(rows),7,dtype=int),payload['threshold']),
        elapsed_seconds=time.time()-started,original_test_images_inferred=len(rows),test_used_for_fitting=False,
        simulation='one hash-defined local degradation scenario per image; actions remove only the corresponding component',
        bootstrap_unit='known image association groups',bootstrap_repeats=2000)
    write('evaluation-summary.json',result)
    write('status.json',dict(stage='complete',images_completed=len(rows),images_total=len(rows)))
    print(json.dumps(dict(first=result['first_capture'],primary=[r for r in records if r['budget_per_image']==.6],effects=effects),indent=2),flush=True)


if __name__=='__main__':main()
