"""Author-code fundus degradations with reproducible partial acquisition changes."""
import importlib.util
import hashlib
from pathlib import Path
import random
import sys
import types
import cv2
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
COFE=ROOT/'models/degradation_sources_20261113/Fundus-correction-cofe-Net-5366d53808bc/degradation_code'
ARC=ROOT/'models/degradation_sources_20261113/ArcNet-Medical-Image-Enhancement-20821fb1116b/data/get_low_quality/cataract_simulation.py'
ACTIONS=('refocus','illumination','reflection')


class CompatibleRandom:
    def __init__(self,seed):self.rng=random.Random(seed)
    def randint(self,a,b):return self.rng.randint(int(a),int(b))
    def random(self):return self.rng.random()
    def uniform(self,a,b):return self.rng.uniform(a,b)
    def choice(self,items):return self.rng.choice(items)


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value


class FundusAcquisitionSimulator:
    def __init__(self):
        previous=sys.modules.get('utils_de')
        sys.modules['utils_de']=module(COFE/'utils_de.py','_publication_cofe_utils')
        try:self.cofe=module(COFE/'degrad_de.py','_publication_cofe')
        finally:
            if previous is None:sys.modules.pop('utils_de',None)
            else:sys.modules['utils_de']=previous
        self.arc=module(ARC,'_publication_arcnet')
        self.last_seed=None;self.component_cache={}

    @staticmethod
    def parameters(seed):
        rng=np.random.default_rng(seed)
        scenario=int(rng.integers(1,8))
        active=np.asarray([(scenario & (1<<a))>0 for a in range(3)])
        # Each attempted action has an unobserved failure outcome or reduces severity.
        remaining=np.where(rng.random(3)<.2,1.,rng.uniform(.25,.5,3))
        return dict(seed=int(seed),scenario=scenario,active=active.tolist(),remaining=remaining.tolist())

    def cataract(self,rgb,seed):
        class CVProxy:
            def imread(self,_,mode):return rgb[...,::-1].copy()
            def __getattr__(self,name):return getattr(cv2,name)
        self.arc.cv2=CVProxy();self.arc.random=CompatibleRandom(seed)
        self.arc.IMG_SIZE=(rgb.shape[1],rgb.shape[0])
        mask=(rgb.max(2)>8).astype(np.uint8)[None]
        if not mask.any():return rgb.copy()
        changed,_=self.arc.cataract_simulation('in-memory',mask,rgb.shape[0])
        return np.asarray(changed).clip(0,255).astype(np.uint8)[...,::-1].copy()

    def states(self,reference,parameters,domain):
        seed=parameters['seed'];h,w=reference.shape[:2]
        identity=(seed,hashlib.blake2b(reference.tobytes()).digest())
        if identity!=self.last_seed:self.component_cache={};self.last_seed=identity
        base=self.cataract(reference,seed+80000) if domain=='arcnet_partial' else reference
        field=reference.max(2)>8
        all_states=[];finished={}
        base_float=base.astype(np.float32).transpose(2,0,1)/255
        effective=sum((1<<a) for a in range(3) if parameters['active'][a] and (domain=='cofe_ideal' or parameters['remaining'][a]!=1))
        for state in range(8):
            canonical=state&effective
            if canonical in finished:all_states.append(finished[canonical]);continue
            value=base_float
            previous_strengths={}
            # Match author order: illumination, spots, blur. Independent component seeds
            # retain identical random parameters as other actions are corrected.
            for action in [1,2,0]:
                if not parameters['active'][action]:continue
                strength=1.
                if state & (1<<action):strength=0. if domain=='cofe_ideal' else parameters['remaining'][action]
                if strength==0:continue
                component_identity=(action,domain=='arcnet_partial',previous_strengths.get(1,0) if action!=1 else 0,
                    previous_strengths.get(2,0) if action==0 else 0)
                previous_strengths[action]=strength
                if component_identity not in self.component_cache:
                    self.cofe.random=CompatibleRandom(seed+1000*(action+1))
                    if action==1:
                        image=Image.fromarray(np.rint(value.transpose(1,2,0)*255).clip(0,255).astype(np.uint8))
                        changed,_=self.cofe.DE_ILLUMINATION(image,field.astype(np.uint8),h,w)
                    elif action==2:changed,_=self.cofe.DE_SPOT(value,h,w)
                    else:changed,_=self.cofe.DE_BLUR(value,h,w)
                    self.component_cache[component_identity]=changed
                changed=self.component_cache[component_identity]
                value=(1-strength)*value+strength*changed
            result=np.rint(value.transpose(1,2,0)*255).clip(0,255).astype(np.uint8)
            result[~field]=reference[~field]
            finished[canonical]=result
            all_states.append(result)
        return np.stack(all_states)
