"""Meaningful data-identity, role, annotation, and coordinate safeguards."""
import numpy as np
import pandas as pd
import pytest
from training.disc_quality import join_features, interpret_features, rim_abnormality, split_guard, to_model, to_file, location_from_mask
from tools.prepare_disc_locator_20261122 import training_guard
from training.disc_regions import measure_regions,overlap,apply_local_defocus,defocus_mask,stress_pair_eligible
from training.disc_analysis import fit_risk,stable_order,feature_stratum_estimable


def project(ids):
    return pd.DataFrame(dict(sample_id=[f's{i}' for i in range(len(ids))],source_image_id=ids,
                             split=['val']*len(ids),related_group=[f'g{i}' for i in range(len(ids))],label=[1]*len(ids)))


def test_join_requires_unique_source_identifier():
    p=project(['EyePACS-TRAIN-RG-1.jpg','TRAIN000001.jpg','TRAIN000002'])
    labels=pd.DataFrame([{'Eye ID':'TRAIN000001','Final Label':'RG'},
                         {'Eye ID':'TRAIN000002','Final Label':'RG'},
                         {'Eye ID':'TRAIN000002','Final Label':'RG'}])
    joined,_=join_features(p,labels,dict(project_id='source_image_id',label_id='Eye ID'))
    assert joined.match_status.to_list()==['unmatched','matched','ambiguous_duplicate_identifier']


def test_feature_missing_is_not_absent():
    assert rim_abnormality(1,np.nan)==1
    assert np.isnan(rim_abnormality(0,np.nan))
    assert rim_abnormality(0,0)==0
    row={'Final Label':'NRG','Label G1':'NRG','G1 ANRS':'0'}
    assert np.isnan(interpret_features(row)['ANRS'])


def test_feature_disagreement_uses_agreeing_referral_graders():
    row={'Final Label':'RG','Label G1':'RG','Label G2':'NRG','Label G3':'RG',
         'G1 ANRS':'1','G2 ANRS':'0','G3 ANRS':'0','G1 ANRI':'1','G3 ANRI':'1'}
    features=interpret_features(row)
    assert np.isnan(features['ANRS']) and features['ANRI']==1


def test_split_guard_rejects_test_and_cross_role_groups():
    p=project(['a','b']);p.loc[0,'split']='test'
    with pytest.raises(ValueError):split_guard(p)
    p.loc[0,'split']='boundary';p.related_group='same'
    with pytest.raises(ValueError):split_guard(p)


def test_padded_coordinates_round_trip():
    center,diameter=to_model((256,192),80,512,384)
    assert center==(160,160) and diameter==50
    restored,d=to_file(center,diameter,512,384)
    assert restored==(256,192) and d==80


@pytest.mark.parametrize('size',[(511,384),(384,511),(2448,3264)])
def test_asymmetric_padding_round_trip(size):
    center=(size[0]*.31,size[1]*.6)
    translated,d=to_model(center,123,*size)
    restored,diameter=to_file(translated,d,*size)
    assert np.allclose(restored,center) and np.isclose(diameter,123)


def test_border_or_empty_disc_is_recorded():
    mask=np.zeros((12,12),dtype=bool)
    assert location_from_mask(mask).status=='empty_mask'
    mask[:3,:3]=True
    assert location_from_mask(mask).status=='mask_touches_border'


def test_locator_training_rejects_protected_associations():
    p=project(['a']);p['source']='chaksu';p['split']='train';p['official_split']='train';p['sha256']='abc'
    protected=p.copy();protected['sample_id']='b';protected['split']='test'
    with pytest.raises(ValueError,match='protected'):training_guard(p,pd.concat([p,protected]))


def test_control_regions_have_equal_size_and_do_not_overlap():
    rgb=np.full((400,400,3),128,np.uint8)
    mask=np.zeros((400,400),bool);mask[180:220,120:160]=True
    location=location_from_mask(mask)
    measured=measure_regions(rgb,location)
    a,b=measured['disc_box'],measured['off_disc_box']
    assert measured['region_status']=='ok' and not overlap(a,b)
    assert a[2]-a[0]==b[2]-b[0] and a[3]-a[1]==b[3]-b[1]


def test_defocus_zero_is_identity():
    rgb=np.random.default_rng(1).integers(0,256,(100,100,3),dtype=np.uint8)
    assert np.array_equal(rgb,apply_local_defocus(rgb,(50,50),10,0))


def test_defocus_changes_only_mask_support():
    rgb=np.random.default_rng(2).integers(0,256,(100,100,3),dtype=np.uint8)
    mask=defocus_mask(rgb.shape,(50,50),10)
    changed=apply_local_defocus(rgb,(50,50),10,2)
    assert np.array_equal(rgb[mask==0],changed[mask==0])
    assert not np.array_equal(rgb[mask==1],changed[mask==1])


def test_defocus_pair_uses_equal_geometry():
    masks=[defocus_mask((320,320),(x,160),37.8) for x in (80,200)]
    assert np.isclose(masks[0].sum(dtype=np.float64),masks[1].sum(dtype=np.float64))
    assert (masks[0]>0).sum()==(masks[1]>0).sum()


def test_stress_skips_missing_control_as_pair():
    rgb=np.full((100,100,3),128,np.uint8)
    valid,reason=stress_pair_eligible(rgb,(50,50),None,10)
    assert not valid and reason=='missing_control'


def risk_rows(n):
    return pd.DataFrame(dict(sample_id=[f'p{i:04d}' for i in range(n)],e=np.linspace(.01,.99,n),
                             label=np.arange(n)%2,local=np.arange(n,dtype=float)))


def test_missing_roi_stays_in_773_image_denominator():
    validation=risk_rows(40);development=risk_rows(773);development['local']=np.nan
    scores,fit=fit_risk(validation,development,['local'])
    assert len(scores)==773 and np.isfinite(scores).all() and fit['estimable']


def test_validation_fit_ignores_development_features_for_imputation():
    validation=risk_rows(40);a=risk_rows(20);b=a.copy();b['local']=1000000
    _,fit_a=fit_risk(validation,a,['local']);_,fit_b=fit_risk(validation,b,['local'])
    assert fit_a['medians']==fit_b['medians'] and fit_a['scale_mean']==fit_b['scale_mean']


def test_equal_capacity_and_stable_ties():
    order=stable_order([.5,.5,.5],['c','a','b'])
    assert order.tolist()==[1,2,0]


def test_feature_stratum_with_fewer_than_20_groups_is_descriptive():
    assert not feature_stratum_estimable(19,20)
    assert not feature_stratum_estimable(20,0)
    assert feature_stratum_estimable(20,20)
