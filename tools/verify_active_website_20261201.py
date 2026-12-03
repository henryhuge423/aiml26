"""Check portable and served web demos plus automatic uploads without expert input."""
import csv
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.build/active_capture_20261201'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        context=browser.new_context(viewport={'width':1440,'height':1000})
        page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
        for mode,url in [('served','http://127.0.0.1:8000'),('portable',(ROOT/'site/index.html').as_uri())]:
            page.goto(url,wait_until='networkidle')
            assert page.locator('#case-select option').count()==3
            page.locator('#advance').click();assert page.locator('#analysis-content').is_visible()
            page.locator('#advance').click();assert page.locator('.action-row').count()==3
            page.locator('#demo').screenshot(path=str(OUT/f'website-demo-{mode}.png'))
            page.locator('#advance').click();assert page.locator('#replay-result').is_visible()
            page.locator('#comparison-slider').evaluate("el => { el.value='65'; el.dispatchEvent(new Event('input',{bubbles:true})); }")
            assert '35%' in page.locator('#before-image').get_attribute('style')
            if mode=='served':
                page.screenshot(path=str(OUT/'website-desktop.png'),full_page=True)
        with (ROOT/'runs/capture_disc_20261130/coordinator-key.csv').open(encoding='utf-8') as stream:
            pairs=list(csv.DictReader(stream))
        paths={row['reference_grade']:ROOT/'data/review/capture-disc-20261130/images'/(row['image_id']+'.png') for row in pairs if row['source']=='Real Fundus' and row['pair_id']=='00002'}
        page.goto('http://127.0.0.1:8000/capture',wait_until='networkidle')
        page.locator('input[name=subject]').fill('ACTIVE-DEMO')
        page.locator('#metadata button').click();page.locator('#session-bar').wait_for(state='visible')
        responses=[]
        for i,grade in enumerate(('low','high','low')):
            if i:page.locator('#capture-action').select_option('refocus')
            with page.expect_response(lambda r:r.url.endswith('/captures') and r.request.method=='POST',timeout=120000) as response:
                page.locator('#image-input').set_input_files(str(paths[grade]))
            assert response.value.status==200,response.value.text()
            responses.append(response.value.json())
            page.locator('#busy').wait_for(state='hidden')
            assert page.locator('#decision-result').is_visible()
        assert len(responses[-1]['captures'])==3 and responses[-1]['decision']['best_capture_index']==1
        assert not any(e['event']=='operator_readability' for e in responses[-1]['events'])
        page.screenshot(path=str(OUT/'workbench-active.png'),full_page=True)
        with page.expect_response(lambda r:r.url.endswith('/finish')) as finish:page.locator('#finish').click()
        record=finish.value.json();assert record['closed']
        page.reload(wait_until='networkidle');assert page.locator('#heading').inner_text()=='采集记录已完成'
        with page.expect_download() as download:page.locator('#export').click()
        download.value.save_as(str(OUT/'active-session.json'))
        mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        mp=mobile.new_page();mp.on('pageerror',lambda error:errors.append(str(error)))
        mp.goto('http://127.0.0.1:8000',wait_until='networkidle')
        assert mp.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),mp.evaluate('document.documentElement.scrollWidth')
        mp.locator('#advance').click();mp.locator('#advance').click()
        mp.screenshot(path=str(OUT/'website-mobile.png'),full_page=True)
        assert not errors,errors
        result=dict(status='passed',portable_file_demo=True,served_demo=True,demo_cases=3,action_cards=3,
            automatic_screening_without_ratings=True,three_captures=True,better_second_capture_retained=True,
            persistent_reload=True,json_export=True,mobile_horizontal_overflow=False,browser_errors=errors)
        (ROOT/'runs/active_capture_20261201/browser-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(json.dumps(result,indent=2));browser.close()


if __name__=='__main__':main()
