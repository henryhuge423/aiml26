"""Real checkpoint inference with explicit preprocessing and calibration provenance."""
import json
from pathlib import Path
import threading
import joblib
import numpy as np
import torch
from PIL import Image, ImageOps
from torchvision.models import efficientnet_b0
from torchvision import transforms as T
from training.data import sha256
from training.disc_segmenter import SegmentedDiscLocator
from training.capture_quality import assess_capture
from training.active_capture import ActionGainPredictor,PairedCaptureRanker

ROOT = Path(__file__).resolve().parents[1]


class Inference:
    def __init__(self, config_path=None, device='cpu'):
        torch.set_num_threads(4)
        latest=ROOT/'configs/active_capture_20261201/app-models.json'
        self.config_path = Path(config_path or (latest if latest.exists() else ROOT/'configs/capture_20261201/app-models.json'))
        self.device = device
        self.lock = threading.Lock()
        self.loaded = False

    def load(self):
        if self.loaded:
            return
        config = json.loads(self.config_path.read_text(encoding='utf-8'))
        for item in config['artifacts'].values():
            if sha256(ROOT/item['path'])!=item['sha256']:
                raise ValueError('Application model artifact differs from frozen configuration')
        self.config = config
        self.locator = SegmentedDiscLocator(ROOT/config['artifacts']['locator']['path'],self.device)
        self.defects = joblib.load(ROOT/config['artifacts']['defects']['path'])
        self.actions = ActionGainPredictor(ROOT/config['artifacts']['actions']['path']) if 'actions' in config['artifacts'] else None
        self.ranker = PairedCaptureRanker(ROOT/config['artifacts']['ranker']['path']) if 'ranker' in config['artifacts'] else None
        self.models = {}
        for name in ('disease','quality'):
            payload = torch.load(ROOT/config['artifacts'][name]['path'],map_location='cpu',weights_only=True)
            model = efficientnet_b0(weights=None)
            model.classifier[1] = torch.nn.Linear(model.classifier[1].in_features,1)
            model.load_state_dict(payload['model'])
            self.models[name] = model.to(self.device).eval()
        self.loaded = True

    def score(self,image,name):
        if name=='disease':
            image = ImageOps.pad(image,(max(image.size),)*2,color=0)
        size = 320 if name=='disease' else 384
        transform = T.Compose([T.Resize((size,size)),T.ToTensor(),T.Normalize([.485,.456,.406],[.229,.224,.225])])
        with torch.inference_mode():
            score = self.models[name](transform(image)[None].to(self.device)).reshape(())
            return float(score.sigmoid() if name=='disease' else score)

    def analyze(self,rgb):
        with self.lock:
            self.load()
            image = Image.fromarray(rgb)
            q = self.score(image,'quality')
            p = self.score(image,'disease')
            location = self.locator.locate_disc(rgb)
            quality = assess_capture(rgb,location,self.defects,q)
            quality['quality_profile']='automatic capture analysis; optional image observations'
            quality.pop('automatic_quality_pass',None)
            threshold = self.config['disease_threshold']
            active=self.actions.analyze(rgb,location) if self.actions else {}
            if self.ranker:
                active.update(self.ranker.analyze(rgb,location,q,quality['whole_sharpness']))
            return dict(quality=quality,active_quality=active,disease=dict(score=p,threshold=threshold,positive=p>threshold,
                calibration=self.config['calibration'],score_is_population_probability=False),
                models={key:item['sha256'] for key,item in self.config['artifacts'].items()})
