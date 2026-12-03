"""Run the frozen PyTorch checkpoints in the research workspace."""
import joblib
import torch
from PIL import ImageOps
from torchvision.models import efficientnet_b0
from torchvision import transforms as T

from training.disc_segmenter import SegmentedDiscLocator
from training.active_capture import ActionGainPredictor, PairedCaptureRanker
from .capture_inference import ROOT, CaptureInference


class Inference(CaptureInference):
    def __init__(self, config_path=None, device="cpu"):
        super().__init__(config_path)
        torch.set_num_threads(4)
        self.device = device

    def load_models(self, artifacts):
        self.locator = SegmentedDiscLocator(ROOT / artifacts["locator"]["path"], self.device)
        self.defects = joblib.load(ROOT / artifacts["defects"]["path"])
        self.actions = ActionGainPredictor(ROOT / artifacts["actions"]["path"]) if "actions" in artifacts else None
        self.ranker = PairedCaptureRanker(ROOT / artifacts["ranker"]["path"]) if "ranker" in artifacts else None
        self.models = {}
        for name in ("disease", "quality"):
            payload = torch.load(ROOT / artifacts[name]["path"], map_location="cpu", weights_only=True)
            model = efficientnet_b0(weights=None)
            model.classifier[1] = torch.nn.Linear(model.classifier[1].in_features, 1)
            model.load_state_dict(payload["model"])
            self.models[name] = model.to(self.device).eval()

    def score(self, image, name):
        if name == "disease":
            image = ImageOps.pad(image, (max(image.size),) * 2, color=0)
        size = 320 if name == "disease" else 384
        transform = T.Compose([T.Resize((size, size)), T.ToTensor(), T.Normalize([.485, .456, .406], [.229, .224, .225])])
        with torch.inference_mode():
            score = self.models[name](transform(image)[None].to(self.device)).reshape(())
        return float(score.sigmoid() if name == "disease" else score)
