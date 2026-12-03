"""CPU ONNX inference for the portable demo."""
import numpy as np
from PIL import Image, ImageOps
from onnxruntime import InferenceSession, SessionOptions

from training.active_capture import ActionGainPredictor, PairedCaptureRanker
from training.disc_location import location_from_segmentation
from .capture_inference import ROOT, CaptureInference
from .compact_hist import FrozenDefectClassifier, FrozenHistogram

MEAN = np.array([.485, .456, .406], dtype=np.float32)[:, None, None]
STD = np.array([.229, .224, .225], dtype=np.float32)[:, None, None]


def load_session(path):
    options = SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    return InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def run(session, value):
    return session.run(None, {session.get_inputs()[0].name: value})


def image_tensor(image, size, *, square):
    if square:
        image = ImageOps.pad(image, (max(image.size),) * 2, color=0)
    pixels = np.asarray(image.resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32)
    normalized = (pixels.transpose(2, 0, 1) / np.float32(255) - MEAN) / STD
    return np.ascontiguousarray(normalized[None])


class OnnxDiscLocator:
    def __init__(self, session, size):
        self.session = session
        self.size = size

    def locate_disc(self, rgb):
        height, width = rgb.shape[:2]
        tensor = image_tensor(Image.fromarray(rgb), self.size, square=True)
        probability = run(self.session, tensor)[0][0, 0]
        return location_from_segmentation((probability >= .5).astype(np.uint8), width, height)


class FrozenActionGainPredictor(ActionGainPredictor):
    def __init__(self, path):
        with np.load(path, allow_pickle=False) as archive:
            self.models = [FrozenHistogram(archive, f"head_{index}") for index in range(6)]

    def predict_values(self, features):
        return [model.predict_raw(features).item() for model in self.models]


class Inference(CaptureInference):
    def load_models(self, artifacts):
        models = {name: load_session(ROOT / artifacts[name]["path"]) for name in ("locator", "disease", "quality")}
        self.locator = OnnxDiscLocator(models["locator"], artifacts["locator"]["image_size"])
        self.defects = FrozenDefectClassifier(ROOT / artifacts["defects"]["path"], artifacts["defects"]["classes"])
        self.actions = FrozenActionGainPredictor(ROOT / artifacts["actions"]["path"])
        self.ranker = PairedCaptureRanker(ROOT / artifacts["ranker"]["path"])
        self.models = {name: models[name] for name in ("disease", "quality")}

    def score(self, image, name):
        square = name == "disease"
        tensor = image_tensor(image, 320 if square else 384, square=square)
        return float(run(self.models[name], tensor)[0].item())
