import numpy as np
from training.joint_evidence import next_state,action_targets,allocate_joint,observed_inputs


def test_new_photo_requires_paying_for_another_reader_call():
    assert next_state(0,3)==1
    assert next_state(1,3)==-1
    assert next_state(1,0)==2
    assert next_state(2,3)==3
    values=np.zeros((1,16,8))
    values[0,0,3]=10
    values[0,1,0]=5
    states,r,c,steps=allocate_joint(values,1,1)
    assert states.tolist()==[2] and r.tolist()==[1] and c.tolist()==[1]
    assert steps[0][1]==3 and steps[1][1]==0


def test_bundle_reserves_both_resources_and_can_unlock_second_reader():
    primary=np.full((1,8),.1)
    pair=primary.copy()
    pair[0,1]=.9
    values=action_targets(primary,pair,[1])
    assert values[0,0,0]==0 and values[0,0,4]>1
    states,r,c,steps=allocate_joint(values,1,1,joint=True)
    assert states.tolist()==[3]
    assert r.sum()==c.sum()==1 and len(steps)==1


def test_uncomputed_second_reader_outputs_cannot_enter_primary_states():
    class IdentityPCA:
        def transform(self,x):return x[:,:2]
    rng=np.random.default_rng(12)
    data=dict(embeddings=rng.normal(size=(2,8,1280)),features=rng.normal(size=(2,8,68)))
    primary=np.full((2,8),.4)
    pair=np.full((2,8),.8)
    secondary=np.full((2,8),.7)
    before=observed_inputs(data,IdentityPCA(),primary,pair,secondary)
    after=observed_inputs(data,IdentityPCA(),primary,np.full_like(pair,.1),np.full_like(secondary,.2))
    np.testing.assert_array_equal(before[:,::2],after[:,::2])
    assert not np.array_equal(before[:,1::2],after[:,1::2])


def test_resource_caps_can_stop_without_consuming_negative_value_actions():
    values=-np.ones((2,16,8))
    values[:,0,3]=.2
    states,r,c,steps=allocate_joint(values,2,2,True,stop_nonpositive=True)
    assert r.sum()==0 and c.sum()==2
    assert states.tolist()==[1,1]
    states,r,c,steps=allocate_joint(values,2,2,False,'capture_then_read',stop_nonpositive=True)
    assert r.sum()==0 and c.sum()==2
