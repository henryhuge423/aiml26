"""Render the existing Real Fundus replay as a 25-second presentation movie.

This illustrates uploads using existing photographs and recorded model outputs.
It does not record a new inference run or an intervention performed on a patient.
"""
from pathlib import Path
import base64
import hashlib
import json
import shutil
import subprocess

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "archive/presentation_versions/2026-12-06/demo"
BUILD = ROOT / ".build/presentation-demo-20261205"
FPS = 24
DURATION = 25
WIDTH, HEIGHT = 1600, 664


def prepare_data():
    raw = (ROOT / "site/demo-data.js").read_text(encoding="utf-8")
    data = json.loads(raw.split("=", 1)[1].strip().rstrip(";"))
    item = next(c for c in data["cases"] if c["source"] == "Real Fundus" and c["pair_id"] == "00001")
    provenance = {"source": item["source"], "pair_id": item["pair_id"],
                  "recorded_data_sha256": hashlib.sha256(raw.encode()).hexdigest(),
                  "mode": "workflow illustration with existing same-eye photographs and recorded outputs"}
    for name in ("first", "second"):
        path = ROOT / "site" / item[name]["image"]
        provenance[name + "_image_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        item[name]["image"] = "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode()
    (OUT / "flow-data.js").write_text("window.FLOW_CASE = " + json.dumps(item, ensure_ascii=False) + ";\n", encoding="utf-8")
    return provenance


def render():
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required")
    keyframes = {3.8: "01-first-input.png", 8.8: "02-retake-guidance.png",
                 16.3: "03-second-input.png", 23.0: "04-screening-result.png"}
    keyframe_dir = OUT / "keyframes"
    keyframe_dir.mkdir(exist_ok=True)
    encoder = subprocess.Popen([ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "image2pipe", "-framerate", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
        "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(OUT / "eye-sentinel-flow.mp4")], stdin=subprocess.PIPE)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto((OUT / "flow.html").as_uri(), wait_until="load")
            page.evaluate("window.pauseFilm()")
            page.evaluate("document.fonts.ready")
            page.wait_for_function("Array.from(document.images).every(i => i.complete && i.naturalWidth > 0)")
            for t, name in keyframes.items():
                page.evaluate("t => window.setFilmTime(t)", t)
                page.screenshot(path=str(keyframe_dir / name))
            for i in range(FPS * DURATION):
                page.evaluate("t => window.setFilmTime(t)", i / FPS)
                encoder.stdin.write(page.screenshot(type="png"))
                if i % (FPS * 5) == 0:
                    print(f"Rendered {i // FPS}/{DURATION} seconds", flush=True)
            browser.close()
            if errors:
                raise RuntimeError(errors)
    finally:
        encoder.stdin.close()
        code = encoder.wait()
        if code:
            raise RuntimeError(f"ffmpeg exited with {code}")
    subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(OUT / "eye-sentinel-flow.mp4"),
        "-filter_complex", "fps=12,scale=1120:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a",
        "-loop", "0", str(OUT / "eye-sentinel-flow.gif")], check=True)
    images = [Image.open(keyframe_dir / name).convert("RGB") for name in keyframes.values()]
    contact = Image.new("RGB", (1600, 744), "#f7f5ee")
    draw = ImageDraw.Draw(contact)
    for i, im in enumerate(images):
        x, y = (i % 2) * 800, (i // 2) * 372
        contact.paste(im.resize((800, 332), Image.Resampling.LANCZOS), (x, y + 30))
        draw.text((x + 16, y + 8), list(keyframes.values())[i], fill="#19332b")
    contact.save(OUT / "flow-contact-sheet.jpg", quality=95)


def embed():
    source = ROOT / "archive/presentation_versions/2026-12-07/Group11_eye_finalpresentation_original_style.pptx"
    target = ROOT / "archive/presentation_versions/2026-12-06/Group11_eye_finalpresentation_original_style_demo.pptx"
    deck = Presentation(source)
    slide = deck.slides[3]
    old = next(s for s in slide.shapes if s.shape_type == 13)
    box = old.left, old.top, old.width, old.height
    old._element.getparent().remove(old._element)
    movie = slide.shapes.add_movie(str(OUT / "eye-sentinel-flow.mp4"), *box,
        poster_frame_image=str(OUT / "keyframes/04-screening-result.png"), mime_type="video/mp4")
    movie.name = "Eye Sentinel 25-second workflow"
    # PowerPoint starts the movie on slide entry. The click-effect timing node
    # created by python-pptx owns this video; changing its delay to zero makes
    # playback automatic while keeping all other slide timing intact.
    for node in slide._element.xpath(".//p:timing//p:video"):
        if node.xpath(".//p:spTgt[@spid='%s']" % movie.shape_id):
            conditions = node.xpath(".//p:stCondLst/p:cond")
            for condition in conditions:
                condition.set("delay", "0")
    notes = """Presenter and timing
1:40-2:05 (25 s) | Xinhao Jin | Method demo

Script
First, we add the initial photo of this eye. Its photo selection score is 8.8 out of 100.
The prototype compares predicted local-detail gains and suggests adjusting exposure.
We then add an existing second photograph of the same eye. Its selection score is 86.4,
and its recorded research screening result is negative. The observed score difference
does not establish that the suggested action caused the improvement.

Stage directions
The embedded 25-second movie starts on slide entry and plays once, with no audio.
Follow the four steps across the top. Leave the result on screen before moving on.
The PDF shows the final comparison as a static poster.

Evidence scope
Workflow illustration using existing Real Fundus pair 00001 and frozen outputs from
site/demo-data.js; this is not a recording of a new patient capture or live inference.
The predicted gains are local structural-detail gains: exposure +12.7, refocus +4.9,
and framing +0.0 points. The photo selection score is a paired preference score.
The second photo research score is 0.0006335, below the research cutoff 0.5991035;
it is not a population disease probability. This earlier replay model differs from
the robust Stage-2 model summarized on Slide 6 and from the task-directed policy on Slide 5.

Sources
site/index.html; site/demo-data.js; site/demo-assets/1-first.jpg and 1-second.jpg.
Rebuild: python tools/build_presentation_demo.py
"""
    slide.notes_slide.notes_text_frame.text = notes
    deck.save(target)
    # A GIF alternative lets presenters use image playback when preferred.
    gif_deck = Presentation(source)
    gif_slide = gif_deck.slides[3]
    old = next(s for s in gif_slide.shapes if s.shape_type == 13)
    old._element.getparent().remove(old._element)
    gif_slide.shapes.add_picture(str(OUT / "eye-sentinel-flow.gif"), *box)
    gif_slide.notes_slide.notes_text_frame.text = notes.replace(
        "The embedded 25-second movie starts on slide entry and plays once, with no audio.",
        "The embedded animated GIF plays and repeats in Slide Show mode. It has no audio.")
    gif_deck.save(ROOT / "archive/presentation_versions/2026-12-06/Group11_eye_finalpresentation_original_style_demo_gif.pptx")
    return target


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(parents=True, exist_ok=True)
    provenance = prepare_data()
    render()
    target = embed()
    provenance.update(duration_seconds=DURATION, mp4_resolution=[WIDTH, HEIGHT], mp4_fps=FPS,
                      gif_fps=12, gif_width=1120, slide=4, deck=str(target.relative_to(ROOT)))
    (OUT / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(target, flush=True)


if __name__ == "__main__":
    main()
