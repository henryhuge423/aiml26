# December 2, 2026: Paired-Degradation Stage-2 Training and Five-Benchmark Adversarial Audit

[中文](README.md)

- [English Markdown](robust-audit.en.md) · [English PDF (4 pages)](robust-audit.en.pdf) · [English LaTeX](robust-audit.en.tex)
- [中文 Markdown](robust-audit.zh.md) · [中文 PDF (4 pages)](robust-audit.zh.pdf) · [中文 LaTeX](robust-audit.zh.tex)

This report presents a strict five-benchmark audit after 1,000 updates of paired analytic optical degradation fine-tuning with live frozen Robust-B0 $z_0$ and residual calibration regularization on `ResGlobal-320` and `ResDisc-2.0x` ($\alpha_{\max}=2.5$): (1) Clean 8,454-image regression & calibration check (new record: Disease AUROC **0.9614**, Sens@95% **81.0%**, Brier **0.0786**); (2) CoFe optical degradation across 6,217 images (−152 errors, −161 misses at $\tau_{95}$); (3) unseen ArcNet cataract haze across 6,217 images (−214 errors, −276 misses, Brier −0.0418); (4) 138 real clinical same-eye pairs (HRF flips cut 38.9% → 11.1%; Real Fundus mixed); and (5) plain-CPU latency (102.6 ms/eye) and 500-patient mobile camp bandwidth reality check.

Audit JSON: [runs/robust_certifiable_20261202/five-benchmark-audit.json](../../../../runs/robust_certifiable_20261202/five-benchmark-audit.json) · Training: [train_robust_certifiable_20261202.py](../../../../tools/train_robust_certifiable_20261202.py) · Audit: [evaluate_robust_certifiable_20261202.py](../../../../tools/evaluate_robust_certifiable_20261202.py).
