# Local screening workbench

English | [中文](README.zh.md)

Start the application from the project root with `tools/serve_capture_app.ps1`, then open `http://127.0.0.1:8000/capture`. The required frozen model files are listed in `configs/robust_workbench_20261203/app-models.json`.

The workbench shows a large photo on the left and the current task on the right. Its four steps are first photo, retake guidance, another photo, and screening result. Built-in samples run the local models on real photographs; uploading your own photo first requires a participant code and eye. For a user-uploaded retake, choose the action actually taken before selecting the next file. The same-eye record and configured retake limit apply throughout.

On desktop browsers, the layout follows the window height and fits all four workflow views without page scrolling. The image uses the available space, and the task panel adjusts only when needed to fit a shorter window. The longer model-information panel opens as an overlay. The layout was checked at 1920×1080, 1440×900, 1366×768, 1280×720 and 1024×768 in both languages. Small mobile screens retain the stacked layout.
“Browse all samples” opens a separate dialog with full-size sample cards. Its gallery can scroll within the dialog on smaller screens, without shrinking the task panel. Select a card to close the dialog and analyze that sample, or close it with the × button, Escape, or the backdrop.

The final result uses the photo kept by the existing backend selection policy. Viewing another thumbnail does not change that result. The comparison slider shows the first photo and the kept retake; if the first photo is kept, it compares the first photo with the latest retake instead. The score comparison still reports the first and kept photos. Model details, optional observations and JSON exports remain available. English and Chinese are supported, with a stacked layout on small screens.

`static/index.html` defines the page, `static/workbench.css` supplies the new layout, and `static/workbench.js` manages the visible step and photo viewer. `static/app.js` continues to submit captures and render server outputs. The API, model configurations and inference code are unchanged. The static project homepage and its precomputed replay are separate from the live workbench.

Browser verification: start the workbench on port 8011 and run `python tools/verify_workbench_redesign.py`. It checks sample and upload flows, retake selection and limits, invalid-file recovery, referral and ungradable results, bilingual display, mobile layout, reload and export. This verifies application behavior with existing research photographs, not clinical performance.

The [presentation guide](../docs/presentation/README.en.md) links the animation made from this interface. The application packaging script includes both new frontend assets.
The latest demo is a paced animation made from actual UI frames and model outputs, with a smooth cursor, click cues and native slider frames. Rebuild it with `python tools/build_workbench_animation.py`. Previous recordings are archived.
