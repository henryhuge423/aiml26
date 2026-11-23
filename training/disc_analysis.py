"""Validation-only risk fitting and matched-pair estimation for disc experiments."""
import numpy as np
import pandas as pd
from scipy.special import logit
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from tools.analyze_expansion_results_20261113 import group_weights

METRICS=('mean_luminance','green_contrast_std','log_laplacian_variance')
SCHEMES={'disease':[], 'q':['q_eyeq'], 'whole':[f'whole_{x}' for x in METRICS],
         'disc':[f'disc_{x}' for x in METRICS], 'off_disc':[f'off_disc_{x}' for x in METRICS],
         'q_and_disc':['q_eyeq']+[f'disc_{x}' for x in METRICS]}


def stable_order(scores,ids):
    return np.lexsort((np.asarray(ids,dtype=str),-np.asarray(scores,dtype=float)))


def fit_risk(validation,development,columns):
    threshold=float(np.quantile(validation.loc[validation.label.eq(0),'e'],.95,method='higher'))
    def matrix(frame):
        z=logit(np.clip(frame.e.to_numpy(),1e-6,1-1e-6))-logit(np.clip(threshold,1e-6,1-1e-6))
        return np.column_stack([z,abs(z),z*z]+[pd.to_numeric(frame[c],errors='coerce').to_numpy() for c in columns])
    val,dev=matrix(validation),matrix(development)
    if np.isnan(val).all(axis=0).any():return None,dict(estimable=False,reason='a validation feature is entirely missing')
    medians=np.nanmedian(val,axis=0)
    val=np.where(np.isfinite(val),val,medians)
    dev=np.where(np.isfinite(dev),dev,medians)
    scaler=StandardScaler();transformed=scaler.fit_transform(val)
    target=(validation.e.to_numpy()>threshold)!=(validation.label.to_numpy()==1)
    if len(np.unique(target))!=2:return None,dict(estimable=False,reason='validation error target has one class')
    model=LogisticRegression(C=1,max_iter=1000).fit(transformed,target)
    return model.predict_proba(scaler.transform(dev))[:,1],dict(estimable=True,threshold=threshold,columns=['z','abs(z)','z_squared']+columns,
                medians=medians.tolist(),scale_mean=scaler.mean_.tolist(),scale_scale=scaler.scale_.tolist(),
                coefficients=model.coef_[0].tolist(),intercept=float(model.intercept_[0]),fit_role='val',target='any E referral error',C=1)


def rank_errors(validation,development,features=None,seed=None):
    if features is not None:
        validation=validation.merge(features.loc[features.split.eq('val')].drop(columns=['split']),on=['sample_id','related_group'],validate='one_to_one')
        development=development.merge(features.loc[features.split.eq('boundary')].drop(columns=['split']),on=['sample_id','related_group'],validate='one_to_one')
    scores={};fits={}
    for name,columns in SCHEMES.items():scores[name],fits[name]=fit_risk(validation,development,columns)
    return scores,fits


def analyze_matched_cases(case_key,region_features,repeats=2000,seed=20261122):
    lookup=region_features.set_index('sample_id');pairs=[];groups=[]
    for control in case_key.loc[case_key.study_role.eq('quality_matched_positive')].to_dict('records'):
        case=lookup.loc[control['matched_case_sample_id']];matched=lookup.loc[control['sample_id']]
        a=pd.to_numeric(case['disc_log_laplacian_variance'],errors='coerce');b=pd.to_numeric(matched['disc_log_laplacian_variance'],errors='coerce')
        if np.isfinite(a) and np.isfinite(b):
            pairs.append(dict(case_id=case.name,control_id=matched.name,difference=float(a-b),
                              case_group=case['related_group'],control_group=matched['related_group']))
    parent={}
    def find(x):
        parent.setdefault(x,x)
        if parent[x]!=x:parent[x]=find(parent[x])
        return parent[x]
    for pair in pairs:
        a,b=find(pair['case_group']),find(pair['control_group'])
        if a!=b:parent[b]=a
    groups=[find(pair['case_group']) for pair in pairs]
    if pairs:
        differences=np.array([p['difference'] for p in pairs]);weights=group_weights(np.array(groups),repeats,seed)
        estimates=weights@differences/weights.sum(axis=1)
        point=float(differences.mean());interval=np.percentile(estimates,[2.5,97.5]).tolist()
    else:point=None;interval=None
    failures={}
    for role in ('shared_miss','quality_matched_positive','negative_control'):
        ids=case_key.loc[case_key.study_role.eq(role),'sample_id'];subset=lookup.loc[ids]
        failures[role]=dict(images=len(subset),localization_failures=int(subset.localization_status.ne('ok').sum()),
                            missing_disc_measurement=int(pd.to_numeric(subset.disc_log_laplacian_variance,errors='coerce').isna().sum()))
    return dict(status='complete',planned_pairs=int(case_key.study_role.eq('quality_matched_positive').sum()),complete_pairs=len(pairs),
                metric='disc log Laplacian variance, shared miss minus matched correct positive',point=point,paired_95pct=interval,
                bootstrap_unit='complete pairs connected by either member association group',bootstrap_groups=len(set(groups)),
                failures=failures,pairs=pairs)


def feature_stratum_estimable(present_groups,absent_groups,minimum=20):
    return present_groups>=minimum and absent_groups>=minimum
