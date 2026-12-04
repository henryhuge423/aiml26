"""Run the frozen PyTorch checkpoints in the research workspace."""
import joblib
import numpy as np
import torch
from PIL import Image, ImageOps
from torchvision.models import efficientnet_b0
from torchvision import transforms as T

from training.active_capture import ActionGainPredictor, PairedCaptureRanker
from training.certifiable_resdisc import BoundedResidualDiscNet
from training.disc_segmenter import SegmentedDiscLocator
from .capture_inference import CaptureInference, build_stage2_meta

MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]


def _square_320_tensor(image):
    side = max(image.size)
    thumb = ImageOps.pad(image.convert("RGB"), (side, side), color=0).resize(
        (320, 320), Image.Resampling.BILINEAR
    )
    pixels = np.asarray(thumb, dtype=np.float32) / np.float32(255.0)
    mean = np.asarray(MEAN, dtype=np.float32)
    std = np.asarray(STD, dtype=np.float32)
    norm = ((pixels - mean) / std).transpose(2, 0, 1)
    return torch.from_numpy(np.ascontiguousarray(norm[None]))


class Inference(CaptureInference):
    def __init__(self, config_path=None, device="cpu", root=None):
        super().__init__(config_path, root=root)
        torch.set_num_threads(4)
        self.device = device

    def load_models(self, artifacts):
        self.locator = SegmentedDiscLocator(self.root / artifacts["locator"]["path"], self.device)
        self.defects = joblib.load(self.root / artifacts["defects"]["path"])
        self.actions = ActionGainPredictor(self.root / artifacts["actions"]["path"]) if "actions" in artifacts else None
        self.ranker = PairedCaptureRanker(self.root / artifacts["ranker"]["path"]) if "ranker" in artifacts else None
        self.models = {}
        for name in ("disease", "quality"):
            payload = torch.load(self.root / artifacts[name]["path"], map_location="cpu", weights_only=False)
            model = efficientnet_b0(weights=None)
            model.classifier[1] = torch.nn.Linear(model.classifier[1].in_features, 1)
            model.load_state_dict(payload["model"])
            self.models[name] = model.to(self.device).eval()

        self.disease_encoder = torch.nn.Sequential(
            self.models["disease"].features, self.models["disease"].avgpool
        ).eval()

        self.stage2_models = {}
        for name in ("resglobal", "resdisc"):
            if name in artifacts:
                payload = torch.load(self.root / artifacts[name]["path"], map_location="cpu", weights_only=False)
                net = BoundedResidualDiscNet(
                    global_dim=1280,
                    meta_dim=5,
                    alpha_max=float(payload.get("alpha_max", self.config.get("alpha_max", 2.5))),
                    dropout=0.2,
                )
                net.load_state_dict(payload["model"], strict=True)
                self.stage2_models[name] = net.to(self.device).eval()

    def score(self, image, name):
        if name == "disease":
            x = _square_320_tensor(image).to(self.device)
            with torch.inference_mode():
                score = self.models[name](x).reshape(())
            return float(score.sigmoid())
        transform = T.Compose([T.Resize((384, 384)), T.ToTensor(), T.Normalize(MEAN, STD)])
        with torch.inference_mode():
            score = self.models[name](transform(image)[None].to(self.device)).reshape(())
        return float(score)

    def score_robust_stage2(self, image, location):
        x = _square_320_tensor(image).to(self.device)
        with torch.inference_mode():
            hg = self.disease_encoder(x).flatten(1)
            z0 = self.models["disease"].classifier[1](hg).reshape(1)
            z0_val = float(z0.item())
            meta_np, fallback = build_stage2_meta(z0_val, image.width, image.height, location)
            meta = torch.from_numpy(meta_np).to(self.device)
            net = self.stage2_models["resdisc" if fallback else "resglobal"]
            zv = net(x, z0, hg, meta).reshape(())
            return z0_val, float(zv.item()), fallback
