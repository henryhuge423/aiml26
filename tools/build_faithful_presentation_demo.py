"""Edit actual workbench pixels into a concise presentation demonstration.

UI panels are cropped and enlarged, never redrawn. The original raw recording,
full-page screenshots, actual session responses and edit decisions are retained.
"""
from pathlib import Path
import json
import shutil
import subprocess
import cv2
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "archive/presentation_versions/2026-12-06/demo-faithful"
BUILD = ROOT / ".build/presentation-demo-faithful-20261205"
FPS, LENGTH = 24, 25
W, H = 1600, 664
PAPER, INK, GREEN = "#f7f5ee", "#19332b", "#21644f"


def font(size, bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("segoeuib.ttf" if bold else "segoeui.ttf"), size)


def panel(canvas, screenshot, box, pos, scale):
    crop = screenshot.crop(box)
    crop = crop.resize((round(crop.width * scale), round(crop.height * scale)), Image.Resampling.LANCZOS)
    canvas.paste(crop, pos)


def make_movie():
    recording = json.loads((BUILD / "recording.json").read_text())
    events = {e["name"]: e["time"] for e in recording["events"]}
    first = Image.open(OUT / "02-first-analysis.png").convert("RGB")
    second = Image.open(OUT / "04-two-photo-result.png").convert("RGB")
    raw = cv2.VideoCapture(str(BUILD / "workbench-raw.webm"))
    assert raw.isOpened()
    movie = OUT / "eye-sentinel-workbench.mp4"
    ffmpeg = shutil.which("ffmpeg")
    process = subprocess.Popen([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
        "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(movie)], stdin=subprocess.PIPE)
    captions = ["1 / Select a two-photo sample", "2 / Review the suggested retake",
                "3 / Analyze the second photo", "4 / Compare photos and view the result"]
    keyframes = {2 * FPS: "01-input.png", 8 * FPS: "02-guidance.png",
                 14 * FPS: "03-second-photo.png", 22 * FPS: "04-result.png"}
    previous_stage, last_frame, transition_from = -1, None, None
    for i in range(FPS * LENGTH):
        t = i / FPS
        stage = 0 if t < 5 else 1 if t < 12 else 2 if t < 17 else 3
        canvas = Image.new("RGB", (W, H), PAPER)
        draw = ImageDraw.Draw(canvas)
        draw.text((28, 13), captions[stage], font=font(27, True), fill=INK)
        draw.text((1090, 19), "ACTUAL WORKBENCH · EDITED CAPTURE", font=font(17), fill=GREEN)
        draw.line((28, 58, W - 28, 58), fill="#d5dfd0", width=1)
        if stage == 0:
            # Keep the actual sample selection and click. Freeze only the last
            # portion of the processing view; omit the long first model load.
            raw_t = events['initial'] + .2 + min(t, 3.5)
            raw.set(cv2.CAP_PROP_POS_MSEC, raw_t * 1000)
            ok, frame = raw.read()
            assert ok
            shot = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            panel(canvas, shot, (307, 320, 1037, 629), (135, 100), 1.8)
        elif stage == 1:
            panel(canvas, first, (312, 546, 665, 927), (110, 91), 1.38)
            # Native decision panel, including the actual refocus suggestion
            # and initial specialist-review disposition.
            panel(canvas, first, (1080, 135, 1398, 465), (855, 91), 1.65)
        elif stage == 2:
            panel(canvas, first, (312, 546, 665, 927), (110, 91), 1.38)
            # Preserve the real second-photo button and its actual click and
            # response. No invented upload or capture-action controls.
            raw_t = events['second_ready'] + max(0, min(t - 12, events['second_done'] - events['second_ready'] + .3))
            raw.set(cv2.CAP_PROP_POS_MSEC, raw_t * 1000)
            ok, frame = raw.read()
            assert ok
            shot = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            if raw_t < events['second_done'] - .45:
                panel(canvas, shot, (313, 440, 1029, 531), (725, 124), 1.12)
                panel(canvas, first, (1080, 135, 1398, 328), (865, 282), 1.5)
            else:
                panel(canvas, second, (1080, 135, 1398, 444), (855, 91), 1.65)
        else:
            # Preserve the native photo grid, selected-photo border, comparison
            # text, screening result and final follow-up card.
            panel(canvas, second, (312, 440, 1031, 819), (40, 78), 1.08)
            panel(canvas, second, (290, 860, 1052, 1012), (40, 496), 1.08)
            panel(canvas, second, (1080, 135, 1398, 444), (1010, 116), 1.65)
        draw.rectangle((0, H - 3, round(W * t / LENGTH), H), fill=GREEN)
        if stage != previous_stage:
            transition_from = last_frame
            previous_stage = stage
        local_time = t - [0, 5, 12, 17][stage]
        if transition_from is not None and local_time < .25:
            canvas = Image.blend(transition_from, canvas, local_time / .25)
        if i in keyframes:
            canvas.save(OUT / keyframes[i])
        process.stdin.write(canvas.tobytes())
        last_frame = canvas.copy()
    process.stdin.close()
    assert process.wait() == 0
    raw.release()
    subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(BUILD / "workbench-raw.webm"),
        "-an", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(OUT / "unedited-workbench.mp4")], check=True)
    subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(movie), "-filter_complex",
        "fps=12,scale=1120:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a",
        "-loop", "0", str(OUT / "eye-sentinel-workbench.gif")], check=True)
    contact = Image.new("RGB", (1600, 704), PAPER)
    for i, name in enumerate(keyframes.values()):
        image = Image.open(OUT / name).resize((800, 332), Image.Resampling.LANCZOS)
        contact.paste(image, ((i % 2) * 800, (i // 2) * 352))
    contact.save(OUT / "contact-sheet.jpg", quality=95)
    return recording, movie


def embed(recording, movie):
    deck = Presentation(ROOT / "archive/presentation_versions/2026-12-07/Group11_eye_finalpresentation_original_style.pptx")
    slide = deck.slides[3]
    old = next(s for s in slide.shapes if s.shape_type == 13)
    box = old.left, old.top, old.width, old.height
    old._element.getparent().remove(old._element)
    shape = slide.shapes.add_movie(str(movie), *box, poster_frame_image=str(OUT / "04-result.png"), mime_type="video/mp4")
    shape.name = "Actual workbench capture, 25 seconds"
    for s in slide.shapes:
        if s.name == "Demo action":
            s.text_frame.paragraphs[0].runs[0].text = "The workbench suggests refocusing, then compares the same-eye photos"
        elif s.name == "Demo evidence scope":
            s.text_frame.paragraphs[0].runs[0].text = "Real Fundus two-photo sample / Actual local workbench with robust Stage-2"
    slide.notes_slide.notes_text_frame.text = """Presenter and timing
1:40-2:05 (25 seconds) | Method demo

Script
We select the two-photo Real Fundus sample in our actual local workbench.
The first image is blurry. The workbench suggests refocusing and estimates a
7.4-point local-detail gain. We then click its real Analyze second photo button.
The system keeps the clearer second photo. Its photo selection score rises from
11.6 to 86.2; the robust screening score is 0.001 and the disposition is routine
follow-up. This demonstrates the working interface using an existing photo pair.

Stage directions
The 25-second movie starts automatically on slide entry and plays once. It holds
the final comparison and disposition. Follow the caption above the captured UI.

Evidence and editing scope
Actual /capture?lang=en workbench with the configured frozen robust Stage-2 models.
Sample ID refocus; two existing Real Fundus photographs. The first screening score
is 0.123 and is initially queued for specialist review; the retained second score
is 0.001 and is routed to routine follow-up. The frozen research cutoff is 0.735.
Screens and controls are actual unchanged application pixels. Panels are cropped
and enlarged; captions are editorial and outside the captured interface. The long
first model-load wait is omitted. No UI controls, model outputs or patient capture
steps are invented. The sample second-photo operation records a routine retake;
it does not document a newly performed refocus intervention.

Reproduction
tools/record_workbench_demo.py and tools/build_faithful_presentation_demo.py.
Raw video and API responses: .build/presentation-demo-faithful-20261205/.
"""
    path = ROOT / "archive/presentation_versions/2026-12-06/Group11_eye_finalpresentation_original_style_demo_faithful.pptx"
    deck.save(path)
    import win32com.client
    powerpoint = win32com.client.Dispatch("PowerPoint.Application")
    actual = powerpoint.Presentations.Open(str(path), 0, 0, 0)
    try:
        movie_shape = next(s for s in actual.Slides(4).Shapes if s.Type == 16)
        animation = movie_shape.AnimationSettings
        animation.Animate = -1
        animation.AdvanceMode = 2
        animation.AdvanceTime = 0
        animation.AnimationOrder = 1
        animation.PlaySettings.PlayOnEntry = -1
        animation.PlaySettings.LoopUntilStopped = 0
        animation.PlaySettings.HideWhileNotPlaying = 0
        animation.PlaySettings.RewindMovie = 0
        actual.Save()
        actual.SaveAs(str(path.with_suffix(".pdf")), 32)
    finally:
        actual.Close()
    return path


def main():
    recording, movie = make_movie()
    path = embed(recording, movie)
    source_paths = [ROOT / "app/static" / n for n in ["index.html", "app.js", "style.css", "active.css", "locale.js"]]
    import hashlib
    captures = recording['outputs'][-1]['captures']
    edit = dict(duration_seconds=25, fps=FPS, interface="actual local workbench",
        frontend_changed=False, ui_panels_redrawn=False,
        layout="cropped panels composed for a presentation; not an uncut full-page recording",
        editorial_changes=["crop and enlarge original UI panels", "compose panel crops", "omit long model-load wait", "external step captions", "brief shot transitions"],
        controls="real sample selection and Analyze second photo button", sample_id="refocus", source="Real Fundus",
        photo_scores=[c['active_quality']['capture_quality_index'] * 100 for c in captures],
        screening_scores=[c['disease']['score'] for c in captures],
        recommended_action=captures[0]['active_quality']['recommended_action'],
        final_disposition=recording['outputs'][-1]['decision']['triage']['disposition'],
        frontend_sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths},
        deck=str(path.relative_to(ROOT)))
    (OUT / "edit-provenance.json").write_text(json.dumps(edit, indent=2) + "\n", encoding="utf-8")
    print(path, flush=True)


if __name__ == "__main__":
    main()
