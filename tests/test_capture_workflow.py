import io
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app.server import create_app
from training.capture_quality import workflow_decision,readability_status


def quality(*,sharp=-5,coverage=1,readable=False,reasons=()):
    return dict(whole_q=.5,localization='ok',coverage=coverage,local_sharpness=sharp,
        whole_sharpness=sharp,
        disc_box=[20,20,60,60],reasons=list(reasons),guidance=[],
        requirements=dict.fromkeys(['disc_complete','superior_rim','inferior_rim','cup_boundary'],'Y' if readable else 'U'))


def test_best_capture_prefers_readability_and_does_not_discard_first():
    first=dict(quality=quality(sharp=-3,readable=True))
    second=dict(quality=quality(sharp=-2,readable=False))
    result=workflow_decision([first,second])
    assert result['best_capture_index']==0 and result['action']=='analyze'
    assert workflow_decision([dict(quality=quality()),dict(quality=quality(sharp=-8))])['best_capture_index']==0


def test_unknown_quality_never_passes_and_failure_uses_bounded_retake():
    assert workflow_decision([dict(quality=quality())])['action']=='assess'
    first=dict(quality=quality(reasons=['defocus']))
    assert workflow_decision([first])['action']=='retake'
    assert workflow_decision([first,first])['action']=='refer'
    assert workflow_decision([first],closed=True)['action']=='refer'
    with pytest.raises(ValueError):workflow_decision([first]*3)
    with pytest.raises(ValueError):readability_status({'disc_complete':'Y'})


def test_unavailable_local_region_falls_back_to_whole_image_for_both_captures():
    first=quality(sharp=-2)
    second=quality(sharp=-1)
    second['local_sharpness']=None
    second['whole_sharpness']=-1
    assert workflow_decision([dict(quality=first),dict(quality=second)])['best_capture_index']==1


class FakeInference:
    def analyze(self,rgb):
        return dict(quality=quality(reasons=['defocus']),disease=dict(score=.1,threshold=.5,positive=False,
            calibration='test fixture',score_is_population_probability=False),models={})


def image_file():
    stream=io.BytesIO();Image.fromarray(np.full((128,128,3),100,dtype=np.uint8)).save(stream,'PNG')
    return ('photo.png',stream.getvalue(),'image/png')


def new(client):
    return client.post('/api/sessions',json=dict(subject='P1',eye='right',device='D1',operator='O1',max_retakes=1)).json()['id']


def test_api_retakes_ratings_persistence_export_and_terminal_session(tmp_path):
    client=TestClient(create_app(tmp_path,FakeInference()))
    identity=new(client)
    path=f'/api/sessions/{identity}'
    first=client.post(path+'/captures',files={'image':image_file()}).json()
    assert first['decision']['action']=='retake'
    second=client.post(path+'/captures',files={'image':image_file()},data={'action':'refocus'}).json()
    assert len(second['captures'])==2 and second['decision']['action']=='analyze'
    assert second['decision']['result']=='screen_negative'
    assert second['events'][1]['action']=='refocus'
    assert client.post(path+'/captures',files={'image':image_file()},data={'action':'routine'}).status_code==409
    capture_id=first['captures'][0]['id']
    rating=dict.fromkeys(['disc_complete','superior_rim','inferior_rim','cup_boundary'],'Y')
    accepted=client.put(path+'/ratings/'+capture_id,json=rating).json()
    assert accepted['decision']['action']=='analyze' and accepted['decision']['best_capture_index']==0
    assert accepted['decision']['result']=='screen_negative'
    assert client.get(path+'/images/'+capture_id).status_code==200
    assert client.get(path+'/images/../../secret').status_code!=200
    assert client.post(path+'/finish').json()['closed']
    assert client.put(path+'/ratings/'+capture_id,json=rating).status_code==409
    restored=TestClient(create_app(tmp_path,FakeInference()))
    record=restored.get(path+'/export').json()
    assert record['closed'] and record['eye']=='right' and len(record['captures'])==2


def test_invalid_upload_missing_session_and_action_do_not_consume_budget(tmp_path):
    client=TestClient(create_app(tmp_path,FakeInference()))
    path=f'/api/sessions/{new(client)}'
    assert client.post(path+'/captures',files={'image':('bad.png',b'bad','image/png')}).status_code==422
    assert client.post(path+'/captures',files={'image':image_file()},data={'action':'refocus'}).status_code==422
    assert client.get(path).json()['captures']==[]
    assert client.get('/api/sessions/missing').status_code==404
    assert client.put(path+'/ratings/missing',json=dict.fromkeys(['disc_complete','superior_rim','inferior_rim','cup_boundary'],'Y')).status_code==404
