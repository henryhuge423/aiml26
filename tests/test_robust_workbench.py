"""Tests for the integrated robust Stage-2 + 10% specialist triage workbench."""
import io
import json
import math
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from app.server import create_app
from training.triage import DEFAULT_TRIAGE_CUTOFFS, evaluate_specialist_triage


def make_capture(
    *,
    score,
    threshold=0.735071430805966,
    localization="ok",
    reasons=(),
    requirements=None,
    route="robust_resglobal_320",
):
    p = min(max(score, 1e-6), 1.0 - 1e-6)
    zv = math.log(p / (1.0 - p))
    reqs = requirements or dict.fromkeys(
        ["disc_complete", "superior_rim", "inferior_rim", "cup_boundary"], "U"
    )
    return {
        "id": "cap1",
        "action": "first_capture",
        "width": 640,
        "height": 640,
        "quality": {
            "whole_q": 0.7,
            "localization": localization,
            "coverage": 1.0 if localization == "ok" else None,
            "local_sharpness": -4.0 if localization == "ok" else None,
            "whole_sharpness": -4.0,
            "disc_box": [120, 120, 320, 320] if localization == "ok" else None,
            "reasons": list(reasons),
            "guidance": [],
            "requirements": reqs,
        },
        "active_quality": {
            "detail_index": 0.8,
            "capture_quality_index": 0.8,
            "recommended_action": "refocus",
            "expected_gain": 0.005,
            "parts": [],
            "action_gains": {"refocus": 0.005, "exposure": 0.001, "obstruction": 0.0},
        },
        "disease": {
            "score": score,
            "b0_score": score,
            "z0": zv,
            "zv": zv,
            "delta": 0.0,
            "alpha_max": 2.5,
            "route": route,
            "certified_no_flip": abs(zv - math.log(threshold / (1.0 - threshold))) >= 2.5,
            "threshold": threshold,
            "positive": score > threshold,
            "calibration": "2,046-image validation set; frozen tau95 = 0.735",
            "score_is_population_probability": False,
        },
    }


def test_triage_borderline_negative_flags_near_threshold_negatives_and_ungradable():
    pos = evaluate_specialist_triage(make_capture(score=0.92), policy="borderline_negative")
    assert pos["specialist_review"] is False
    assert pos["disposition"] == "refer_clinical_exam"
    assert pos["reason"] == "confident_positive"

    neg_clear = evaluate_specialist_triage(make_capture(score=0.03), policy="borderline_negative")
    assert neg_clear["specialist_review"] is False
    assert neg_clear["disposition"] == "routine_follow_up"
    assert neg_clear["reason"] == "confident_negative"

    neg_border = evaluate_specialist_triage(make_capture(score=0.35), policy="borderline_negative")
    assert neg_border["specialist_review"] is True
    assert neg_border["disposition"] == "specialist_review"
    assert neg_border["reason"] == "borderline_negative"

    ungradable_loc = evaluate_specialist_triage(
        make_capture(score=0.02, localization="empty_mask"),
        policy="borderline_negative",
    )
    assert ungradable_loc["specialist_review"] is True
    assert ungradable_loc["disposition"] == "further_imaging_or_exam"
    assert ungradable_loc["reason"] == "persistently_ungradable"

    ungradable_op = evaluate_specialist_triage(
        make_capture(
            score=0.02,
            requirements={"disc_complete": "Y", "superior_rim": "N", "inferior_rim": "Y", "cup_boundary": "Y"},
        ),
        policy="borderline_negative",
    )
    assert ungradable_op["specialist_review"] is True
    assert ungradable_op["disposition"] == "further_imaging_or_exam"
    assert ungradable_op["reason"] == "persistently_ungradable"


def test_triage_gray_zone_uncertainty_flags_both_sides_of_threshold():
    near_pos = evaluate_specialist_triage(make_capture(score=0.85), policy="gray_zone_uncertainty")
    assert near_pos["specialist_review"] is True
    assert near_pos["disposition"] == "specialist_review"
    assert near_pos["reason"] == "gray_zone_uncertainty"

    near_neg = evaluate_specialist_triage(make_capture(score=0.45), policy="gray_zone_uncertainty")
    assert near_neg["specialist_review"] is True
    assert near_neg["disposition"] == "specialist_review"
    assert near_neg["reason"] == "gray_zone_uncertainty"

    conf_pos = evaluate_specialist_triage(make_capture(score=0.97), policy="gray_zone_uncertainty")
    assert conf_pos["specialist_review"] is False
    assert conf_pos["disposition"] == "refer_clinical_exam"

    conf_neg = evaluate_specialist_triage(make_capture(score=0.05), policy="gray_zone_uncertainty")
    assert conf_neg["specialist_review"] is False
    assert conf_neg["disposition"] == "routine_follow_up"


def test_triage_rejects_unknown_policy():
    with pytest.raises(ValueError):
        evaluate_specialist_triage(make_capture(score=0.5), policy="invalid_policy")


class StubRobustInference:
    def __init__(self, score=0.35, localization="ok"):
        self.score = score
        self.localization = localization

    def analyze(self, rgb):
        cap = make_capture(score=self.score, localization=self.localization)
        return {
            "quality": cap["quality"],
            "active_quality": cap["active_quality"],
            "disease": cap["disease"],
            "models": {"disease": "stub"},
        }


def _png_bytes():
    buf = io.BytesIO()
    Image.fromarray(np.full((128, 128, 3), 120, dtype=np.uint8)).save(buf, "PNG")
    return ("eye.png", buf.getvalue(), "image/png")


def test_api_triage_policy_and_review_packet_export(tmp_path):
    client = TestClient(create_app(tmp_path, StubRobustInference(score=0.35)))
    created = client.post(
        "/api/sessions",
        json={
            "subject": "S-101",
            "eye": "left",
            "device": "Portable-1",
            "operator": "CHW-1",
            "max_retakes": 1,
            "triage_policy": "borderline_negative",
        },
    ).json()
    sid = created["id"]
    assert created["triage_policy"] == "borderline_negative"
    assert client.get(f"/api/sessions/{sid}/review-packet").status_code == 409

    after = client.post(f"/api/sessions/{sid}/captures", files={"image": _png_bytes()}).json()
    triage = after["decision"]["triage"]
    assert triage["policy"] == "borderline_negative"
    assert triage["specialist_review"] is True
    assert triage["disposition"] == "specialist_review"
    assert triage["reason"] == "borderline_negative"

    packet_resp = client.get(f"/api/sessions/{sid}/review-packet")
    assert packet_resp.status_code == 200
    packet = packet_resp.json()
    assert packet["schema"] == "eye-sentinel-review-packet-v1"
    assert packet["session"]["subject"] == "S-101"
    assert packet["triage"]["specialist_review"] is True
    assert packet["selected_capture"]["disease"]["route"] == "robust_resglobal_320"
    assert packet["selected_capture"]["image_file"].endswith(".png")
    assert len(packet["capture_history"]) == 1


def _synthetic_fundus(size=640):
    yy, xx = np.mgrid[:size, :size]
    dist = np.hypot(xx - 318, yy - 317)
    falloff = np.maximum(0, 1 - (dist / 330) ** 2)
    disc = np.exp(-((xx - 433) ** 2 + (yy - 303) ** 2) / (2 * 32 ** 2))
    ch = np.stack(
        [
            105 + 92 * falloff + 99 * disc,
            32 + 53 * falloff + 126 * disc,
            20 + 29 * falloff + 66 * disc,
        ],
        axis=-1,
    )
    arr = np.uint8(np.clip(ch, 0, 255))
    arr[dist >= 302] = (13, 12, 12)
    return arr


def test_robust_workbench_pytorch_inference_and_field_routing():
    from app.inference import Inference as TorchInference

    cfg = Path("configs/robust_workbench_20261203/app-models.json")
    assert cfg.is_file()
    torch_engine = TorchInference(cfg)
    if not torch_engine.artifacts_available():
        pytest.skip("Local frozen PyTorch checkpoints not present in this checkout")

    fundus = _synthetic_fundus()
    blank = np.full((320, 320, 3), 20, dtype=np.uint8)

    r_fundus = torch_engine.analyze(fundus)
    r_blank = torch_engine.analyze(blank)

    d = r_fundus["disease"]
    assert d["stage2"] is True
    assert d["threshold"] == pytest.approx(0.735071430805966, rel=1e-6)
    assert d["alpha_max"] == pytest.approx(2.5)
    assert abs(d["delta"]) < 2.5
    assert d["route"] in ("robust_resglobal_320", "robust_resdisc_2x")
    assert r_blank["disease"]["route"] == "robust_resdisc_2x"


def test_robust_workbench_onnx_matches_pytorch_within_tolerance(tmp_path):
    pytest.importorskip("onnx")
    pytest.importorskip("onnxruntime")
    from app.inference import Inference as TorchInference
    from app.compact_inference import Inference as OnnxInference
    from tools.export_demo_inference import export_inference_weights

    cfg = Path("configs/robust_workbench_20261203/app-models.json")
    torch_engine = TorchInference(cfg)
    if not torch_engine.artifacts_available():
        pytest.skip("Local frozen PyTorch checkpoints not present in this checkout")
    fundus = _synthetic_fundus()
    blank = np.full((320, 320, 3), 20, dtype=np.uint8)

    r_fundus = torch_engine.analyze(fundus)
    r_blank = torch_engine.analyze(blank)

    exported_cfg = export_inference_weights(tmp_path, cfg)
    cfg_out = tmp_path / "app-models.json"
    cfg_out.write_text(json.dumps(exported_cfg, indent=2), encoding="utf-8")

    onnx_engine = OnnxInference(cfg_out, root=tmp_path)
    o_fundus = onnx_engine.analyze(fundus)
    o_blank = onnx_engine.analyze(blank)

    assert abs(o_fundus["disease"]["score"] - r_fundus["disease"]["score"]) < 1e-4
    assert abs(o_fundus["disease"]["b0_score"] - r_fundus["disease"]["b0_score"]) < 1e-4
    assert o_fundus["disease"]["route"] == r_fundus["disease"]["route"]
    assert abs(o_blank["disease"]["score"] - r_blank["disease"]["score"]) < 1e-4
    assert o_blank["disease"]["route"] == r_blank["disease"]["route"]
