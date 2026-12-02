"""Observable capture defects and operator-confirmed optic-disc readability."""
import math
import cv2
import numpy as np
from PIL import Image, ImageOps
from .disc_regions import foreground, square, inside, statistics

FEATURE_NAMES = ['mean_green','green_std','log_sharpness','dark_fraction','clipped_fraction','edge_mean','center_dark_fraction']
GUIDANCE = {
    'localization': ('视盘位置无法确认', '调整拍摄位置，让视盘和周围盘缘进入画面；确认眼别后再拍。'),
    'coverage': ('视盘附近画面不完整', '调整取景，保留完整视盘及周围约一个盘径的眼底；不要只放大视杯。'),
    'defocus': ('视盘细节偏模糊', '重新对焦到视盘边缘，固定头位和相机，待画面稳定后拍摄。'),
    'dark': ('视盘区域偏暗', '检查照明与相机对准位置，适当增加曝光，再确认盘缘是否可见。'),
    'bright': ('视盘区域高亮细节丢失', '适当降低曝光并调整相机角度，避免反光覆盖视盘。'),
    'obstruction': ('局部信息可能被遮挡', '请受检者睁眼并稳定注视，检查镜头和取景后重新拍摄。'),
    'unreadable': ('盘缘或视杯边界仍不能判断', '核对对焦、曝光和取景；若重拍后仍看不清，提交人工评估。')
}


def crop_features(crop):
    green = crop[...,1].astype(np.float32)/255
    lap = cv2.Laplacian(green,cv2.CV_32F)
    center = green[32:96,32:96]
    return [float(green.mean()),float(green.std()),math.log(max(float(lap.var()),1e-12)),
            float((green<.03).mean()),float((crop.max(2)>=250).mean()),
            float(np.abs(lap).mean()),float((center<.03).mean())]


def assess_capture(rgb, location, classifier=None, whole_q=None):
    height,width = rgb.shape[:2]
    whole = ImageOps.pad(Image.fromarray(rgb),(max(width,height),)*2,color=0).resize((320,320),Image.Resampling.BILINEAR)
    whole_sharpness = statistics(np.asarray(whole))['log_laplacian_variance']
    result = dict(whole_q=whole_q,localization=location.status,coverage=None,local_sharpness=None,
                  whole_sharpness=float(whole_sharpness) if np.isfinite(whole_sharpness) else None,
                  defect_scores={},requirements={'disc_complete':'U','superior_rim':'U','inferior_rim':'U','cup_boundary':'U'},
                  automatic_quality_pass=False,quality_profile='engineering prototype; operator readability required')
    reasons = []
    if location.status!='ok':
        reasons.append('localization')
        result['disc_box'] = None
    else:
        box = square(location.center_xy,round(2*location.diameter_px))
        result['disc_box'] = list(box)
        if not inside(box,width,height):
            reasons.append('coverage')
        else:
            x1,y1,x2,y2 = box
            active = foreground(rgb)
            result['coverage'] = float(active[y1:y2,x1:x2].mean())
            crop = np.asarray(Image.fromarray(rgb[y1:y2,x1:x2]).resize((128,128),Image.Resampling.BILINEAR))
            features = crop_features(crop)
            result['local_sharpness'] = features[2]
            result['local_metrics'] = dict(zip(FEATURE_NAMES,features))
            if result['coverage']<.9:
                reasons.append('coverage')
            if classifier is not None:
                probabilities = classifier.predict_proba([features])[0]
                result['defect_scores'] = dict(zip(classifier.classes_,map(float,probabilities)))
                # These are injected-defect model scores, not causal probabilities.
                reasons.extend(label for label,p in result['defect_scores'].items() if label!='original' and p>=.65)
            if features[0]<.08 and 'dark' not in reasons:
                reasons.append('dark')
            if features[4]>.2 and 'bright' not in reasons:
                reasons.append('bright')
    result['reasons'] = reasons
    result['guidance'] = [dict(code=key,title=GUIDANCE[key][0],advice=GUIDANCE[key][1]) for key in reasons]
    return result


def readability_status(requirements):
    keys = ('disc_complete','superior_rim','inferior_rim','cup_boundary')
    if set(requirements)!=set(keys) or any(requirements[k] not in ('Y','N','U') for k in keys):
        raise ValueError('four readability items must be Y, N or U')
    return all(requirements[k]=='Y' for k in keys)


def select_capture(captures):
    """Prefer confirmed readability; use paired local sharpness or whole fallback."""
    if not captures:
        raise ValueError('at least one capture is required')
    local_available = all(c['quality']['localization']=='ok' and
        c['quality'].get('coverage') is not None and c['quality']['coverage']>=.9 and
        c['quality'].get('local_sharpness') is not None for c in captures)
    def rank(capture):
        quality = capture['quality']
        readable = readability_status(quality['requirements'])
        sharp = quality.get('local_sharpness' if local_available else 'whole_sharpness')
        return readable,sharp if sharp is not None else -math.inf
    return max(range(len(captures)),key=lambda i:rank(captures[i]))


def workflow_decision(captures, *, closed=False):
    if not 1<=len(captures)<=2:
        raise ValueError('a session allows a first capture and one retake')
    best = select_capture(captures)
    quality = captures[best]['quality']
    readable = readability_status(quality['requirements'])
    if readable:
        action = 'analyze'
    elif len(captures)==1 and not closed:
        action = 'retake' if quality['reasons'] or 'N' in quality['requirements'].values() else 'assess'
    else:
        action = 'refer'
    return dict(action=action,best_capture_index=best,retakes_remaining=max(0,2-len(captures)),
                readable=readable,selection_rule='operator readability, paired local sharpness when both regions reliable, otherwise whole sharpness; earliest on ties')
