"""Single-eye 10% specialist review triage and local review-packet export.

Cutoffs were calibrated strictly on the 2,046-image validation split (zero overlap with
evaluation cohorts) using the Robust Field-Adaptive Stage-2 model at frozen tau95 = 0.735071.
"""
import math

TRIAGE_POLICIES = ("borderline_negative", "gray_zone_uncertainty")

# Frozen from 2,046-image validation cohort (10.02% validation queue rate for each policy).
DEFAULT_TRIAGE_CUTOFFS = {
    "tau95": 0.735071430805966,
    "tau95_logit": 1.0205067844058415,
    "borderline_negative": {
        "min_logit": -2.308594,
        "min_prob": 0.090414,
        "max_logit": 1.0205067844058415,
        "max_prob": 0.735071430805966,
    },
    "gray_zone_uncertainty": {
        "max_abs_logit_distance": 1.600586,
        "min_prob": 0.358914,
        "max_prob": 0.932207,
    },
}


def _logit(prob):
    p = min(max(float(prob), 1e-6), 1.0 - 1e-6)
    return math.log(p / (1.0 - p))


def is_ungradable(capture):
    """Return True if the capture cannot be reliably graded (never clear as negative)."""
    quality = capture.get("quality") or {}
    if quality.get("localization") != "ok":
        return True
    requirements = quality.get("requirements") or {}
    if any(value == "N" for value in requirements.values()):
        return True
    return False


def evaluate_specialist_triage(capture, *, policy="borderline_negative", cutoffs=None):
    """Classify one selected eye into specialist review vs. local auto-disposition."""
    if policy not in TRIAGE_POLICIES:
        raise ValueError(f"Unsupported triage policy: {policy}")
    cfg = cutoffs or DEFAULT_TRIAGE_CUTOFFS
    disease = capture["disease"]
    score = float(disease["score"])
    threshold = float(disease["threshold"])
    zv = float(disease["zv"]) if disease.get("zv") is not None else _logit(score)
    thr_z = _logit(threshold)
    positive = score > threshold

    if is_ungradable(capture):
        return {
            "policy": policy,
            "specialist_review": True,
            "disposition": "further_imaging_or_exam",
            "reason": "persistently_ungradable",
            "review_packet_ready": True,
            "logit_margin": round(zv - thr_z, 4),
            "target_queue_rate": 0.10,
        }

    if policy == "borderline_negative":
        min_logit = float(cfg["borderline_negative"]["min_logit"])
        if positive:
            review, disposition, reason = False, "refer_clinical_exam", "confident_positive"
        elif zv >= min_logit:
            review, disposition, reason = True, "specialist_review", "borderline_negative"
        else:
            review, disposition, reason = False, "routine_follow_up", "confident_negative"
    else:
        max_dist = float(cfg["gray_zone_uncertainty"]["max_abs_logit_distance"])
        if abs(zv - thr_z) <= max_dist:
            review, disposition, reason = True, "specialist_review", "gray_zone_uncertainty"
        elif positive:
            review, disposition, reason = False, "refer_clinical_exam", "confident_positive"
        else:
            review, disposition, reason = False, "routine_follow_up", "confident_negative"

    return {
        "policy": policy,
        "specialist_review": review,
        "disposition": disposition,
        "reason": reason,
        "review_packet_ready": True,
        "logit_margin": round(zv - thr_z, 4),
        "target_queue_rate": 0.10,
    }


def build_review_packet(record):
    """Build a self-contained local JSON packet for offline archival or later upload."""
    captures = record.get("captures") or []
    if not captures:
        raise ValueError("Cannot build a review packet without captures")
    decision = record["decision"]
    best_index = int(decision["best_capture_index"])
    selected = captures[best_index]
    triage = decision.get("triage") or evaluate_specialist_triage(
        selected, policy=record.get("triage_policy", "borderline_negative")
    )
    return {
        "schema": "eye-sentinel-review-packet-v1",
        "session": {
            "id": record["id"],
            "created_at": record["created_at"],
            "closed": bool(record.get("closed", False)),
            "subject": record["subject"],
            "eye": record["eye"],
            "device": record["device"],
            "operator": record["operator"],
            "max_retakes": record.get("max_retakes", 2),
            "triage_policy": record.get("triage_policy", "borderline_negative"),
        },
        "triage": triage,
        "screening_decision": {
            "result": decision.get("result"),
            "best_capture_index": best_index,
            "total_captures": len(captures),
            "observed_detail_gain": decision.get("observed_detail_gain"),
        },
        "selected_capture": {
            "id": selected["id"],
            "created_at": selected.get("created_at"),
            "action": selected.get("action"),
            "note": selected.get("note", ""),
            "width": selected.get("width"),
            "height": selected.get("height"),
            "image_file": f"{selected['id']}.png",
            "image_url": selected.get("image_url"),
            "quality": selected.get("quality"),
            "active_quality": selected.get("active_quality"),
            "disease": selected.get("disease"),
            "models": selected.get("models"),
        },
        "capture_history": [
            {
                "index": idx,
                "id": cap["id"],
                "action": cap.get("action"),
                "note": cap.get("note", ""),
                "localization": (cap.get("quality") or {}).get("localization"),
                "disease_score": (cap.get("disease") or {}).get("score"),
                "route": (cap.get("disease") or {}).get("route"),
                "recommended_action": (cap.get("active_quality") or {}).get("recommended_action"),
            }
            for idx, cap in enumerate(captures)
        ],
    }
