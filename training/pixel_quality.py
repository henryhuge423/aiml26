"""Dense retinal quality supervision from indexed human quality masks."""
import torch
from torch import nn
from .disc_segmenter import DiscSegmenter


class PixelQualityNet(DiscSegmenter):
    def __init__(self):
        super().__init__()
        self.decoder[-1]=nn.Conv2d(32,4,1)


class PixelQualityPredictor:
    def __init__(self,checkpoint,device='cuda'):
        state=torch.load(checkpoint,map_location='cpu',weights_only=True)
        self.device=device
        self.model=PixelQualityNet().to(device).eval()
        self.model.load_state_dict(state['model'])
        self.mean=torch.tensor([.485,.456,.406],device=device)[None,:,None,None]
        self.std=torch.tensor([.229,.224,.225],device=device)[None,:,None,None]

    def probabilities(self,rgb):
        tensor=torch.as_tensor(rgb.copy(),device=self.device).permute(2,0,1)[None].float()/255
        with torch.inference_mode():
            return self.model((tensor-self.mean)/self.std).softmax(1)[0].cpu().numpy()
