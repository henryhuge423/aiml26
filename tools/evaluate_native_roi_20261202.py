"""Fit thumbnail-only request values and evaluate matched anatomical-detail budgets."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS','4')
import joblib
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingRegressor,HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupKFold,GroupShuffleSplit
from sklearn.metrics import roc_auc_score
from tools.evaluate_publication_acquisition_20261202 import paired_difference
from training.data import sha256
from training.resolution_allocation import allocate_resolution

RUN=ROOT/'runs/native_roi_20261202'
FRACTIONS=[0,.1,.2,.3,.5,.6,1]


def logits(p):
    p=np.clip(p,1e-5,1-1e-5)
    return np.log(p/(1-p))


def weights(rows):
    counts=rows.groupby(['source','label']).size().to_dict()
    w=np.asarray([1/np.sqrt(counts[(r.source,r.label)]) for r in rows.itertuples()])
    return w/w.mean()


def fit_readers(data,rows,raw_fixed=False):
    y=rows.label.to_numpy()
    w=weights(rows)
    g=logits(data['primary'])
    native,low=logits(data['native']),logits(data['low'])
    pca=logits(data['global_secondary'])
    def fit(x,y,w):return LogisticRegression(C=1,max_iter=500).fit(x,y,sample_weight=w)
    return dict(raw_fixed=raw_fixed,primary=fit(g[:,None],y,w),roi=fit(np.r_[native,low][:,None],np.tile(y,2),np.tile(w/2,2)),
        joint=fit(np.column_stack([np.tile(g,2),np.r_[native,low]]),np.tile(y,2),np.tile(w/2,2)),
        global_pair=fit(np.column_stack([g,pca]),y,w))


def predict_readers(models,data):
    g=logits(data['primary'])
    if models.get('raw_fixed',False):
        secondary=models['global_pair'].predict_proba(np.column_stack([g,logits(data['global_secondary'])]))[:,1]
        return np.c_[data['primary'],data['native'],data['low'],secondary]
    p=[models['primary'].predict_proba(g[:,None])[:,1]]
    for key in ['native','low']:
        p.append(models['joint'].predict_proba(np.column_stack([g,logits(data[key])]))[:,1])
    p.append(models['global_pair'].predict_proba(np.column_stack([g,logits(data['global_secondary'])]))[:,1])
    return np.column_stack(p)


def subset(data,ids):return {k:v[ids] for k,v in data.items()}


def crossfit_readers(data,rows,raw_fixed=False):
    result=np.empty((len(rows),4))
    for train,hold in GroupKFold(3).split(rows,groups=rows.related_group):
        models=fit_readers(subset(data,train),rows.iloc[train].reset_index(drop=True),raw_fixed)
        result[hold]=predict_readers(models,subset(data,hold))
    return result


def loss(probability,y):
    return ((probability>.5)!=y[:,None]).astype(float)+.1*(probability-y[:,None])**2


def fit_values(x,probability,rows,leaves,minimum,auxiliary=None,mode='absolute_gain'):
    risks=loss(probability,rows.label.to_numpy())
    gain=risks[:,0,None]-risks[:,1:]
    if mode=='incremental_pixels':gain=np.c_[risks[:,0]-risks[:,2],risks[:,2]-risks[:,1],risks[:,0]-risks[:,3]]
    sample_weight=weights(rows)
    if auxiliary is not None:
        ax,ap,ar,strength=auxiliary
        auxiliary_risk=loss(ap,ar.label.to_numpy())
        x=np.concatenate([x,ax])
        auxiliary_gain=auxiliary_risk[:,0,None]-auxiliary_risk[:,1:]
        if mode=='incremental_pixels':auxiliary_gain=np.c_[auxiliary_risk[:,0]-auxiliary_risk[:,2],auxiliary_risk[:,2]-auxiliary_risk[:,1],auxiliary_risk[:,0]-auxiliary_risk[:,3]]
        gain=np.concatenate([gain,auxiliary_gain])
        sample_weight=np.r_[sample_weight,weights(ar)*strength*len(rows)/len(ar)]
    models=[]
    for i in range(3):
        model=HistGradientBoostingRegressor(max_iter=150,max_leaf_nodes=leaves,min_samples_leaf=minimum,
            l2_regularization=10,early_stopping=False,random_state=20261202)
        model.fit(x,gain[:,i],sample_weight=sample_weight)
        models.append(model)
    return dict(heads=models,mode=mode)


def values(models,x):
    if isinstance(models,list):return np.column_stack([m.predict(x) for m in models])
    p=np.column_stack([m.predict(x) for m in models['heads']])
    if models['mode']=='incremental_pixels':return np.c_[p[:,0]+p[:,1],p[:,0],p[:,2]]
    return p


def selected(rank,count):
    result=np.zeros(len(rank),dtype=bool)
    result[np.argsort(-rank,kind='stable')[:count]]=True
    return result


def metrics(p,y):
    call=p>.5
    return dict(errors=int((call!=y).sum()),fn=int(((y==1)&~call).sum()),fp=int(((y==0)&call).sum()),
        brier=float(np.mean((p-y)**2)),auc=float(roc_auc_score(y,p)) if len(np.unique(y))==2 else None)


def cheap_inputs(cached,pca):
    return np.c_[cached['features'],pca.transform(cached['embeddings']),logits(cached['primary'])]


def feature_inputs(cached,pca,quality_head):
    cheap=cheap_inputs(cached,pca)
    return np.c_[cheap,quality_head.predict(cheap)]


def main():
    global RUN
    parser=argparse.ArgumentParser()
    parser.add_argument('--wait-for-cache',action='store_true')
    parser.add_argument('--run',default='runs/native_roi_20261202')
    parser.add_argument('--manifest',default='data/prepared/native_roi_20261202/manifest.csv')
    parser.add_argument('--raw-fixed-readout',action='store_true')
    args=parser.parse_args()
    RUN=ROOT/args.run
    if args.wait_for_cache:
        while not (RUN/'cache-summary.json').exists():time.sleep(5)
    manifest=pd.read_csv(ROOT/args.manifest,keep_default_na=False,low_memory=False)
    index=pd.read_csv(RUN/'evidence-index.csv',keep_default_na=False)
    with np.load(RUN/'evidence.npz') as f:cached={key:f[key].astype(np.float32) for key in f.files}
    lookup={s:i for i,s in enumerate(index.sha256)}
    manifest['evidence_index']=manifest.sha256.map(lookup)
    train=manifest[manifest.role.eq('train')].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    train_hashes=set(train.actual_source_sha256)
    val=manifest[manifest.role.eq('validation')&~manifest.actual_source_sha256.isin(train_hashes)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
    data=subset(cached,val.evidence_index.to_numpy())
    pca=PCA(32,random_state=20261202).fit(cached['embeddings'][train.evidence_index.to_numpy()])
    cheap_descriptors=cheap_inputs(cached,pca)
    quality_targets=np.c_[cached['quality'],cached['global_quality']]
    quality_curve=[]
    quality_best=None
    train_ids=train.evidence_index.to_numpy()
    val_ids=val.evidence_index.to_numpy()
    for alpha in [10,100,1000]:
        quality_head=make_pipeline(StandardScaler(),Ridge(alpha=alpha))
        quality_head.fit(cheap_descriptors[train_ids],quality_targets[train_ids])
        mae=float(np.abs(quality_head.predict(cheap_descriptors[val_ids])-quality_targets[val_ids]).mean())
        quality_curve.append(dict(alpha=alpha,validation_teacher_mae=mae))
        if quality_best is None or mae<quality_best:
            quality_best,chosen_quality=mae,quality_head
    quality_head=chosen_quality
    features=feature_inputs(cached,pca,quality_head)
    distilled_quality=quality_head.predict(cheap_descriptors)
    x=features[val.evidence_index.to_numpy()]
    inner,hold=next(GroupShuffleSplit(n_splits=1,test_size=.3,random_state=20261202).split(val,groups=val.related_group))
    inner_rows=val.iloc[inner].reset_index(drop=True)
    teacher=crossfit_readers(subset(data,inner),inner_rows,args.raw_fixed_readout)
    readers=fit_readers(subset(data,inner),inner_rows,args.raw_fixed_readout)
    validation=predict_readers(readers,subset(data,hold))
    train_probability=predict_readers(readers,subset(cached,train.evidence_index.to_numpy()))
    train_x=features[train.evidence_index.to_numpy()]
    records=[]
    best=None
    candidates=[(3,40,0),(7,40,0),(15,40,0),(31,40,0),(7,80,0),(7,40,.25),(15,40,.25),(15,40,1)]
    candidates=[(*p,'absolute_gain') for p in candidates]+[(7,40,0,'incremental_pixels'),(15,40,0,'incremental_pixels'),(31,40,0,'incremental_pixels'),(15,40,.25,'incremental_pixels')]
    for leaves,minimum,strength,mode in candidates:
        auxiliary=(train_x,train_probability,train,strength) if strength else None
        model=fit_values(x[inner],teacher,inner_rows,leaves,minimum,auxiliary,mode)
        forecast=values(model,x[hold])
        errors=[]
        for fraction in [.1,.3,.6]:
            use=selected(forecast[:,0],int(np.ceil(fraction*len(hold))))
            prediction=np.where(use,validation[:,1],validation[:,0])
            errors.append(int(((prediction>.5)!=val.label.to_numpy()[hold]).sum()))
        allocation=allocate_resolution(forecast[:,[1,0]],int(np.ceil(.6*len(hold))),int(np.ceil(.3*len(hold))))
        planned=validation[:,[0,2,1]][np.arange(len(hold)),allocation]
        joint_errors=int(((planned>.5)!=val.label.to_numpy()[hold]).sum())
        record=dict(leaves=leaves,minimum=minimum,auxiliary_train_weight=strength,mode=mode,errors=errors,
            primary_two_resource_errors=joint_errors)
        records.append(record)
        score=(joint_errors,sum(errors))
        if best is None or score<best:
            best=score
            chosen=(leaves,minimum,strength,mode)
        print('risk selection '+json.dumps(record),flush=True)
    oof=crossfit_readers(data,val,args.raw_fixed_readout)
    readers=fit_readers(data,val,args.raw_fixed_readout)
    auxiliary=(train_x,predict_readers(readers,subset(cached,train.evidence_index.to_numpy())),train,chosen[2]) if chosen[2] else None
    request=fit_values(x,oof,val,*chosen[:2],auxiliary,chosen[3])
    # This cheap classifier uses exactly the information available before a request.
    # Its inclusion checks whether extra gains can be obtained without new ROI pixels.
    cheap=HistGradientBoostingClassifier(max_iter=150,max_leaf_nodes=7,min_samples_leaf=80,
        l2_regularization=10,early_stopping=False,random_state=20261202)
    cheap.fit(x,val.label,sample_weight=weights(val))
    joblib.dump(dict(readers=readers,request=request,pca=pca,cheap=cheap,quality_head=quality_head),RUN/'request-models.joblib')
    training=dict(status='complete',policy_validation_photos=len(val),reader_train_unique_actual_photos=len(train),
        raw_fixed_readout=args.raw_fixed_readout,
        manifest_path=args.manifest,
        selected_risk=dict(leaves=chosen[0],minimum=chosen[1],auxiliary_train_weight=chosen[2],mode=chosen[3]),selection=records,
        selection_objective='minimum internal-hold classification errors at C=0.6, B=0.3; single-resource curve errors break ties',
        auxiliary_supervision='ordinary reader-training photos optionally supervise request benefit; weight selected using separate validation photos',
        information='thumbnail descriptors, global embedding, original dimensions, distilled quality; no native ROI scores or texture',
        quality_distillation=quality_curve,quality_teacher_sources='FIQS, EyeQ ordinal teacher, FunPiQ/EyeQ dense masks; ridge student uses only already-computed descriptors',
        teacher='three-fold photo-association-group out-of-fold shared calibration and diagnostic fusion',
        code_sha256=sha256(Path(__file__)),model_sha256=sha256(RUN/'request-models.joblib'))
    (RUN/'request-training-summary.json').write_text(json.dumps(training,indent=2),encoding='utf-8')
    scopes=['publication_evaluation','disease_evaluation']
    totals=[]
    source_records=[]
    paired=[]
    decisions=[]
    val_hashes=set(val.actual_source_sha256)
    for scope in scopes:
        rows=manifest[manifest.role.eq(scope)&~manifest.actual_source_sha256.isin(train_hashes|val_hashes)].drop_duplicates('actual_source_sha256').reset_index(drop=True)
        ids=rows.evidence_index.to_numpy()
        observed=predict_readers(readers,subset(cached,ids))
        gain=values(request,features[ids])
        cheap_probability=cheap.predict_proba(features[ids])[:,1]
        y=rows.label.to_numpy()
        quality=cached['quality'][ids,5]+.5*cached['quality'][ids,4]
        uncertainty=1-np.abs(2*observed[:,0]-1)
        rng=np.random.default_rng(20261202)
        random=rng.random(len(rows))
        detail=cached['features'][ids,-5] # geometry: log(1 + native disc diameter)
        for fraction in FRACTIONS:
            capacity=int(np.ceil(fraction*len(rows)))
            learned=selected(gain[:,0],capacity)
            policies={}
            for name,rank in [('task_value',gain[:,0]),('uncertainty',uncertainty),('quality',quality),
                ('high_quality',-quality),
                ('quality_resolution',(1-np.clip(quality,0,1))*np.maximum(0,np.log(np.maximum(rows.original_width,rows.original_height)/320))),
                ('distilled_quality',distilled_quality[ids,5]+.5*distilled_quality[ids,4]),
                ('fiqs_quality',-cached['global_quality'][ids,0]),('eyeq_quality',-cached['global_quality'][ids,1]),
                ('uncertainty_resolution',uncertainty*np.maximum(0,np.log(np.maximum(rows.original_width,rows.original_height)/320))),
                ('random',random),('native_diameter',detail)]:
                use=selected(rank,capacity)
                policies['native_'+name]=(use,np.where(use,observed[:,1],observed[:,0]))
            policies['low_same_cases']=(learned,np.where(learned,observed[:,2],observed[:,0]))
            policies['low_task_value']=(selected(gain[:,1],capacity),np.where(selected(gain[:,1],capacity),observed[:,2],observed[:,0]))
            policies['global_secondary_task_value']=(selected(gain[:,2],capacity),np.where(selected(gain[:,2],capacity),observed[:,3],observed[:,0]))
            if fraction in [0,1]:policies['cheap_classifier']=(np.zeros(len(rows),bool),cheap_probability)
            for name,(use,p) in policies.items():
                item=dict(scope=scope,policy=name,fraction=fraction,images=len(rows),reader_calls=int(use.sum()),
                    native_crop_png_bytes=int(rows.loc[use,'native_bytes'].sum()) if name.startswith('native_') else 0,
                    **metrics(p,y))
                totals.append(item)
                for source,g in rows.groupby('source'):
                    ix=g.index.to_numpy()
                    source_records.append(dict(scope=scope,source=source,policy=name,fraction=fraction,images=len(g),
                        reader_calls=int(use[ix].sum()),**metrics(p[ix],y[ix])))
                if fraction in [.3,.6,1]:
                    for row,score,read in zip(rows.itertuples(),p,use):
                        decisions.append(dict(scope=scope,sample_id=row.sample_id,source=row.source,
                            related_group=row.related_group,actual_source_sha256=row.actual_source_sha256,label=int(row.label),
                            fraction=fraction,policy=name,prediction=float(score),requested=bool(read),
                            disc_diameter_native=float(row.disc_diameter_native),original_side=max(row.original_width,row.original_height)))
            base=policies['native_task_value'][1]
            for comparison in ['native_uncertainty','native_quality','low_same_cases']:
                other=policies[comparison][1]
                delta=((base>.5)!=y).astype(int)-((other>.5)!=y).astype(int)
                paired.append(dict(scope=scope,fraction=fraction,comparison=comparison,errors_delta=int(delta.sum()),
                    **paired_difference(delta,rows.related_group.to_numpy(),2000,20261202)))
        standalone=[('primary',observed[:,0])]
        if not args.raw_fixed_readout:
            standalone.extend([('native_roi_alone',readers['roi'].predict_proba(logits(cached['native'][ids])[:,None])[:,1]),
                ('low_roi_alone',readers['roi'].predict_proba(logits(cached['low'][ids])[:,None])[:,1])])
        for name,p in standalone:
            totals.append(dict(scope=scope,policy=name,fraction=None,images=len(rows),reader_calls=0 if name=='primary' else len(rows),**metrics(p,y)))
        print(scope,'complete',len(rows),flush=True)
    pd.DataFrame(decisions).to_csv(RUN/'request-decisions.csv',index=False)
    pd.DataFrame(totals).to_csv(RUN/'request-budget-results.csv',index=False)
    pd.DataFrame(source_records).to_csv(RUN/'request-source-results.csv',index=False)
    summary=dict(status='complete',scope='same-photo native resolution evidence; exploratory existing cohorts; natural image quality',
        totals=totals,paired=paired,training=training,source_records=source_records,
        primary_decoder=readers['primary'].coef_.tolist(),joint_decoder=readers['joint'].coef_.tolist(),
        budget='global population, ceil(fraction * photos), all policies share capacity and threshold 0.5',
        native_low_control='same ROI network, same physical box, same shared fusion, same cases',
        excluded_actual_train_and_validation_photos=True)
    (RUN/'evaluation-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps([r for r in totals if r['fraction'] in [0,.3,.6,1]],indent=2),flush=True)


if __name__=='__main__':main()
