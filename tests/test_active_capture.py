import io
import numpy as np
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app.server import create_app
from training.active_capture import detail_retention,capture_parameters,simulate_capture,active_workflow_decision


def photo():
    yy,xx=np.mgrid[:128,:128]
    plane=(80+100*((xx%13)<3)+40*((yy%17)<2)).clip(0,255).astype(np.uint8)
    return np.stack([plane,plane,plane],axis=2)


def test_action_changes_only_matching_component_and_restores_local_detail():
    reference=photo()
    parameters=capture_parameters(42,4)
    first=simulate_capture(reference,parameters)
    exposed=simulate_capture(reference,parameters,'exposure')
    explicit=dict(parameters,exposure=1.)
    assert np.array_equal(exposed,simulate_capture(reference,explicit))
    assert detail_retention(reference,reference)[1]==pytest.approx(1)
    assert detail_retention(reference,first)[1]<detail_retention(reference,reference)[1]
    assert not np.array_equal(exposed,reference)


def capture(gain=.2):
    return dict(quality=dict(localization='ok',coverage=1.,local_sharpness=-3.,whole_sharpness=-3.,
        requirements=dict.fromkeys(['disc_complete','superior_rim','inferior_rim','cup_boundary'],'U'),reasons=[],guidance=[]),
        active_quality=dict(expected_gain=gain,recommended_action='refocus',detail_index=.6),
        disease=dict(positive=False,score=.1,threshold=.5))


def test_screening_is_available_without_observations_and_budget_is_configurable():
    row=capture()
    result=active_workflow_decision([row],max_retakes=2)
    assert result['action']=='retake' and result['result']=='screen_negative'
    assert result['automatic'] and result['retakes_remaining']==2
    assert active_workflow_decision([row,row,row],max_retakes=2)['action']=='analyze'
    assert active_workflow_decision([row],closed=True)['action']=='analyze'
    assert active_workflow_decision([capture(gain=0)],max_retakes=2)['action']=='analyze'
    with pytest.raises(ValueError):active_workflow_decision([row]*4,max_retakes=2)


class Engine:
    def analyze(self,rgb):
        return capture()


def test_api_runs_three_captures_and_finishes_without_any_ratings(tmp_path):
    client=TestClient(create_app(tmp_path,Engine()))
    identity=client.post('/api/sessions',json=dict(subject='Demo',eye='left',operator='Group',device='Camera',max_retakes=2)).json()['id']
    stream=io.BytesIO();Image.fromarray(photo()).save(stream,'PNG')
    for i in range(3):
        response=client.post(f'/api/sessions/{identity}/captures',files={'image':('x.png',stream.getvalue(),'image/png')},
            data={'action':'first_capture' if i==0 else 'refocus'})
        assert response.status_code==200
        assert response.json()['decision']['result']=='screen_negative'
    assert client.post(f'/api/sessions/{identity}/finish').json()['closed']
    assert not any(event['event']=='operator_readability' for event in client.get(f'/api/sessions/{identity}').json()['events'])
