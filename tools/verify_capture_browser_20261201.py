"""Exercise the browser workflow with real replay images; ratings here are UI fixtures."""
import csv
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.build/capture_20261201'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    with (ROOT/'runs/capture_disc_20261130/coordinator-key.csv').open(encoding='utf-8') as stream:
        key=list(csv.DictReader(stream))
    selected=[r for r in key if r['source']=='Real Fundus' and r['pair_id']=='00001']
    paths={r['reference_grade']:ROOT/'data/review/capture-disc-20261130/images'/(r['image_id']+'.png') for r in selected}
    errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        context=browser.new_context(viewport={'width':1440,'height':1040},device_scale_factor=1)
        page=context.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto('http://127.0.0.1:8000',wait_until='networkidle')
        page.screenshot(path=str(OUT/'frontend-start.png'),full_page=True)
        page.locator('input[name=subject]').fill('DEMO-UI-001')
        page.locator('input[name=device]').fill('演示设备')
        page.locator('input[name=operator]').fill('流程测试')
        page.locator('#metadata button').click()
        page.locator('#session-bar').wait_for(state='visible')
        with page.expect_response(lambda r:r.url.endswith('/captures') and r.request.method=='POST',timeout=120000) as first:
            page.locator('#image-input').set_input_files(str(paths['low']))
        assert first.value.status==200,first.value.text()
        first_record=first.value.json()
        page.locator('.photo-card').wait_for(state='visible')
        page.locator('#busy').wait_for(state='hidden')
        page.screenshot(path=str(OUT/'frontend-first.png'),full_page=True)
        page.locator('#capture-action').select_option('refocus')
        page.locator('#capture-note').fill('浏览器流程测试；照片为已有实拍对，非现场指导重拍')
        with page.expect_response(lambda r:r.url.endswith('/captures') and r.request.method=='POST',timeout=120000) as second:
            page.locator('#image-input').set_input_files(str(paths['high']))
        assert second.value.status==200,second.value.text()
        second_record=second.value.json()
        page.wait_for_function("document.querySelectorAll('.photo-card').length===2")
        page.locator('#busy').wait_for(state='hidden')
        page.screenshot(path=str(OUT/'frontend-retake.png'),full_page=True)
        for name in ('disc_complete','superior_rim','inferior_rim','cup_boundary'):
            page.locator(f'#ratings select[name={name}]').select_option('Y')
        with page.expect_response(lambda r:'/ratings/' in r.url and r.request.method=='PUT') as rating:
            page.locator('#ratings button').click()
        assert rating.value.status==200
        page.locator('#busy').wait_for(state='hidden')
        assert page.locator('#decision-result').is_visible()
        with page.expect_response(lambda r:r.url.endswith('/finish')) as finish:
            page.locator('#finish').click()
        record=finish.value.json()
        assert record['closed'] and len(record['captures'])==2
        page.locator('#busy').wait_for(state='hidden')
        page.screenshot(path=str(OUT/'frontend-complete.png'),full_page=True)
        page.reload(wait_until='networkidle')
        assert page.locator('#heading').inner_text()=='采集记录已完成'
        with page.expect_download() as download:
            page.locator('#export').click()
        download.value.save_as(str(OUT/'browser-session.json'))
        mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        mp=mobile.new_page();mp.goto('http://127.0.0.1:8000',wait_until='networkidle')
        assert mp.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        mp.screenshot(path=str(OUT/'frontend-mobile.png'),full_page=True)
        assert not errors,errors
        result=dict(status='passed',browser='Chromium',first_capture=first_record['decision'],
            after_retake=second_record['decision'],closed=record['closed'],retakes=1,
            persistent_reload=True,json_export=True,mobile_horizontal_overflow=False,page_errors=errors,
            rating_source='all-Y UI test fixture; not expert ratings or a clinical evaluation',session_id=record['id'])
        (ROOT/'runs/capture_20261201/browser-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(result,ensure_ascii=False,indent=2))
        browser.close()


if __name__=='__main__':main()
