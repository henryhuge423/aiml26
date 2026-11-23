# Matched-seed architecture and review run records

English | [中文](README.md) · [All runs](../README.en.md)

This round completes two missing ResNet-50 seeds and analyzes them with the existing third seed and three EfficientNet-B0 seeds. Each training budget is 2,400 updates. Comparisons cover 78-slot review, negative-call priority, stacked classification, quality increments, and reader outcomes.

[Research report and numerical summaries](../../docs/progress/2026-11-21/README.en.md) · [Completion status](status.json) · [Disc-quality follow-up](../disc_quality_20261122/README.en.md).

Checkpoints, predictions, and logs under `seed<seed>/resnet50/` remain local. `disc_visibility_review/` holds the 78-image blinded packet: readers receive photographs and blank worksheets, while the analysis key remains separate. Git shares the [instructions](disc_visibility_review/README.en.md); sampling and status are recorded in the report's `disc-review-inventory.json`.
