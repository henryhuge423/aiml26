# December 2, 2026: Paired-Degradation Stage-2 Training, Six-Benchmark Audit & Human-Review Triage

[中文](README.md)

- [English Markdown](robust-audit.en.md) · [English PDF (6 pages)](robust-audit.en.pdf) · [English LaTeX](robust-audit.en.tex)
- [中文 Markdown](robust-audit.zh.md) · [中文 PDF (4 pages)](robust-audit.zh.pdf) · [中文 LaTeX](robust-audit.zh.tex)

This report presents a strict six-benchmark audit of `Robust-ResGlobal-320` and `Robust-ResDisc-2.0x` (1,000 paired analytic degradation updates each) while retiring untenable desktop-ResNet-50 compute and cloud-thumbnail-AI claims:
1. Clean 8,454-image check (new Disease record: AUROC **0.9614**, Sens@95% **81.0%**, Brier **0.0786**);
2. CoFe 6,217 optical degradation (−152 errors, −161 misses at $\tau_{95}$);
3. Unseen ArcNet 6,217 cataract haze (−214 errors, −276 misses, Brier −0.0418);
4. 138 real clinical same-eye pairs (HRF flips cut 38.9% → 11.1%; Real Fundus mixed);
5. Plain-CPU latency (102.6 ms/eye, confirming 100% local offline AI execution on clinic PCs);
6. **Targeted 10% human ophthalmologist review** (under a realistic 85%/95% grader, borderline negative priority cuts clean missed glaucoma in half to **92.5%** combined sensitivity and lifts CoFe/ArcNet to **83.0% / 68.7%**, requiring remote raw uploads only for the 10% reviewed queue, −90%).

Data: [five-benchmark-audit.json](../../../../runs/robust_certifiable_20261202/five-benchmark-audit.json) · [human-review-triage-summary.json](../../../../runs/robust_certifiable_20261202/human-review-triage-summary.json).
