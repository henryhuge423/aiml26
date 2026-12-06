# Final presentation

English | [中文](README.md)

This directory keeps two presentation versions, each with a PPT and PDF.

- **Original-style source**: [PPT](Group11_eye_finalpresentation_original_style.pptx) · [PDF](Group11_eye_finalpresentation_original_style.pdf).
- **Latest animated version**: [PPT](Group11_eye_finalpresentation_original_style_animated.pptx) · [PDF](Group11_eye_finalpresentation_original_style_animated.pdf). Slide 4 plays once automatically and holds the result.

[35-second MP4](demo/eye-sentinel-flow.mp4) · [GIF](demo/eye-sentinel-flow.gif) · [Four-step preview](demo/contact-sheet.jpg) · [Previous-version archive](../../archive/presentation_versions/README.en.md).

The latest animation uses actual current-workbench frames and model outputs, with a smooth 60 fps cursor, click cues, page transitions and native comparison-slider frames. It is a paced workflow animation: controls, layout and values correspond to the real webpage, while action timing is scripted for presentation. The desktop page now follows the browser height and fits all four workflow steps without vertical page scrolling. See the [workbench guide](../../app/README.md) for the live application.

The animation uses the existing Real Fundus same-eye sample `refocus`. The first photo selection score is 11.6, with a refocus recommendation and predicted local-detail gain of 7.4 points. The second photo scores 86.2 for selection, with a robust screening score of 0.001 and routine follow-up. The existing pair does not establish the effect of the suggested action.

To rebuild, start the actual workbench on port 8011 and run `python tools/build_workbench_animation.py`. PPT/PDF generation requires Windows desktop PowerPoint. Source hashes and animation parameters are in `demo/provenance.json`; actual API responses and native frames are in `.build/workbench-animation-20261206/`. Previous versions and assets remain in the archive.
