# Figure 3. Diagnostic gain uses a limited retake budget to reduce screening errors

**A** Screening errors on 770 held-out AIROGS-Light photographs (385 referable and 385 nonreferable) with 462 simulated retakes per policy. Dark segments show missed referable cases. Light segments show false positives. Diagnostic gain reduced total errors by 16 when limited to one retake per photograph and by 36 when the policy reassessed after each capture. The paired 95% intervals are percentile estimates from 2,000 bootstrap draws over association groups.

**B** Sequential screening errors across five matched budgets. The original degraded capture produced 216 errors. The clean resized reference produced 72. The change row shows diagnostic gain minus detail gain at each budget. At 1,386 retakes, diagnostic gain and detail gain produced 74 and 73 errors, respectively.

**C** The diagnostic policy allocated the 462 retakes across 354 photographs, while detail gain retook 404. The histogram shows how often diagnostic gain retook a photograph. Per-image final states encode the three applied adjustments. Bit 0 is refocus (90 retakes), bit 1 is exposure (204), and bit 2 is framing, implemented by removing simulated obstruction (168). Bar lengths in the action list are proportions of all 462 diagnostic retakes. The policy used 274 of the 462 retakes on eyes labeled referable.

**D** At the 462-retake budget, diagnostic gain missed 44 fewer referable cases and made eight more false positives. Detail gain recovered more local structural similarity (80.5 vs 76.6 points on the 0–100 SSIM scale). Under the diagnostic policy, initial screening scores were closer to the fixed referral cutoff among retaken photographs than among unretaken photographs, with median absolute distances of 0.304 and 0.473. The distance comparison is descriptive.

All policies used the same frozen EfficientNet-B0 reader and cutoff (0.599103). Each simulated action removed only its corresponding local degradation.

## Provenance

- [Reserved test results and paired interval estimates](../../runs/task_capture_test_20261201/evaluation-summary.json)
- [Matched-budget rows](../../runs/task_capture_test_20261201/equal-budget.csv)
- [Per-image allocations, action states, and initial scores](../../runs/task_capture_test_20261201/selected-decisions.csv)
- [Action-state encoding](../../training/task_capture.py)
- [Frozen evaluation protocol](../../runs/task_capture_test_20261201/protocol-binding.json)

Run `figure-03.py` with Python and Matplotlib to regenerate the SVG, PDF and PNG.
