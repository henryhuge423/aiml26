# December 3, 2026: readiness review, finalized workflow, and portable demo

English | [中文](README.md) · [All progress reports](../README.en.md)

This directory archives the final project readiness review, finalized three-stage workflow diagrams, and release summary preparing Eye Sentinel for presentation and prospective validation planning.

| Deliverable | Files | Summary |
|---|---|---|
| **Research and readiness review** | [English Markdown](project-review.en.md) · [English PDF](project-review.en.pdf) · [English LaTeX](project-review.en.tex)<br>[中文 Markdown](project-review.zh.md) · [中文 PDF](project-review.zh.pdf) · [中文 LaTeX](project-review.zh.tex) | Public-health rationale (WHO 7.7M vision loss estimate; ~34 ophthalmologists/million), core evidence boundaries, threshold and cohort reporting rules, and the prospective multi-site validation design. |
| **Finalized system workflow** | [English PNG](system-workflow-final.en.png) · [English SVG](system-workflow-final.en.svg)<br>[中文 PNG](system-workflow-final.zh.png) · [中文 SVG](system-workflow-final.zh.svg) | End-to-end three-stage flowchart uniting task-directed active capture, 100% offline 320 px robust local screening (0.10 s/eye on CPU), 10% specialist triage, and clinical disposition, with settled choices and next clinical engineering steps marked explicitly. |
| **Portable bilingual CPU demo** | [`demo-2026-12-03-v2` Release](https://github.com/henryhuge423/aiml26/releases/tag/demo-2026-12-03-v2) · [Packaging guide](../../../tools/demo_bundle/README.md) · [Portable guide](../../../tools/demo_bundle/PORTABLE.md) · [Frozen config](../../../configs/robust_workbench_20261203/app-models.json) | Offline portable CPU archives for Windows x64, Apple Silicon macOS, and Linux x64 plus a standalone Python ZIP; integrates active capture, Robust Stage-2 (`Robust-ResGlobal-320` / `Robust-ResDisc-2.0x`), 10% specialist triage, and JSON review-packet export. |
