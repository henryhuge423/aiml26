# Disease backbone fine-tuning under full-field degradation

[中文](README.md)

Starting from the previous EfficientNet-B0 checkpoint at update 2,400, train clean/degraded pairs from all 15,480 disease training photographs. Supervision combines label losses on both views with probability consistency weighted by 0.2. Run 1,200 additional updates and validate every 300 updates on the original 2,046 clean validation photographs, selecting by mean source-specific Brier.

[Protocol](protocol-binding.json) · [Status](status.json) · [Validation](validation-summary.json) · [Completion](training-summary.json) · [Launch and recovery](../../docs/operations/multiview-acquisition-runbook.en.md)

`best.pt` is selected on validation; `last.pt` is the final validated checkpoint. Current acquisition evaluation uses the prior backbone and new evidence model. This backbone supplies subsequent updated acquisition features.
