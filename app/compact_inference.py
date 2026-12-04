"""CPU ONNX inference for the portable demo (supports both Stage-1 and Robust Stage-2)."""
import numpy as np
from PIL import Image, ImageOps
from onnxruntime import InferenceSession, SessionOptions

from training.active_capture import ActionGainPredictor, PairedCaptureRanker
from training.disc_location import location_from_segmentation
from .capture_inference import CaptureInference, build_stage2_meta
from .compact_hist import FrozenDefectClassifier, FrozenHistogram

MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)[:, None, None]
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)[:, None, None]


def load_session(path):
    options = SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    return InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def run(session, value):
    return session.run(None, {session.get_inputs()[0].name: value})


def image_tensor(image, size, *, square):
    if square:
        image = ImageOps.pad(image.convert("RGB"), (max(image.size),) * 2, color=0)
    pixels = np.asarray(image.resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32)
    normalized = (pixels.transpose(2, 0, 1) / np.float32(255.0) - MEAN) / STD
    return np.ascontiguousarray(normalized[None])


class OnnxDiscLocator:
    def __init__(self, session, size):
        self.session = session
        self.size = size

    def locate_disc(self, rgb):
        height, width = rgb.shape[:2]
        tensor = image_tensor(Image.fromarray(rgb), self.size, square=True)
        probability = run(self.session, tensor)[0][0, 0]
        return location_from_segmentation((probability >= 0.5).astype(np.uint8), width, height)


class FrozenActionGainPredictor(ActionGainPredictor):
    def __init__(self, path):
        with np.load(path, allow_pickle=False) as archive:
            self.models = [FrozenHistogram(archive, f"head_{index}") for index in range(6)]

    def predict_values(self, features):
        return [model.predict_raw(features).item() for model in self.models]


class Inference(CaptureInference):
    def load_models(self, artifacts):
        models = {name: load_session(self.root / artifacts[name]["path"]) for name in ("locator", "disease", "quality")}
        self.locator = OnnxDiscLocator(models["locator"], artifacts["locator"]["image_size"])
        self.defects = FrozenDefectClassifier(self.root / artifacts["defects"]["path"], artifacts["defects"]["classes"])
        self.actions = FrozenActionGainPredictor(self.root / artifacts["actions"]["path"])
        self.ranker = PairedCaptureRanker(self.root / artifacts["ranker"]["path"])
        self.models = {name: models[name] for name in ("disease", "quality")}
        self.stage2_paths = {
            name: self.root / artifacts[name]["path"]
            for name in ("resglobal", "resdisc")
            if name in artifacts
        }
        self.stage2_sessions = {}

    def _stage2_session(self, name):
        if name not in self.stage2_sessions:
            self.stage2_sessions[name] = load_session(self.stage2_paths[name])
        return self.stage2_sessions[name]

    def score(self, image, name):
        square = name == "disease"
        tensor = image_tensor(image, 320 if square else 384, square=square)
        return float(run(self.models[name], tensor)[0].item())

    def score_robust_stage2(self, image, location):
        tensor = image_tensor(image, 320, square=True)
        outputs = run(self.models["disease"], tensor)
        z0 = np.asarray(outputs[0], dtype=np.float32).reshape(1)
        hg = np.asarray(outputs[1], dtype=np.float32)
        z0_val = float(z0.item())
        meta, fallback = build_stage2_meta(z0_val, image.width, image.height, location)
        session = self._stage2_session("resdisc" if fallback else "resglobal")
        inputs = {
            "retinal_image": tensor,
            "z0": z0,
            "h_g": hg,
            "meta": meta,
        }
        zv = float(session.run(None, inputs)[0].item())
        return z0_val, zv, fallback
