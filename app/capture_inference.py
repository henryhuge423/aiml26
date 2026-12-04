"""Shared verification and capture scoring for the app's inference backends."""
from hashlib import file_digest
import json
import math
from pathlib import Path
import threading

import numpy as np
from PIL import Image

from training.capture_quality import assess_capture

ROOT = Path(__file__).resolve().parents[1]


def sigmoid(value):
    x = float(value)
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    ex = math.exp(x)
    return ex / (1.0 + ex)


def build_stage2_meta(z0, width, height, location):
    """Build the exact 5 thumbnail-only metadata features used by BoundedResidualDiscNet."""
    side = float(max(width, height))
    fallback = location.status != "ok"
    diam_320 = float(location.diameter_px * 320.0 / side) if not fallback else 64.0
    return (
        np.array(
            [
                [
                    np.clip(float(z0) / 5.0, -3.0, 3.0),
                    math.log(max(side, 320.0) / 320.0),
                    np.clip(diam_320 / 100.0, 0.0, 3.2),
                    float(fallback),
                    float(side >= 1000.0),
                ]
            ],
            dtype=np.float32,
        ),
        fallback,
    )


class CaptureInference:
    def __init__(self, config_path=None, root=None):
        self.root = Path(root) if root is not None else ROOT
        candidates = (
            self.root / "configs/robust_workbench_20261203/app-models.json",
            self.root / "configs/active_capture_20261201/app-models.json",
            self.root / "configs/capture_20261201/app-models.json",
        )
        if config_path is not None:
            self.config_path = Path(config_path)
        else:
            self.config_path = next((p for p in candidates if p.exists()), candidates[-1])
        self.lock = threading.Lock()
        self.loaded = False

    def artifacts_available(self):
        try:
            config = json.loads(self.config_path.read_text(encoding="utf-8"))
            return all((self.root / item["path"]).is_file() for item in config["artifacts"].values())
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def has_stage2(self):
        try:
            config = getattr(self, "config", None) or json.loads(self.config_path.read_text(encoding="utf-8"))
            artifacts = config.get("artifacts", {})
            return "resglobal" in artifacts and "resdisc" in artifacts
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def load(self):
        if self.loaded:
            return
        config = json.loads(self.config_path.read_text(encoding="utf-8"))
        for item in config["artifacts"].values():
            with (self.root / item["path"]).open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != item["sha256"]:
                    raise ValueError("Application model artifact differs from frozen configuration")
        self.config = config
        self.load_models(config["artifacts"])
        self.loaded = True

    def score_disease(self, image, location):
        """Return structured disease screening output (Stage-2 robust if configured, else B0)."""
        threshold = float(self.config["disease_threshold"])
        if hasattr(self, "score_robust_stage2") and "resglobal" in self.config["artifacts"] and "resdisc" in self.config["artifacts"]:
            z0, zv, fallback = self.score_robust_stage2(image, location)
            alpha_max = float(self.config.get("alpha_max", 2.5))
            thr_z = math.log(threshold / (1.0 - threshold))
            score = sigmoid(zv)
            b0_score = sigmoid(z0)
            return {
                "score": score,
                "b0_score": b0_score,
                "z0": float(z0),
                "zv": float(zv),
                "delta": float(zv - z0),
                "alpha_max": alpha_max,
                "route": "robust_resdisc_2x" if fallback else "robust_resglobal_320",
                "certified_no_flip": abs(float(z0) - thr_z) >= alpha_max,
                "stage2": True,
                "threshold": threshold,
                "positive": score > threshold,
                "calibration": self.config["calibration"],
                "score_is_population_probability": False,
            }
        disease = float(self.score(image, "disease"))
        return {
            "score": disease,
            "stage2": False,
            "threshold": threshold,
            "positive": disease > threshold,
            "calibration": self.config["calibration"],
            "score_is_population_probability": False,
        }

    def analyze(self, rgb):
        with self.lock:
            self.load()
            image = Image.fromarray(rgb)
            whole_quality = self.score(image, "quality")
            location = self.locator.locate_disc(rgb)
            disease = self.score_disease(image, location)
            quality = assess_capture(rgb, location, self.defects, whole_quality)
            quality["quality_profile"] = "automatic capture analysis; optional image observations"
            quality.pop("automatic_quality_pass", None)
            active = self.actions.analyze(rgb, location) if self.actions else {}
            if self.ranker:
                active.update(self.ranker.analyze(rgb, location, whole_quality, quality["whole_sharpness"]))
            return {
                "quality": quality,
                "active_quality": active,
                "disease": disease,
                "models": {key: item["sha256"] for key, item in self.config["artifacts"].items()},
            }
