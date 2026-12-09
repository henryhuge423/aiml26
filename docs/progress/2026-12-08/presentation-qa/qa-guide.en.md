---
title: "GlauCoDoc: four-slide Q&A appendix"
date: "December 8, 2026"
---

The presentation appendix was reduced from eight slides to four so the team can find evidence quickly during instructor questions. The presentation now has 13 slides. The original nine-slide content, speaker notes and animation are preserved. The previous 17-slide PPT/PDF are archived, and their detailed bilingual notes are carried into the corresponding new appendix slides.

| Slide | Use during questions |
|:--|:--|
| 10: Data and evaluation sets | Explain the frozen release, grouped splits and different evaluation cohorts. |
| 11: Three-stage workflow | Explain capture guidance, EfficientNet-B0 + ResNet-50 local screening, and specialist triage. |
| 12: Results at the same workload | Show matched retake counts and the sensitivity/specificity tradeoff under simulated review. |
| 13: Validation and next test | Show clean and degraded screening results, real-pair evidence and prospective validation needs. |

The data slide retains 15,480 training, 2,046 model-validation, 2,053 rule-development and 4,912 reserved/external-test photographs. The clean 6,965-image, 17-source evaluation pools development and test roles. The retake experiment instead uses 770 reserved AIROGS images, with 385 referable and 385 nonreferable. Known patients and confirmed image families stay within one split.

The core-results slide retains the sequential comparison at 462 simulated retakes: 144 versus 108 errors, 127 versus 83 misses, and a paired 95% error-difference interval of [−53, −20]. False positives change from 17 to 25. This replay uses a frozen threshold of 0.599103. In the separate review simulation, 697 of 6,965 clean images are reviewed by a reader assumed to have 85% sensitivity and 95% specificity. Borderline-negative priority changes sensitivity from 84.8% to 92.5%, specificity from 93.3% to 92.8%, and expected misses from 463 to 227.6.

The validation slide uses threshold 0.735071 and no retakes. Robust screening AUROC is 0.9614 on 6,965 clean images, 0.8675 on 6,217 CoFe images and 0.8208 on 6,217 ArcNet images. AUROC describes positive-versus-negative ranking; higher is better. Errors change from 874 to 725, 1,412 to 1,260 and 1,848 to 1,634 respectively. The 138 real same-eye pairs show mixed consistency. Real action effects and specialist reading require prospective testing.

Full source counts, training selections, residual equations, threshold distinctions, G1020-mirror analysis, single-action results and real-pair tables remain in speaker notes and the December 7 bilingual guide. The current workbench predicts image-detail gain; the research retake policy predicts screening benefit. The capture, screening and review evidence comes from separate experiments.

Numerical sources:

- Frozen data release: `expanded_20261113`.
- Reserved retake summary: `task_capture_test_20261201`.
- Screening and review summaries: `robust_certifiable_20261202`.

Build source: `tools/condense_presentation_appendix_20261208.py`.

Delivery includes the updated PPT/PDF, appendix preview, verification record, and this English/Chinese guide in Markdown, PDF and LaTeX.
