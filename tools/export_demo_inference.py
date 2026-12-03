"""Translate the frozen workbench models into dependency-light inference files."""
import json
import sys

import numpy as np
import torch

from package_model_release import ROOT, file_hash

sys.path.insert(0, str(ROOT))
from app.inference import Inference

NODE_FIELDS = [
    ("value", "<f8"),
    ("threshold", "<f8"),
    ("feature", "<i4"),
    ("left_offset", "<i4"),
    ("right_offset", "<i4"),
    ("missing_left", "u1"),
    ("is_leaf", "u1"),
]


def histogram_arrays(model, name):
    blocks = []
    roots = []
    offset = 0
    for group in model._predictors:
        for estimator in group:
            source = estimator.nodes
            if source["is_categorical"].any():
                raise ValueError("The portable predictor supports numerical splits only.")
            nodes = np.zeros(len(source), dtype=NODE_FIELDS)
            position = np.arange(len(source), dtype=np.int32)
            nodes["value"] = source["value"]
            nodes["threshold"] = source["num_threshold"]
            nodes["feature"] = source["feature_idx"]
            nodes["left_offset"] = source["left"] - position
            nodes["right_offset"] = source["right"] - position
            nodes["missing_left"] = source["missing_go_to_left"]
            nodes["is_leaf"] = source["is_leaf"]
            roots.append(offset)
            blocks.append(nodes)
            offset += len(nodes)
    return {
        f"{name}_nodes": np.concatenate(blocks),
        f"{name}_roots": np.asarray(roots, dtype=np.int32),
        f"{name}_baseline": model._baseline_prediction.ravel(),
    }


def export_onnx(model, size, output):
    sample = torch.zeros(1, 3, size, size, dtype=torch.float32)
    with torch.inference_mode():
        torch.onnx.export(
            model.eval(), sample, str(output), opset_version=17,
            input_names=["retinal_image"], output_names=["prediction"], dynamo=False,
        )


def export_inference_weights(directory, config_path):
    model = Inference(config_path)
    model.load()
    weights = directory / "weights"
    weights.mkdir()
    neural = {
        "locator": (torch.nn.Sequential(model.locator.model, torch.nn.Sigmoid()), model.locator.size),
        "disease": (torch.nn.Sequential(model.models["disease"], torch.nn.Sigmoid()), 320),
        "quality": (model.models["quality"], 384),
    }
    for name, (network, size) in neural.items():
        export_onnx(network, size, weights / f"{name}.onnx")

    np.savez_compressed(weights / "defects.npz", **histogram_arrays(model.defects, "defects"))
    if model.defects.classes_.size <= 2 or model.actions is None or len(model.actions.models) != 6:
        raise ValueError("The frozen demo requires the multiclass defect model and six action heads.")
    heads = {}
    for index, estimator in enumerate(model.actions.models):
        heads.update(histogram_arrays(estimator, f"head_{index}"))
    np.savez_compressed(weights / "actions.npz", **heads)
    ranker = {key: np.asarray(model.ranker.payload[key]).tolist()
              for key in ("mean", "scale", "weights", "local_mean", "local_scale")}
    (weights / "ranker.json").write_text(json.dumps(ranker, indent=2) + "\n", encoding="utf-8")

    config = model.config.copy()
    metadata = {}
    for path in sorted(weights.iterdir()):
        artifact = {
            "path": path.relative_to(directory).as_posix(),
            "sha256": file_hash(path),
            "source_sha256": config["artifacts"][path.stem]["sha256"],
        }
        metadata[path.stem] = artifact
    metadata["locator"]["image_size"] = model.locator.size
    metadata["defects"]["classes"] = model.defects.classes_.tolist()
    config["artifacts"] = metadata
    return config
