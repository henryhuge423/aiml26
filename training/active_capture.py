"""Learn how acquisition actions change local detail, using paired interventions."""
from pathlib import Path
import json
import math
import cv2
import numpy as np
from PIL import Image
from .disc_regions import square

ACTIONS = ('refocus','exposure','obstruction')
PARTS = ('superior','inferior','center')
PART_LABELS = {'superior':'上方盘缘邻域','inferior':'下方盘缘邻域','center':'视盘中央'}
ACTION_LABELS = {'refocus':'重新对焦','exposure':'调整曝光','obstruction':'调整睁眼与取景'}
ACTION_ADVICE = {'refocus':'对焦到视盘边缘，固定头位和相机，待画面稳定后拍摄。',
                 'exposure':'调整照明与曝光，让盘缘和视盘中央的细节显现。',
                 'obstruction':'请受检者睁眼并稳定注视，调整相机位置，让目标区域进入画面。'}


def region_masks(size=128):
    yy,xx=np.mgrid[:size,:size]
    radius=np.sqrt((xx-size/2)**2+(yy-size/2)**2)/(size/4)
    return {'superior':(radius>=.55)&(radius<=1.1)&(yy<size/2),
            'inferior':(radius>=.55)&(radius<=1.1)&(yy>=size/2),
            'center':radius<.55,'whole':np.ones((size,size),dtype=bool)}


def detail_features(crop):
    green=crop[...,1].astype(np.float32)/255
    lap=cv2.Laplacian(green,cv2.CV_32F)
    values=[]
    for mask in region_masks(crop.shape[0]).values():
        g=green[mask]
        values.extend([float(g.mean()),float(g.std()),math.log(max(float(lap[mask].var()),1e-12)),
            float((g<.03).mean()),float((crop.max(2)[mask]>=250).mean()),
            float(np.abs(lap[mask]).mean()),float(np.quantile(g,.9)-np.quantile(g,.1))])
    return np.asarray(values,dtype=np.float32)


def detail_retention(reference,captured):
    """SSIM averaged over geometrically defined rim neighborhoods and center."""
    x=reference[...,1].astype(np.float32)/255
    y=captured[...,1].astype(np.float32)/255
    ux=cv2.GaussianBlur(x,(11,11),1.5)
    uy=cv2.GaussianBlur(y,(11,11),1.5)
    vx=cv2.GaussianBlur(x*x,(11,11),1.5)-ux*ux
    vy=cv2.GaussianBlur(y*y,(11,11),1.5)-uy*uy
    cov=cv2.GaussianBlur(x*y,(11,11),1.5)-ux*uy
    ssim=((2*ux*uy+.01**2)*(2*cov+.03**2))/((ux*ux+uy*uy+.01**2)*(vx+vy+.03**2))
    parts=np.asarray([float(np.clip(ssim[region_masks(x.shape[0])[key]].mean(),0,1)) for key in PARTS])
    return parts,float(parts@np.asarray([.4,.4,.2]))


def capture_parameters(seed,scenario):
    rng=np.random.default_rng(seed)
    scenario=int(scenario)%12
    blur=scenario in (1,4,5,7,8,9)
    exposure=scenario in (2,4,6,7,8,10)
    obstruction=scenario in (3,5,6,7,8,11)
    gain=float(rng.uniform(.15,.5) if rng.random()<.5 else rng.uniform(1.6,3.0)) if exposure else 1.
    row=int(rng.integers(24,80))
    height=int(rng.integers(15,40))
    return dict(sigma=float(rng.uniform(1,4.5)) if blur else 0.,exposure=gain,
                obstruction=(row,min(124,row+height)),opacity=float(rng.uniform(.65,1)) if obstruction else 0.)


def simulate_capture(reference,parameters,action=None):
    p=dict(parameters)
    if action=='refocus':p['sigma']=0.
    elif action=='exposure':p['exposure']=1.
    elif action=='obstruction':p['opacity']=0.
    result=reference.copy()
    if p['sigma']:
        result=cv2.GaussianBlur(result,(0,0),p['sigma'])
    result=np.clip(np.rint(result.astype(np.float32)*p['exposure']),0,255).astype(np.uint8)
    if p['opacity']:
        y1,y2=p['obstruction']
        result[y1:y2]=np.rint(result[y1:y2]*(1-p['opacity'])).astype(np.uint8)
    return result


class ActionGainPredictor:
    def __init__(self,checkpoint):
        import joblib

        payload=joblib.load(Path(checkpoint))
        self.models=payload['models']
        self.metadata=payload['metadata']

    def predict_values(self, features):
        return [model.predict(features)[0] for model in self.models]

    def predict_crop(self,crop):
        values=np.asarray(self.predict_values(detail_features(crop)[None]))
        parts=np.clip(values[:3],0,1)
        gains=np.clip(values[3:],-1,1)
        current=float(parts@np.asarray([.4,.4,.2]))
        best=int(np.argmax(gains))
        return dict(detail_index=current,parts=[dict(key=key,label=PART_LABELS[key],score=float(score)) for key,score in zip(PARTS,parts)],
            action_gains={key:float(value) for key,value in zip(ACTIONS,gains)},
            recommended_action=ACTIONS[best],recommended_label=ACTION_LABELS[ACTIONS[best]],
            expected_gain=float(gains[best]),expected_detail_index=float(np.clip(current+gains[best],0,1)),
            advice=ACTION_ADVICE[ACTIONS[best]],score_definition='predicted reference-relative local SSIM; 0-1 detail index')

    def analyze(self,rgb,location):
        if location.status!='ok':
            return dict(detail_index=None,parts=[],action_gains={},recommended_action='recenter',
                recommended_label='调整取景',expected_gain=None,expected_detail_index=None,
                advice='调整相机位置，让视盘及周围眼底进入画面后重新拍摄。')
        box=square(location.center_xy,max(2,round(2*location.diameter_px)))
        crop=np.asarray(Image.fromarray(rgb).crop(box).resize((128,128),Image.Resampling.BILINEAR))
        result=self.predict_crop(crop)
        result['disc_box']=list(box)
        return result


class PairedCaptureRanker:
    """Positive-weight paired calibration for image preference and local sharpness."""
    def __init__(self,checkpoint):
        path = Path(checkpoint)
        if path.suffix == ".json":
            self.payload = json.loads(path.read_text(encoding="utf-8"))
        else:
            import joblib

            self.payload = joblib.load(path)

    def analyze(self,rgb,location,whole_q,whole_sharpness):
        local=[]
        if location.status=='ok':
            box=square(location.center_xy,max(2,round(2*location.diameter_px)))
            crop=np.asarray(Image.fromarray(rgb).crop(box).resize((128,128),Image.Resampling.BILINEAR))
            x=detail_features(crop)
            local=x[[2,9,16]]
        else:local=np.asarray(self.payload['local_mean'])
        values=np.asarray([whole_q,whole_sharpness if whole_sharpness is not None else self.payload['mean'][1],*local],dtype=float)
        z=(values-self.payload['mean'])/self.payload['scale']
        utility=float(z@self.payload['weights'])
        score=float(1/(1+np.exp(-np.clip(utility,-40,40))))
        local_z=(np.asarray(local)-self.payload['local_mean'])/self.payload['local_scale']
        parts=[dict(key=key,label=PART_LABELS[key],score=float(1/(1+np.exp(-np.clip(value,-40,40))))) for key,value in zip(PARTS,local_z)]
        return dict(capture_quality_index=score,sharpness_parts=parts,
            quality_score_definition='paired preference score; local bars are standardized edge variation')


def active_workflow_decision(captures,*,closed=False,max_retakes=2,retake_cost=.025):
    if isinstance(max_retakes,bool) or not isinstance(max_retakes,int) or not 0<=max_retakes<=3:
        raise ValueError('max_retakes must be an integer from 0 to 3')
    if not captures or len(captures)>max_retakes+1:
        raise ValueError('capture count exceeds the selected budget')
    # Selection remains a simple within-eye baseline; action learning decides what to do next.
    from .capture_quality import select_capture
    best=select_capture(captures)
    current=captures[best].get('active_quality',{})
    remaining=max_retakes+1-len(captures)
    gain=current.get('expected_gain')
    recommend=not closed and remaining>0 and (gain is not None and gain>retake_cost or current.get('recommended_action')=='recenter')
    if not current:
        recommend=not closed and remaining>0 and bool(captures[best]['quality'].get('reasons'))
    result=dict(action='retake' if recommend else 'analyze',best_capture_index=best,
        retakes_remaining=remaining,automatic=True,recommended_action=current.get('recommended_action'),
        expected_gain=gain,retake_cost=retake_cost,selection_rule='same-eye local sharpness, whole-image fallback; optional observations retained',
        result='screen_positive' if captures[best]['disease']['positive'] else 'screen_negative')
    if len(captures)>1:
        first=captures[0].get('active_quality',{}).get('detail_index')
        chosen=captures[best].get('active_quality',{}).get('detail_index')
        result['observed_detail_gain']=chosen-first if first is not None and chosen is not None else None
    return result
