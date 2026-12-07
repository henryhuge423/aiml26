"""Animate real workbench frames with smooth cursor motion and actual model outputs."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import shutil
import subprocess

from lxml import etree
from PIL import Image, ImageDraw, ImageFilter
from playwright.sync_api import sync_playwright
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/presentation/demo'
BUILD = ROOT / '.build/workbench-animation-20261206'
W, H, FPS, DURATION = 1600, 680, 60, 35
DRAG_START, DRAG_DURATION = 29.0, 4.6

A_NS = 'http://schemas.openxmlformats.org/drawingml/2006/main'
P_NS = 'http://schemas.openxmlformats.org/presentationml/2006/main'

SLIDE4_ANIMATED_NOTES = [
    ('Presenter and timing', [
        '~1:30–2:05 (35 s) | Xinhao Jin — Method Demo (Live Workbench Animation)',
    ]),
    ('Script', [
        "[scene1] Let's see how GlauCoDoc works offline on a real eye. We start by loading one sample photo.",
        '[scene2] The first photo is blurry and scores 11.6. The app suggests refocusing.',
        '[scene3] Next, we load a clearer photo of the same eye to show what a better retake looks like.',
        '[scene4] The app keeps the clearer photo, which scores 86.2. It gives a negative screening result and recommends routine follow-up. Jax will share our results.',
    ]),
    ('Playback', [
        'The 35-second animation starts automatically on slide entry, plays once, and holds the final result screen.',
        'Cue beats: clicks Analyze first photo at 5.8 s (guidance opens 7.1 s), rests on Refocus (+7.4 pts) until 15.2 s, clicks Add a photo at 17.8 s, clicks Analyze second photo at 23.6 s (result opens 24.8 s), and drags the comparison slider from 29.0 s to 33.6 s.',
        'No live browser switching is needed.',
    ]),
    ('Evidence and animation scope', [
        'Paced workflow animation assembled from actual current workbench frames, real API outputs, and scripted cursor movement; it is not an unedited screen recording.',
        'The interface, buttons, and displayed numbers match the running application. Native comparison-slider frames are captured directly from the live slider.',
        'The same-eye photos (Real Fundus sample ID: refocus) already existed; the second input is a routine sample replay and does not establish the effect of the suggested refocus.',
        'Predicted detail gains: Refocus +7.4 pts, Adjust exposure +3.0 pts, Framing +0.1 pts. First robust screening score: 0.123 (specialist review); second score: 0.001 (routine follow-up). Frozen research cutoff is 0.735, and model scores are not population disease probabilities. Slides 5 and 6 retain their separate evaluations.',
    ]),
    ('Rebuild', [
        'python tools/build_workbench_animation.py (local workbench on port 8011), or --reuse-cache to re-time from verified native captures.',
        'Actual source captures and API responses: .build/workbench-animation-20261206/.',
    ]),
]


def ease(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


def slider_value_norm(u):
    """Normalized slider trajectory over u in [0, 1]: 50 -> 75 -> 30 -> 50."""
    u = max(0.0, min(1.0, u))
    p1 = 0.9 / 3.5
    p2 = 2.2 / 3.5
    if u < p1:
        return 50 + 25 * ease(u / p1)
    if u < p2:
        return 75 - 45 * ease((u - p1) / (p2 - p1))
    return 30 + 20 * ease((u - p2) / (1.0 - p2))


def capture_frames():
    targets, responses, errors = {}, [], []
    native = BUILD / 'native'
    native.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.on('pageerror', lambda error: errors.append(str(error)))

        def shot(name, controls=()):
            page.wait_for_timeout(70)
            page.mouse.move(1435, 895)
            board = page.locator('#workbench-board')
            bounds = board.bounding_box()
            image = Image.open(io.BytesIO(board.screenshot())).convert('RGB')
            scale = min(W / image.width, H / image.height)
            resized = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
            offset = ((W - resized.width) // 2, (H - resized.height) // 2)
            canvas = Image.new('RGB', (W, H), '#f7f5ee')
            canvas.paste(resized, offset)
            canvas.save(native / f'{name}.png')
            for selector in controls:
                r = page.locator(selector).bounding_box()
                targets[selector] = dict(
                    x=(r['x'] - bounds['x']) * scale + offset[0],
                    y=(r['y'] - bounds['y']) * scale + offset[1],
                    width=r['width'] * scale,
                    height=r['height'] * scale,
                )
            return canvas

        def hold_response(route):
            response = route.fetch(timeout=120000)
            assert response.status == 200, response.text()
            responses.append(response.json())
            shot('busy-first' if len(responses) == 1 else 'busy-second')
            route.fulfill(response=response)

        page.route('**/api/sessions/*/captures', hold_response)
        page.goto('http://127.0.0.1:8011/capture?lang=en', wait_until='networkidle')
        page.wait_for_function("!document.getElementById('run-sample').disabled")
        page.wait_for_function("document.getElementById('viewer-image').complete")
        shot('first', ['#run-sample'])
        page.locator('#run-sample').click()
        page.locator('#guidance-pane').wait_for(timeout=120000)
        page.locator('#busy').wait_for(state='hidden')
        shot('guidance', ['#prepare-retake', '#action-scores .best'])
        page.locator('#prepare-retake').click()
        shot('retake', ['#run-retake'])
        page.locator('#run-retake').click()
        page.locator('#result-pane').wait_for(timeout=120000)
        page.locator('#busy').wait_for(state='hidden')
        shot('result', ['#comparison-slider'])
        drag_count = round(3.5 * FPS) + 1
        for i in range(drag_count):
            value = round(slider_value_norm(i / (drag_count - 1)), 1)
            page.locator('#comparison-slider').evaluate(
                '(node,value)=>{node.value=value;node.dispatchEvent(new Event("input",{bubbles:true}));}',
                value,
            )
            shot(f'drag-{i:03d}')
        page.locator('#comparison-slider').evaluate(
            'node=>{node.value=50;node.dispatchEvent(new Event("input",{bubbles:true}));}'
        )
        shot('result')
        for language in ['en', 'zh']:
            page.locator(f'[data-language="{language}"]').click()
            page.screenshot(path=str(OUT / f'frontend-result.{language}.png'))
        browser.close()
    assert len(responses) == 2 and not errors
    (BUILD / 'capture-data.json').write_text(
        json.dumps(dict(targets=targets, responses=responses, browser_errors=errors), indent=2) + '\n',
        encoding='utf-8',
    )
    return targets, responses


def load_cached_frames():
    cache = json.loads((BUILD / 'capture-data.json').read_text(encoding='utf-8'))
    native = BUILD / 'native'
    required = ['first.png', 'busy-first.png', 'guidance.png', 'retake.png', 'busy-second.png', 'result.png']
    for name in required:
        assert (native / name).exists(), f'Missing cached native frame: {native / name}'
    drag_files = sorted(native.glob('drag-*.png'))
    assert len(drag_files) >= 2, 'Missing cached native drag frames'
    return cache['targets'], cache['responses'], len(drag_files)


def cursor_image():
    image = Image.new('RGBA', (108, 138), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    points = [(9, 6), (9, 102), (34, 80), (55, 127), (75, 117), (55, 76), (96, 76)]
    draw.polygon(points, fill='white')
    draw.line(points + [points[0]], fill='#17392d', width=6, joint='curve')
    return image.resize((36, 46), Image.Resampling.LANCZOS)


def render(targets, drag_count):
    native = BUILD / 'native'
    states = {
        name: Image.open(native / f'{name}.png').convert('RGB')
        for name in ['first', 'busy-first', 'guidance', 'retake', 'busy-second', 'result']
    }
    drag_frames = [Image.open(native / f'drag-{i:03d}.png').convert('RGB') for i in range(drag_count)]

    def center(selector):
        r = targets[selector]
        return r['x'] + r['width'] / 2, r['y'] + r['height'] / 2

    first = center('#run-sample')
    prepare = center('#prepare-retake')
    retake = center('#run-retake')
    suggestion = center('#action-scores .best')
    slider = targets['#comparison-slider']

    def knob(value):
        return slider['x'] + 9 + (slider['width'] - 18) * value / 100, slider['y'] + slider['height'] / 2

    # Paced 35-second schedule synced to Slide 4 narration:
    # 0.0-6.0s Step 1 preview | 6.0-7.1s loading | 7.1-18.0s Step 2 guidance (Refocus +7.4 pts)
    # 18.0-23.8s Step 3 second photo | 23.8-24.75s loading | 24.75-35.0s Step 4 result + slider drag
    movements = [
        (2.2, 5.2, (W - 85, H - 65), first),
        (8.2, 10.0, first, suggestion),
        (15.2, 17.2, suggestion, prepare),
        (19.6, 22.8, prepare, retake),
        (27.0, 28.8, retake, knob(50)),
        (33.7, 34.7, knob(50), (W - 55, H - 45)),
    ]
    clicks = [5.8, 17.8, 23.6, 28.9]
    transitions = [
        (6.00, 0.20, 'first', 'busy-first'),
        (7.10, 0.35, 'busy-first', 'guidance'),
        (18.00, 0.35, 'guidance', 'retake'),
        (23.80, 0.20, 'retake', 'busy-second'),
        (24.75, 0.35, 'busy-second', 'result'),
    ]
    pointer = cursor_image()
    pointer_shadow = Image.new('RGBA', pointer.size, (0, 0, 0, 0))
    pointer_shadow.putalpha(pointer.getchannel('A').point(lambda v: round(v * 0.2)))
    pointer_shadow = pointer_shadow.filter(ImageFilter.GaussianBlur(2))

    ffmpeg = shutil.which('ffmpeg')
    assert ffmpeg, 'ffmpeg is required'
    encoder = subprocess.Popen(
        [
            ffmpeg, '-y', '-hide_banner', '-loglevel', 'error',
            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
            '-an', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium',
            '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
            str(OUT / 'eye-sentinel-flow.mp4'),
        ],
        stdin=subprocess.PIPE,
    )
    keyframes = {
        int(4.5 * FPS): '01-first-input.png',
        int(12.5 * FPS): '02-guidance.png',
        int(22.0 * FPS): '03-second-input.png',
        int(34.8 * FPS): '04-result.png',
    }
    qa_frames = {
        int(5.95 * FPS): 'click-0.png',
        int(17.95 * FPS): 'click-1.png',
        int(23.75 * FPS): 'click-2.png',
        int(29.05 * FPS): 'click-3.png',
        int(31.8 * FPS): 'slider-mid.png',
    }
    drag_end = DRAG_START + DRAG_DURATION
    try:
        for frame in range(FPS * DURATION):
            t = frame / FPS
            if t < 6.00:
                name = 'first'
            elif t < 7.10:
                name = 'busy-first'
            elif t < 18.00:
                name = 'guidance'
            elif t < 23.80:
                name = 'retake'
            elif t < 24.75:
                name = 'busy-second'
            else:
                name = 'result'
            canvas = states[name].copy()
            for start, length, before, after in transitions:
                if start <= t < start + length:
                    canvas = Image.blend(states[before], states[after], ease((t - start) / length))
            x, y = movements[0][2]
            for start, end, a, b in movements:
                if t >= end:
                    x, y = b
                elif t >= start:
                    q = ease((t - start) / (end - start))
                    x, y = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
            if DRAG_START <= t <= drag_end:
                u = (t - DRAG_START) / DRAG_DURATION
                index = min(drag_count - 1, max(0, round(u * (drag_count - 1))))
                canvas = drag_frames[index].copy()
                # Match cursor tip exactly to the captured frame's slider position.
                x, y = knob(slider_value_norm(index / (drag_count - 1)))
            for click in clicks:
                progress = (t - click) / 0.42
                if 0 <= progress <= 1:
                    ring = Image.new('RGBA', (W, H), (0, 0, 0, 0))
                    d = ImageDraw.Draw(ring)
                    radius = 8 + 24 * ease(progress)
                    d.ellipse(
                        (x - radius, y - radius, x + radius, y + radius),
                        outline=(94, 150, 90, round(190 * (1 - progress))),
                        width=3,
                    )
                    canvas.paste(ring, (0, 0), ring)
            if t >= 1.9:
                alpha_scale = min(1.0, (t - 1.9) / 0.3)
                if alpha_scale >= 0.999:
                    canvas.paste(pointer_shadow, (round(x) + 1, round(y) + 2), pointer_shadow)
                    canvas.paste(pointer, (round(x) - 3, round(y) - 2), pointer)
                else:
                    sh = pointer_shadow.copy()
                    sh.putalpha(sh.getchannel('A').point(lambda v: round(v * alpha_scale)))
                    pt = pointer.copy()
                    pt.putalpha(pt.getchannel('A').point(lambda v: round(v * alpha_scale)))
                    canvas.paste(sh, (round(x) + 1, round(y) + 2), sh)
                    canvas.paste(pt, (round(x) - 3, round(y) - 2), pt)
            if frame in keyframes:
                canvas.save(OUT / keyframes[frame])
            if frame in qa_frames:
                canvas.save(BUILD / qa_frames[frame])
            encoder.stdin.write(canvas.tobytes())
            if frame % (FPS * 5) == 0:
                print('Rendered', int(t), '/', DURATION, 'seconds', flush=True)
    finally:
        encoder.stdin.close()
        assert encoder.wait() == 0
    subprocess.run(
        [
            ffmpeg, '-y', '-hide_banner', '-loglevel', 'error',
            '-i', str(OUT / 'eye-sentinel-flow.mp4'),
            '-filter_complex',
            'fps=25,scale=1120:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a',
            '-loop', '0',
            str(OUT / 'eye-sentinel-flow.gif'),
        ],
        check=True,
    )
    contact = Image.new('RGB', (1600, 720), '#f7f5ee')
    for i, name in enumerate(keyframes.values()):
        image = Image.open(OUT / name).resize((800, 340), Image.Resampling.LANCZOS)
        contact.paste(image, ((i % 2) * 800, (i // 2) * 360))
    contact.save(OUT / 'contact-sheet.jpg', quality=95)
    states['result'].save(OUT / 'poster.png')


def write_formatted_notes(notes_slide, sections):
    tx_body = notes_slide.notes_text_frame._txBody
    for child in list(tx_body):
        if child.tag == f'{{{A_NS}}}p':
            tx_body.remove(child)
    for s_idx, (heading, paragraphs) in enumerate(sections):
        if s_idx > 0:
            blank = etree.SubElement(tx_body, f'{{{A_NS}}}p')
            etree.SubElement(blank, f'{{{A_NS}}}endParaRPr', lang='en-US')
        hp = etree.SubElement(tx_body, f'{{{A_NS}}}p')
        hr = etree.SubElement(hp, f'{{{A_NS}}}r')
        etree.SubElement(hr, f'{{{A_NS}}}rPr', lang='en-US', b='1')
        ht = etree.SubElement(hr, f'{{{A_NS}}}t')
        ht.text = heading
        for text in paragraphs:
            p = etree.SubElement(tx_body, f'{{{A_NS}}}p')
            r = etree.SubElement(p, f'{{{A_NS}}}r')
            etree.SubElement(r, f'{{{A_NS}}}rPr', lang='en-US')
            t = etree.SubElement(r, f'{{{A_NS}}}t')
            t.text = text


def embed():
    final = ROOT / 'docs/presentation/Group11_eye_finalpresentation.pptx'
    deck = Presentation(final if final.exists() else ROOT / 'archive/presentation_versions/2026-12-07/Group11_eye_finalpresentation_original_style.pptx')
    slide = deck.slides[3]
    old = next((s for s in slide.shapes if s.shape_type == 16), None)
    if old is None:
        old = next(s for s in slide.shapes if s.shape_type == 13)
    left, top, width = old.left, old.top, old.width
    old._element.getparent().remove(old._element)
    movie = slide.shapes.add_movie(
        str(OUT / 'eye-sentinel-flow.mp4'),
        left,
        top,
        width,
        round(width * H / W),
        poster_frame_image=str(OUT / 'poster.png'),
        mime_type='video/mp4',
    )
    movie.name = 'Smooth workbench workflow with cursor'
    for shape in slide.shapes:
        if shape.name == 'Demo action':
            shape.text_frame.paragraphs[0].runs[0].text = 'GlauCoDoc suggests refocusing, then screens the selected photo'
        elif shape.name == 'Demo evidence scope':
            shape.text_frame.paragraphs[0].runs[0].text = 'Real Fundus same-eye sample / Workflow animation using actual workbench outputs'
    if not final.exists():
        write_formatted_notes(slide.notes_slide, SLIDE4_ANIMATED_NOTES)
    path = ROOT / 'docs/presentation/Group11_eye_finalpresentation.pptx'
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
        actual.Slides(4).Export(str(BUILD / 'pdf-slide04.png'), 'PNG', 1600, 900)
    finally:
        actual.Close()
    return path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reuse-cache', action='store_true', help='Re-render animation from verified cached native frames')
    parser.add_argument('--embed-only', action='store_true', help='Skip video re-encoding and re-embed the current MP4/poster into the deck')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(parents=True, exist_ok=True)
    if args.embed_only:
        targets, responses, drag_count = load_cached_frames()
        assert (OUT / 'eye-sentinel-flow.mp4').is_file() and (OUT / 'poster.png').is_file()
    elif args.reuse_cache:
        targets, responses, drag_count = load_cached_frames()
        render(targets, drag_count)
    else:
        targets, responses = capture_frames()
        drag_count = round(3.5 * FPS) + 1
        render(targets, drag_count)
    path = embed()
    metadata = dict(
        version='viewport-smooth-cursor-paced-35s',
        duration_seconds=DURATION,
        fps=FPS,
        gif_fps=25,
        interface='Actual current workbench frames',
        sample_id='refocus',
        cursor='Scripted smooth motion and four click cues synced to pitch pacing',
        click_times_seconds=[5.8, 17.8, 23.6, 28.9],
        slider_drag_seconds=[DRAG_START, round(DRAG_START + DRAG_DURATION, 2)],
        native_slider_frames=drag_count,
        api_capture_count=len(responses),
        photo_scores=[100 * c['active_quality']['capture_quality_index'] for c in responses[-1]['captures']],
        model_scores=[c['disease']['score'] for c in responses[-1]['captures']],
        frontend_sha256={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (ROOT / 'app/static').glob('*')
            if p.name in ['index.html', 'app.js', 'workbench.js', 'workbench.css']
        },
        deck=str(path.relative_to(ROOT)),
    )
    (OUT / 'provenance.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    print(path, flush=True)


if __name__ == '__main__':
    main()
