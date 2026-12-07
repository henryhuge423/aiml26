# Shared training and analysis implementation

English | [中文](README.md) · [Execution tools](../tools/README.en.md) · [AI agent handoff](../HANDOFF.md)

These 33 modules are shared across experiments and the local screening workbench (`app/`). Their paths participate in training fingerprints and retain their original locations.

## Core training, data, and degradation

| Module | Responsibility |
|---|---|
| `data.py`, `models.py`, `engine.py` | Frozen manifest loading, SHA-256 verification, model initialization, training loops, and checkpoint recovery. |
| `processes.py` | Training child-process lifecycle management and crash recovery. |
| `fundus_degradation.py`, `calibrated_defocus.py` | Fundus augmentation, analytic degradations, and same-eye calibrated defocus/exposure simulation. |
| `eyeq_quality.py`, `teacher.py`, `cache.py` | Quality supervision, FTHNet teacher targets, and transactional teacher-row caching. |
| `pixel_quality.py` | Dense retinal quality supervision from indexed human quality masks. |

## Stage 1: active capture, task value, and retake policies

| Module | Responsibility |
|---|---|
| `active_capture.py` | Local-detail targets, action-specific gain prediction, real-pair ranking calibration, and live workbench capture decisions. |
| `task_capture.py` | Cumulative action states, screening-loss value, and matched vs. sequential capture allocation (54 action heads). |
| `fundus_acquisition.py`, `acquisition_value.py` | Author-code CoFe/ArcNet fundus degradations, partial-retake transitions, and joint immediate/continuation value prediction. |
| `multiview_acquisition.py` | Observed-history evidence fusion and marginal diagnostic acquisition value. |
| `capture_quality.py`, `retake_policy.py` | Visible-defect suggestions, readability confirmations, one-retake selection, and cost decisions. |
| `joint_evidence.py`, `retained_evidence.py` | Joint capture-vs-readout planners and evidence retention across retakes (ablated negative results). |

## Stage 2: certifiable bounded residual and multi-resolution reading

| Module | Responsibility |
|---|---|
| `certifiable_resdisc.py` | `BoundedResidualDiscNet` ($\alpha_{\max}=2.5$), thumbnail-only metadata features, and zero-flip escalation certificates. |
| `native_roi.py`, `conditioned_fundus.py` | Thumbnail-to-original optic-disc mapping, matched anti-aliased crops, and local-evidence conditioning. |
| `selective_readout.py`, `resolution_allocation.py`, `native_feedback.py` | Cheap-feature readout selection, dual compute/upload budget allocation, and low-resolution-first feedback planning. |

## Stage 3: specialist triage and review policy

| Module | Responsibility |
|---|---|
| `triage.py` | Single-eye 10% specialist triage (`borderline_negative`, `gray_zone_uncertainty`, persistently ungradable routing) and `eye-sentinel-review-packet-v1` JSON export. |
| `review_policy.py` | Fixed review capacity, simulated reader gain, and prevalence adjustment. |

## Optic-disc localization and regional quality

| Module | Responsibility |
|---|---|
| `disc_segmenter.py`, `disc_location.py` | Multiscale optic-disc segmentation and original-space / model-space geometry recovery. |
| `disc_locator.py` | Frozen epoch-20 disc locator inference adapter. |
| `disc_quality.py`, `disc_regions.py`, `disc_analysis.py` | Complete-ID joins, JustRAIGS sign interpretation, equal-size regional measurements, equal-dose defocus, and validation-only error-risk fits. |

Entry points live in `tools/`, frozen configurations in `configs/`, verified numerical summaries in `runs/`, and bilingual reports in `docs/progress/`. Image, checkpoint, and manifest paths retain their original locations.
