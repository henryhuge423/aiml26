# Final presentation

English | [中文](README.md)

Use the original-style layout with the edited actual-workbench capture below.

## Recommended: recording of the redesigned frontend

- [PPT with the redesigned workbench](Group11_eye_finalpresentation_original_style_demo_workbench.pptx): Slide 4 embeds a 25-second MP4 that starts automatically, plays once, and holds the result.
- [Static PDF](Group11_eye_finalpresentation_original_style_demo_workbench.pdf).
- [Video](demo-workbench/eye-sentinel-workbench.mp4), [GIF](demo-workbench/eye-sentinel-workbench.gif), and [four-step preview](demo-workbench/contact-sheet.jpg).
- Full-page result screenshots in [Chinese](demo-workbench/frontend-result.zh.png) and [English](demo-workbench/frontend-result.en.png).

The frontend now uses the illustration's two-column layout: a large photograph on the left and a task panel that switches between input, retake and screening steps on the right. The movie records the running workbench's whole main panel, preserving its layout and real controls. It crops the surrounding header and scales the panel uniformly without reassembling panels. Sample selection and second-photo analysis use the actual controls and local model outputs. The retake example uses existing same-eye photographs and does not establish the effect of the advice.

Real file uploads, same-eye records, manual retake-action selection, retake limits, better-photo retention, both specialist triage rules, ungradable and referral dispositions, and record exports remain available. The webpage and recording use the same frontend code. See the [workbench guide](../../../app/README.md) for implementation entry points and verification.

With the local workbench running on port 8011, run `python tools/record_redesigned_workbench.py` to record again and generate the PPT/PDF. The raw full-page video and actual API responses are in `.build/workbench-redesign-20261205/`; source details are in `demo-workbench/provenance.json`.

## Earlier actual-workbench edit

- [PPT with actual workbench capture](Group11_eye_finalpresentation_original_style_demo_faithful.pptx): the embedded 25-second MP4 starts on Slide 4, plays once, and holds the result.
- [Static PDF](Group11_eye_finalpresentation_original_style_demo_faithful.pdf): Slide 4 shows the final comparison.
- [25-second video](demo-faithful/eye-sentinel-workbench.mp4), [GIF](demo-faithful/eye-sentinel-workbench.gif), and [four-step preview](demo-faithful/contact-sheet.jpg).
- [Unedited webpage recording](demo-faithful/unedited-workbench.mp4): preserves the full page layout, waiting and scrolling for comparison with the edited version.

This version uses recordings and screenshots of the actual `/capture?lang=en` workbench. Its frontend code, buttons, photographs, text and model outputs remain unchanged. The edit crops, enlarges and composes actual UI panels, shortens the first model-load wait, and adds step captions outside the captured interface. It preserves real controls and the operation sequence while adapting the framing for presentation. It is not an uncut, full-page recording.

This run selects the `refocus` sample using existing same-eye Real Fundus photographs. The first photo has a selection score of 11.6; the workbench suggests refocusing with a predicted local-detail gain of 7.4 points. Its robust screening score is 0.123, placing it in the borderline-negative specialist-review band. After analyzing the second photo, the system keeps it with a selection score of 86.2 and a robust screening score of 0.001; the final disposition is routine follow-up. The current robust Stage-2 configuration uses a cutoff of 0.735. The sample's second-photo operation records a routine retake and does not document an intervention performed in response to the advice.

The edited version selects a two-photo sample, shows the retake recommendation, clicks the real “Analyze second photo” button, and displays the photo comparison and final screening disposition. The other eight slides and their notes retain the original content; Slide 4 has an updated sample description, script and playback cues.

To rebuild, start the actual workbench on port 8010, run `python tools/record_workbench_demo.py`, and then run `python tools/build_faithful_presentation_demo.py`. PPT and PDF generation requires Windows desktop PowerPoint. The original WebM and actual API session responses are in `.build/presentation-demo-faithful-20261205/`; source and editing details are in `demo-faithful/edit-provenance.json`.

## Earlier workflow illustration

The versions below recreate the interface using precomputed earlier-model outputs from the static replay. They are not recordings of the current workbench and remain available for comparison. Their 25-second illustration on Slide 4 shows the first photo input, retake guidance, a second photo of the same eye, and the photo comparison with the research screening result.

- [Presentation with embedded MP4](Group11_eye_finalpresentation_original_style_demo.pptx): recommended for presenting; the movie starts on Slide 4, plays once, and holds the result.
- [Presentation with embedded GIF](Group11_eye_finalpresentation_original_style_demo_gif.pptx): repeats in Slide Show mode.
- [Static PDF](Group11_eye_finalpresentation_original_style_demo.pdf): Slide 4 shows the final comparison.
- [MP4](demo/eye-sentinel-flow.mp4), [GIF](demo/eye-sentinel-flow.gif), [browser preview](demo/flow.html), and [four-step preview](demo/flow-contact-sheet.jpg). Click a step at the top of the browser preview to pause and jump to that step.
- The original [original-style PPT](../../../docs/presentation/Group11_eye_finalpresentation_original_style.pptx) and [PDF](../../../docs/presentation/Group11_eye_finalpresentation_original_style.pdf) remain available.

The demo uses Real Fundus same-eye pair 00001 and precomputed outputs from earlier models in `site/demo-data.js`. Uploads are illustrated workflow steps. The second photo already existed, so the observed change does not establish the effect of the advice. Photo selection scores are 8.8 and 86.4; the difference between their unrounded values rounds to 77.5 points. The exposure action has a predicted local structural-detail gain of 12.7 points, which measures something different from the photo selection score. The second photo's research screening score is 0.0006335, below the research cutoff of 0.5991035; it is not a population disease probability. The task-directed retake experiment on Slide 5 and the robust Stage-2 results on Slide 6 have separate evaluations.

The MP4 is 1600 × 664 at 24 frames per second with no audio. The GIF is 1120 × 465 at 12 frames per second. The four steps last approximately 5, 7, 5, and 8 seconds, with a sliding comparison in the final step. The new decks retain the other eight slides and their notes, and update the Slide 4 script and playback cues. The movie is embedded, so presenting requires no browser or network connection.

Rebuild the media and decks with `python tools/build_presentation_demo.py`. On Windows with desktop PowerPoint installed, run `python tools/finalize_presentation_demo.py` to set automatic playback and export the static PDF. The HTML, recorded data, keyframes, and source hashes are in `demo/`.
