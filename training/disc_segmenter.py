"""Optic-disc segmentation; geometry is recovered from the largest component."""
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from torchvision.models import efficientnet_b0
from PIL import Image, ImageOps

from .disc_location import location_from_segmentation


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
        return location_from_segmentation((probability >= .5).astype(np.uint8), width, height)
