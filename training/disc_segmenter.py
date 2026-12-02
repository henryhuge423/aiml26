"""Optic-disc segmentation; geometry is recovered from the largest component."""
import cv2
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from torchvision.models import efficientnet_b0
from PIL import Image, ImageOps

from .disc_quality import location_from_mask


class DiscSegmenter(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = efficientnet_b0(weights=None).features
        channels = [1280, 112, 40, 24, 16]
        self.projections = nn.ModuleList(nn.Conv2d(c, 32, 1) for c in channels)
        self.decoder = nn.Sequential(nn.Conv2d(160, 64, 3, padding=1), nn.ReLU(),
                                     nn.Conv2d(64, 32, 3, padding=1), nn.ReLU(), nn.Conv2d(32, 1, 1))

    def forward(self, image):
        levels = {}
        x = image
        for i, layer in enumerate(self.encoder):
            x = layer(x)
            if i in (1, 2, 3, 5, 8):
                levels[i] = x
        shape = levels[1].shape[-2:]
        values = [F.interpolate(layer(levels[i]), shape, mode='bilinear', align_corners=False)
                  for layer, i in zip(self.projections, (8, 5, 3, 2, 1))]
        return F.interpolate(self.decoder(torch.cat(values, 1)), image.shape[-2:],
                             mode='bilinear', align_corners=False)


class SegmentedDiscLocator:
    def __init__(self, checkpoint, device='cpu'):
        self.device = torch.device(device)
        payload = torch.load(checkpoint, map_location='cpu', weights_only=True)
        self.model = DiscSegmenter().to(self.device).eval()
        self.model.load_state_dict(payload['model'])
        self.size = payload['image_size']
        self.mean = torch.tensor([.485, .456, .406], device=self.device)[None, :, None, None]
        self.std = torch.tensor([.229, .224, .225], device=self.device)[None, :, None, None]

    def locate_disc(self, rgb):
        height, width = rgb.shape[:2]
        side = max(width, height)
        image = ImageOps.pad(Image.fromarray(rgb), (side, side), color=0).resize(
            (self.size, self.size), Image.Resampling.BILINEAR)
        tensor = torch.from_numpy(np.asarray(image).copy()).permute(2, 0, 1)[None].to(self.device).float()/255
        with torch.inference_mode():
            probability = self.model((tensor-self.mean)/self.std).sigmoid()[0, 0].cpu().numpy()
        mask = (probability >= .5).astype(np.uint8)
        count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
        if count > 1:
            mask = (labels == 1+np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
        square = np.asarray(Image.fromarray(mask*255).resize((side, side), Image.Resampling.NEAREST)) > 0
        left, top = (side-width)//2, (side-height)//2
        location = location_from_mask(square[top:top+height, left:left+width])
        area = mask.mean()
        if location.status == 'ok' and not .001 < area < .12:
            location.status = 'implausible_disc_area'
        return location
