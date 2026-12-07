"""Record the redesigned workbench's actual main panel and embed it in the pitch."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
from PIL import Image
from playwright.sync_api import sync_playwright
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'archive/presentation_versions/2026-12-06/demo-workbench'
BUILD = ROOT / '.build/workbench-redesign-20261205'
FPS, WIDTH, HEIGHT = 24, 1600, 680


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ffmpeg = shutil.which('ffmpeg')
    movie = OUT / 'eye-sentinel-workbench.mp4'
    encoder = subprocess.Popen([ffmpeg, '-y', '-hide_banner', '-loglevel', 'error', '-f', 'image2pipe',
        '-framerate', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium',
        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(movie)], stdin=subprocess.PIPE)
    frames, responses, errors = 0, [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1440, 'height': 900},
                                      record_video_dir=str(BUILD / 'redesigned-raw'),
                                      record_video_size={'width': 1440, 'height': 900})
        page = context.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        def response_record(response):
            if response.url.endswith('/captures') and response.request.method == 'POST':
                assert response.status == 200
                responses.append(response.json())
        page.on('response', response_record)
        page.goto('http://127.0.0.1:8011/capture?lang=en', wait_until='networkidle')
        page.wait_for_function("!document.getElementById('run-sample').disabled")
        page.wait_for_function("document.getElementById('viewer-image').complete")
        def frame(count, poster=None, slide=False):
            nonlocal frames
            for i in range(count):
                if slide:
                    value = round(50 + 18 * (1 - abs(2 * i / max(1, count - 1) - 1)))
                    page.locator('#comparison-slider').fill(str(value))
                image_bytes = page.locator('#workbench-board').screenshot(type='png')
                import io
                image = Image.open(io.BytesIO(image_bytes)).convert('RGB')
                scale = min(WIDTH / image.width, HEIGHT / image.height)
                image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
                canvas = Image.new('RGB', (WIDTH, HEIGHT), '#f7f5ee')
                canvas.paste(image, ((WIDTH - image.width) // 2, (HEIGHT - image.height) // 2))
                buffer = io.BytesIO()
                canvas.save(buffer, format='PNG')
                encoder.stdin.write(buffer.getvalue())
                if poster and i == count // 2:
                    canvas.save(OUT / poster)
                frames += 1
        frame(3 * FPS, '01-first-input.png')
        page.locator('#run-sample').click()
        frame(FPS)
        page.locator('#busy').wait_for(state='hidden', timeout=120000)
        assert page.locator('#guidance-pane').is_visible()
        frame(7 * FPS, '02-guidance.png')
        page.locator('#prepare-retake').click()
        frame(5 * FPS, '03-second-input.png')
        page.locator('#run-retake').click()
        frame(FPS)
        page.locator('#busy').wait_for(state='hidden', timeout=120000)
        assert page.locator('#result-pane').is_visible()
        frame(3 * FPS, slide=True)
        page.locator('#comparison-slider').fill('50')
        frame(5 * FPS, '04-result.png')
        raw_video = page.video
        context.close()
        raw_video.save_as(str(BUILD / 'redesigned-workbench-raw.webm'))
        browser.close()
    encoder.stdin.close()
    assert encoder.wait() == 0
    assert frames == 25 * FPS and len(responses) == 2 and not errors
    subprocess.run([ffmpeg, '-y', '-hide_banner', '-loglevel', 'error', '-i', str(movie), '-filter_complex',
        'fps=12,scale=1120:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a',
        '-loop', '0', str(OUT / 'eye-sentinel-workbench.gif')], check=True)
    deck = Presentation(ROOT / 'archive/presentation_versions/2026-12-07/Group11_eye_finalpresentation_original_style.pptx')
    slide = deck.slides[3]
    old = next(s for s in slide.shapes if s.shape_type == 13)
    left, top, width = old.left, old.top, old.width
    old._element.getparent().remove(old._element)
    movie_shape = slide.shapes.add_movie(str(movie), left, top, width, round(width * HEIGHT / WIDTH),
        poster_frame_image=str(OUT / '04-result.png'), mime_type='video/mp4')
    movie_shape.name = 'Actual redesigned workbench, 25 seconds'
    for shape in slide.shapes:
        if shape.name == 'Demo action':
            shape.text_frame.paragraphs[0].runs[0].text = 'The workbench suggests refocusing, then compares the same-eye photos'
        elif shape.name == 'Demo evidence scope':
            shape.text_frame.paragraphs[0].runs[0].text = 'Real Fundus two-photo sample / Actual redesigned workbench with robust Stage-2'
    slide.notes_slide.notes_text_frame.text = '''Presenter and timing
1:40-2:05 (25 seconds) | Method demo

Script
We select a real two-photo sample in the local workbench. The first photo scores
11.6 for photo selection. The workbench compares predicted local-detail gains
and suggests refocusing. We click the real button to analyze an existing second
photo of this eye. The system keeps that photo, with a selection score of 86.2.
Its robust screening score is 0.001, and the final disposition is routine follow-up.

Playback
The embedded 25-second movie starts on slide entry, plays once, and holds the result.
The PDF shows the result as a static poster. No external browser is needed.

Scope
The movie captures the actual redesigned /capture workbench's whole main panel.
The frontend shown is the running application: real controls, API submissions,
model outputs and same-eye history. The header and surrounding page are cropped;
the main panel is scaled uniformly without reassembling or redrawing its controls.
Presentation pacing shortens waits and holds each step for reading.
The sample uses existing Real Fundus photographs, not a new camera intervention.
Its second-photo API action is routine; this does not establish the effect of
the suggested refocus. The first robust score is 0.123, initially in specialist
review; the second is 0.001, with routine follow-up. The research cutoff is 0.735.
The model scores are not population disease probabilities.

Rebuild
python tools/record_redesigned_workbench.py (local workbench on port 8011).
Raw recording and actual API responses: .build/workbench-redesign-20261205/.
'''
    path = ROOT / 'archive/presentation_versions/2026-12-06/Group11_eye_finalpresentation_original_style_demo_workbench.pptx'
    deck.save(path)
    import win32com.client
    powerpoint = win32com.client.Dispatch('PowerPoint.Application')
    actual = powerpoint.Presentations.Open(str(path), 0, 0, 0)
    try:
        animation = next(s for s in actual.Slides(4).Shapes if s.Type == 16).AnimationSettings
        animation.Animate = -1
        animation.AdvanceMode = 2
        animation.AdvanceTime = 0
        animation.AnimationOrder = 1
        animation.PlaySettings.PlayOnEntry = -1
        animation.PlaySettings.LoopUntilStopped = 0
        animation.PlaySettings.HideWhileNotPlaying = 0
        animation.PlaySettings.RewindMovie = 0
        actual.Save()
        actual.SaveAs(str(path.with_suffix('.pdf')), 32)
    finally:
        actual.Close()
    contact = Image.new('RGB', (1600, 720), '#f7f5ee')
    for i, name in enumerate(['01-first-input.png', '02-guidance.png', '03-second-input.png', '04-result.png']):
        image = Image.open(OUT / name).resize((800, 340), Image.Resampling.LANCZOS)
        contact.paste(image, ((i % 2) * 800, (i // 2) * 360))
    contact.save(OUT / 'contact-sheet.jpg', quality=95)
    for language in ('en', 'zh'):
        shutil.copyfile(BUILD / ('04-result-en.png' if language == 'en' else '05-result-zh.png'), OUT / f'frontend-result.{language}.png')
    provenance = dict(duration_seconds=25, frames=frames, fps=FPS, sample_id='refocus',
        pixels='Actual whole main panel from the running redesigned workbench',
        edits=['Crop to the main panel', 'Uniform scaling and letterboxing', 'Reading holds and shorter waits'],
        panels_reassembled=False, synthetic_controls=False, api_capture_count=len(responses), browser_errors=errors,
        frontend_sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (ROOT / 'app/static').glob('*') if p.name in ['index.html', 'app.js', 'workbench.js', 'workbench.css']},
        deck=str(path.relative_to(ROOT)))
    (OUT / 'provenance.json').write_text(json.dumps(provenance, indent=2) + '\n', encoding='utf-8')
    (BUILD / 'redesigned-recording-responses.json').write_text(json.dumps(responses, indent=2) + '\n', encoding='utf-8')
    print(path, flush=True)


if __name__ == '__main__':
    main()
