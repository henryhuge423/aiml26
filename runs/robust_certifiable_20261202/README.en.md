# Paired-Degradation Robust Stage-2 Training & Five-Benchmark Audit Records (2026-12-02)

[中文](README.md)

This directory stores shareable validation curves and five-benchmark audit results for `Robust-ResGlobal-320` and `Robust-ResDisc-2.0x` (1,000 paired analytic degradation updates each; both selected at update 1,000). Model weights (`*.pt`) remain local.

- [resglobal/training-summary.json](resglobal/training-summary.json) · [resglobal/validation-curve.json](resglobal/validation-curve.json)
- [resdisc/training-summary.json](resdisc/training-summary.json) · [resdisc/validation-curve.json](resdisc/validation-curve.json)
- [five-benchmark-audit.json](five-benchmark-audit.json): complete clean (8,454), CoFe (6,217), ArcNet (6,217), real clinical same-eye pairs (138), and CPU/GPU latency audit.

See [docs/progress/2026-12-02/robust-stage2-audit/](../../docs/progress/2026-12-02/robust-stage2-audit/README.en.md).
