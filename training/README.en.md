# Shared training and analysis implementation

English | [中文](README.md) · [Execution tools](../tools/README.en.md)

These modules are shared across experiments. Their paths participate in training fingerprints and retain their original locations.

| Module | Responsibility |
|---|---|
| `data.py`, `models.py`, `engine.py` | Frozen manifest loading, initialization verification, training, and checkpoint recovery. |
| `processes.py` | Training-child lifecycle management. |
| `fundus_degradation.py` | Fundus augmentation and degradation. |
| `eyeq_quality.py`, `teacher.py` | Quality supervision and teacher targets. |
| `review_policy.py` | Fixed review capacity, reader gain, and prevalence adjustment. |
| `disc_quality.py` | Complete-ID joins, JustRAIGS interpretation, role guards, and coordinate transforms. |
| `disc_locator.py` | Frozen epoch-20 locator inference adapter. |
| `disc_regions.py` | Equal-size regional measurements, equal-dose defocus, and pair validity. |
| `disc_analysis.py` | Validation-only error-risk fits and matched-photograph estimates. |

Entrypoints live in `tools/`, frozen configurations in `configs/`, derived records in `runs/`, and bilingual reports in `docs/progress/`. Image, checkpoint, and manifest paths retain their locations.
