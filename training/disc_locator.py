"""Inference adapter for the frozen epoch-20 center/diameter locator."""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageOps
import torch
from torchvision.models import efficientnet_b0
from .data import sha256
from .disc_quality import DiscLocation, location_from_mask, to_file


class FrozenDiscLocator:
    def __init__(self, checkpoint, expected_sha256, device='cuda'):
        checkpoint=Path(checkpoint)
        if sha256(checkpoint)!=expected_sha256:
            raise ValueError('frozen locator checkpoint hash mismatch')
        payload=torch.load(checkpoint,map_location='cpu',weights_only=True)
        if payload['state']['epoch']!=20:
            raise ValueError('locator requires the fixed epoch-20 checkpoint')
        self.model=efficientnet_b0(weights=None)
        self.model.classifier[1]=torch.nn.Linear(self.model.classifier[1].in_features,3)
        self.model.load_state_dict(payload['model'],strict=True)
        self.device=torch.device(device)
        self.model.to(self.device).eval()
        self.mean=torch.tensor([.485,.456,.406],device=self.device)[:,None,None]
        self.std=torch.tensor([.229,.224,.225],device=self.device)[:,None,None]

    def locate_disc(self, image_rgb):
        image_rgb=np.asarray(image_rgb)
        if image_rgb.ndim!=3 or image_rgb.shape[2]!=3 or image_rgb.dtype!=np.uint8:
            raise ValueError('expected uint8 RGB image')
        height,width=image_rgb.shape[:2]
        empty=np.zeros((height,width),dtype=bool)
        if not (image_rgb.max(axis=2)>8).any():
            return DiscLocation((math.nan,math.nan),math.nan,empty,'empty_field')
        image=Image.fromarray(image_rgb)
        image=ImageOps.pad(image,(max(image.size),)*2,color=0).resize((320,320),Image.Resampling.BILINEAR)
        tensor=torch.from_numpy(np.asarray(image).copy()).permute(2,0,1).to(self.device,dtype=torch.float32)/255
        with torch.inference_mode():
            values=self.model(((tensor-self.mean)/self.std)[None])[0].cpu().numpy()
        if not np.isfinite(values).all() or abs(float(values[2]))>20:
            return DiscLocation((math.nan,math.nan),math.nan,empty,'nonfinite_geometry')
        center,diameter=to_file((float(values[0])*320,float(values[1])*320),math.exp(float(values[2]))*320,width,height)
        if not (0<=center[0]<width and 0<=center[1]<height):
            return DiscLocation(center,diameter,empty,'center_out_of_bounds')
        ys,xs=np.ogrid[:height,:width]
        mask=(xs-center[0])**2+(ys-center[1])**2 <= (diameter/2)**2
        # Report the area-equivalent diameter and centroid of the rasterized
        # predicted circle, in the original photograph's coordinate system.
        return location_from_mask(mask)
