"""Shared verification and capture scoring for the app's inference backends."""
from hashlib import file_digest
import json
from pathlib import Path
import threading

from PIL import Image

from training.capture_quality import assess_capture

ROOT = Path(__file__).resolve().parents[1]


class CaptureInference:
    def __init__(self, config_path=None):
        latest = ROOT / "configs/active_capture_20261201/app-models.json"
        fallback = ROOT / "configs/capture_20261201/app-models.json"
        self.config_path = Path(config_path or (latest if latest.exists() else fallback))
        self.lock = threading.Lock()
        self.loaded = False

    def artifacts_available(self):
        try:
            config = json.loads(self.config_path.read_text(encoding="utf-8"))
            return all((ROOT / item["path"]).is_file() for item in config["artifacts"].values())
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def load(self):
        if self.loaded:
            return
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        for item in config["artifacts"].values():
            with (ROOT / item["path"]).open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != item["sha256"]:
                    raise ValueError("Application model artifact differs from frozen configuration")
        self.config = config
        self.load_models(config["artifacts"])
        self.loaded = True

    def analyze(self, rgb):
        with self.lock:
            self.load()
            image = Image.fromarray(rgb)
            whole_quality = self.score(image, "quality")
            disease = self.score(image, "disease")
            location = self.locator.locate_disc(rgb)
            quality = assess_capture(rgb, location, self.defects, whole_quality)
            quality["quality_profile"] = "automatic capture analysis; optional image observations"
            quality.pop("automatic_quality_pass", None)
            threshold = self.config["disease_threshold"]
            active = self.actions.analyze(rgb, location) if self.actions else {}
            if self.ranker:
                active.update(self.ranker.analyze(rgb, location, whole_quality, quality["whole_sharpness"]))
            return {
                "quality": quality,
                "active_quality": active,
                "disease": {
                    "score": disease,
                    "threshold": threshold,
                    "positive": disease > threshold,
                    "calibration": self.config["calibration"],
                    "score_is_population_probability": False,
                },
                "models": {key: item["sha256"] for key, item in self.config["artifacts"].items()},
            }
