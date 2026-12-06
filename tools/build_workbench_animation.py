"""Animate real workbench frames with smooth cursor motion and actual model outputs."""
from pathlib import Path
import hashlib
import io
import json
import math
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFilter
from playwright.sync_api import sync_playwright
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/presentation/demo'
BUILD = ROOT / '.build/workbench-animation-20261206'
W, H, FPS, DURATION = 1600, 680, 60, 25


def ease(value):
    value = max(0, min(1, value))
    return value * value * (3 - 2 * value)


def slider_value(t):
    if t < 18.8: return 50
    if t < 19.7: return 50 + 25 * ease((t - 18.8) / .9)
    if t < 21: return 75 - 45 * ease((t - 19.7) / 1.3)
    if t < 22.3: return 30 + 20 * ease((t - 21) / 1.3)
    return 50


def capture_frames():
    targets, responses, errors = {}, [], []
    native = BUILD / 'native'
    native.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width':1440,'height':900})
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
                targets[selector] = dict(x=(r['x'] - bounds['x']) * scale + offset[0],
                    y=(r['y'] - bounds['y']) * scale + offset[1], width=r['width'] * scale,
                    height=r['height'] * scale)
            return canvas
        def hold_response(route):
            response = route.fetch(timeout=120000)
            assert response.status == 200, response.text()
            responses.append(response.json())
            # Capture the real pending state while the real API response is held.
            shot('busy-first' if len(responses)==1 else 'busy-second')
            route.fulfill(response=response)
        page.route('**/api/sessions/*/captures', hold_response)
        page.goto('http://127.0.0.1:8011/capture?lang=en',wait_until='networkidle')
        page.wait_for_function("!document.getElementById('run-sample').disabled")
        page.wait_for_function("document.getElementById('viewer-image').complete")
        shot('first', ['#run-sample'])
        page.locator('#run-sample').click()
        page.locator('#guidance-pane').wait_for(timeout=120000)
        page.locator('#busy').wait_for(state='hidden')
        shot('guidance', ['#prepare-retake','#action-scores .best'])
        page.locator('#prepare-retake').click()
        shot('retake', ['#run-retake'])
        page.locator('#run-retake').click()
        page.locator('#result-pane').wait_for(timeout=120000)
        page.locator('#busy').wait_for(state='hidden')
        shot('result', ['#comparison-slider'])
        for i in range(round(3.5 * FPS) + 1):
            t = 18.8 + i / FPS
            value = round(slider_value(t), 1)
            page.locator('#comparison-slider').evaluate('(node,value)=>{node.value=value;node.dispatchEvent(new Event("input",{bubbles:true}));}', value)
            shot(f'drag-{i:03d}')
        page.locator('#comparison-slider').evaluate('node=>{node.value=50;node.dispatchEvent(new Event("input",{bubbles:true}));}')
        shot('result')
        for language in ['en','zh']:
            page.locator(f'[data-language="{language}"]').click()
            page.screenshot(path=str(OUT/f'frontend-result.{language}.png'))
        browser.close()
    assert len(responses)==2 and not errors
    (BUILD/'capture-data.json').write_text(json.dumps(dict(targets=targets,responses=responses,browser_errors=errors),indent=2)+'\n',encoding='utf-8')
    return targets, responses


def cursor_image():
    image = Image.new('RGBA',(108,138),(0,0,0,0))
    draw = ImageDraw.Draw(image)
    points=[(9,6),(9,102),(34,80),(55,127),(75,117),(55,76),(96,76)]
    draw.polygon(points,fill='white')
    draw.line(points+[points[0]],fill='#17392d',width=6,joint='curve')
    return image.resize((36,46),Image.Resampling.LANCZOS)


def render(targets):
    native=BUILD/'native'
    states={name:Image.open(native/f'{name}.png').convert('RGB') for name in ['first','busy-first','guidance','retake','busy-second','result']}
    def center(selector):
        r=targets[selector]
        return r['x']+r['width']/2,r['y']+r['height']/2
    first, prepare, retake=center('#run-sample'),center('#prepare-retake'),center('#run-retake')
    suggestion=center('#action-scores .best')
    slider=targets['#comparison-slider']
    def knob(value): return slider['x']+9+(slider['width']-18)*value/100,slider['y']+slider['height']/2
    movements=[(.6,2.6,(W-85,H-65),first),(4.7,5.8,first,suggestion),
        (9.2,10.4,suggestion,prepare),(12.0,14.7,prepare,retake),(17.1,18.7,retake,knob(50)),
        (22.5,23.5,knob(50),(W-55,H-45))]
    clicks=[3.0,10.8,15.25,18.8]
    transitions=[(3.15,.18,'first','busy-first'),(4.0,.3,'busy-first','guidance'),
        (10.95,.3,'guidance','retake'),(15.4,.18,'retake','busy-second'),(16.05,.3,'busy-second','result')]
    pointer=cursor_image()
    ffmpeg=shutil.which('ffmpeg')
    encoder=subprocess.Popen([ffmpeg,'-y','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
        '-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-crf','18','-preset','medium',
        '-pix_fmt','yuv420p','-movflags','+faststart',str(OUT/'eye-sentinel-flow.mp4')],stdin=subprocess.PIPE)
    keyframes={int(2*FPS):'01-first-input.png',int(7*FPS):'02-guidance.png',int(13.5*FPS):'03-second-input.png',int(24.5*FPS):'04-result.png'}
    try:
        for frame in range(FPS*DURATION):
            t=frame/FPS
            name='first' if t<3.15 else 'busy-first' if t<4 else 'guidance' if t<10.95 else 'retake' if t<15.4 else 'busy-second' if t<16.05 else 'result'
            canvas=states[name].copy()
            for start,length,before,after in transitions:
                if start<=t<start+length:
                    canvas=Image.blend(states[before],states[after],ease((t-start)/length))
            if 18.8<=t<=22.3:
                index=round((t-18.8)*FPS)
                canvas=Image.open(native/f'drag-{index:03d}.png').convert('RGB')
            x,y=movements[0][2]
            for start,end,a,b in movements:
                if t>=end: x,y=b
                elif t>=start:
                    q=ease((t-start)/(end-start));x,y=a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q
            if 18.8<=t<=22.3: x,y=knob(slider_value(t))
            for click in clicks:
                progress=(t-click)/.38
                if 0<=progress<=1:
                    ring=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ring)
                    radius=8+24*ease(progress)
                    d.ellipse((x-radius,y-radius,x+radius,y+radius),outline=(94,150,90,round(190*(1-progress))),width=3)
                    canvas.paste(ring,(0,0),ring)
            if t>.3:
                shadow=Image.new('RGBA',pointer.size,(0,0,0,0));shadow.putalpha(pointer.getchannel('A').point(lambda v:round(v*.2)));shadow=shadow.filter(ImageFilter.GaussianBlur(2))
                canvas.paste(shadow,(round(x)+1,round(y)+2),shadow)
                canvas.paste(pointer,(round(x)-3,round(y)-2),pointer)
            if frame in keyframes: canvas.save(OUT/keyframes[frame])
            encoder.stdin.write(canvas.tobytes())
            if frame%(FPS*5)==0: print('Rendered',int(t),'/',DURATION,'seconds',flush=True)
    finally:
        encoder.stdin.close()
        assert encoder.wait()==0
    subprocess.run([ffmpeg,'-y','-hide_banner','-loglevel','error','-i',str(OUT/'eye-sentinel-flow.mp4'),'-filter_complex',
        'fps=25,scale=1120:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a',
        '-loop','0',str(OUT/'eye-sentinel-flow.gif')],check=True)
    contact=Image.new('RGB',(1600,720),'#f7f5ee')
    for i,name in enumerate(keyframes.values()):
        image=Image.open(OUT/name).resize((800,340),Image.Resampling.LANCZOS)
        contact.paste(image,((i%2)*800,(i//2)*360))
    contact.save(OUT/'contact-sheet.jpg',quality=95)
    states['result'].save(OUT/'poster.png')


def embed():
    deck=Presentation(ROOT/'docs/presentation/Group11_eye_finalpresentation_original_style.pptx')
    slide=deck.slides[3]
    old=next(s for s in slide.shapes if s.shape_type==13)
    left,top,width=old.left,old.top,old.width
    old._element.getparent().remove(old._element)
    movie=slide.shapes.add_movie(str(OUT/'eye-sentinel-flow.mp4'),left,top,width,round(width*H/W),poster_frame_image=str(OUT/'poster.png'),mime_type='video/mp4')
    movie.name='Smooth workbench workflow with cursor'
    for shape in slide.shapes:
        if shape.name=='Demo action': shape.text_frame.paragraphs[0].runs[0].text='The workbench suggests refocusing, then screens the selected photo'
        elif shape.name=='Demo evidence scope': shape.text_frame.paragraphs[0].runs[0].text='Real Fundus same-eye sample / Workflow animation using actual workbench outputs'
    slide.notes_slide.notes_text_frame.text='''Presenter and timing
1:40-2:05 (25 seconds) | Method demo

Script
We select the real two-photo sample. The first photo scores 11.6 for photo selection.
The workbench suggests refocusing, with an expected local-detail gain of 7.4 points.
We analyze the existing second photo of this eye. The system keeps it, scoring 86.2.
Its robust screening score is 0.001 and the disposition is routine follow-up.

Playback
The 25-second animation starts automatically, plays once, and holds the result.
The cursor clicks the real first-analysis, add-photo and second-analysis controls,
then drags the real comparison slider. No live browser switching is needed.

Evidence and animation scope
This is a paced workflow animation assembled from actual current workbench frames,
real API outputs, and scripted cursor movement; it is not an unedited screen recording.
The interface, buttons and displayed data match the running application. Transitions
and reading holds are controlled for presentation. The native comparison frames are
captured from the real slider. The same-eye photos already existed; the second input
is a routine sample replay and does not establish the effect of the suggested refocus.
The first robust score is 0.123, initially in specialist review. The second is 0.001,
with routine follow-up. The frozen research cutoff is 0.735, and scores are not
population disease probabilities. Slide 5 and Slide 6 retain their separate evaluations.

Rebuild
python tools/build_workbench_animation.py (local workbench on port 8011).
Actual source captures and API responses: .build/workbench-animation-20261206/.
'''
    path=ROOT/'docs/presentation/Group11_eye_finalpresentation_original_style_animated.pptx'
    deck.save(path)
    import win32com.client
    powerpoint=win32com.client.Dispatch('PowerPoint.Application')
    actual=powerpoint.Presentations.Open(str(path),0,0,0)
    try:
        animation=next(s for s in actual.Slides(4).Shapes if s.Type==16).AnimationSettings
        animation.Animate=-1;animation.AdvanceMode=2;animation.AdvanceTime=0;animation.AnimationOrder=1
        animation.PlaySettings.PlayOnEntry=-1;animation.PlaySettings.LoopUntilStopped=0
        animation.PlaySettings.HideWhileNotPlaying=0;animation.PlaySettings.RewindMovie=0
        actual.Save();actual.SaveAs(str(path.with_suffix('.pdf')),32)
    finally: actual.Close()
    return path


def main():
    OUT.mkdir(parents=True,exist_ok=True);BUILD.mkdir(parents=True,exist_ok=True)
    targets,responses=capture_frames()
    render(targets)
    path=embed()
    metadata=dict(version='viewport-smooth-cursor',duration_seconds=DURATION,fps=FPS,gif_fps=25,
        interface='Actual current workbench frames',sample_id='refocus',cursor='Scripted smooth motion and four click cues',
        native_slider_frames=211,api_capture_count=len(responses),
        photo_scores=[100*c['active_quality']['capture_quality_index'] for c in responses[-1]['captures']],
        model_scores=[c['disease']['score'] for c in responses[-1]['captures']],
        frontend_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'app/static').glob('*')
            if p.name in ['index.html','app.js','workbench.js','workbench.css']},deck=str(path.relative_to(ROOT)))
    (OUT/'provenance.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
    print(path,flush=True)


if __name__=='__main__': main()
