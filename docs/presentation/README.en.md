# Final presentation

English | [中文](README.md)

This directory keeps one final submission version: the animated deck, named according to the course instructions.

- **Final submission**: [Group11_eye_finalpresentation.pptx](Group11_eye_finalpresentation.pptx) · [matching PDF](Group11_eye_finalpresentation.pdf). Slide 4 plays once automatically and holds the result. Submit the PPT to retain animation; the PDF shows static frames from the same version.

The PPT is based on GitHub commit `40458ce`, with Xinhao’s slide 3 and 4 notes restored from `3692232` (December 6, 22:58) and Jax’s slide 5 and 6 notes restored from `c9f7a12` (23:48), including the original mixed Chinese/English formatting. Zihan’s slide 1 and 2 notes already match `d8daeb6` and the latest commit. All slides, remaining notes and animation parts retain the synced version. The PDF shows the same slides; this notes-only repair does not require another PDF export. The static source and pre-finalization files are in the [2026-12-07 archive](../../archive/presentation_versions/2026-12-07/README.en.md). The authors’ last submitted notes were verified and restored without rewriting or reformatting.

[35-second MP4](demo/eye-sentinel-flow.mp4) · [GIF](demo/eye-sentinel-flow.gif) · [Four-step preview](demo/contact-sheet.jpg) · [Previous-version archive](../../archive/presentation_versions/README.en.md).

The latest animation uses actual current-workbench frames and model outputs, with a smooth 60 fps cursor, click cues, page transitions and native comparison-slider frames. It is a paced workflow animation: controls, layout and values correspond to the real webpage, while action timing is scripted for presentation. The desktop page now follows the browser height and fits all four workflow steps without vertical page scrolling. See the [workbench guide](../../app/README.md) for the live application.

The animation uses the existing Real Fundus same-eye sample `refocus`. The first photo selection score is 11.6, with a refocus recommendation and predicted local-detail gain of 7.4 points. The second photo scores 86.2 for selection, with a robust screening score of 0.001 and routine follow-up. The existing pair does not establish the effect of the suggested action.

To rebuild, start the actual workbench on port 8011 and run `python tools/build_workbench_animation.py`. PPT/PDF generation requires Windows desktop PowerPoint. Source hashes and animation parameters are in `demo/provenance.json`; actual API responses and native frames are in `.build/workbench-animation-20261206/`. Previous versions and assets remain in the archive.
