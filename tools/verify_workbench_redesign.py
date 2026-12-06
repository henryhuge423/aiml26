"""Exercise the redesigned browser UI against real local models and session APIs."""
from pathlib import Path
import argparse
import json
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".build/workbench-redesign-20261205"
BASE = "http://127.0.0.1:8011/capture?lang=en"


def capture_response(page, action):
    with page.expect_response(lambda r: r.url.endswith('/captures') and r.request.method == 'POST', timeout=120000) as response:
        action()
    assert response.value.status == 200, response.value.text()
    record = response.value.json()
    page.locator('#busy').wait_for(state='hidden', timeout=120000)
    return record


def screenshot(page, name):
    page.screenshot(path=str(OUT / name), full_page=True)
    print(name, flush=True)


def main():
    global OUT, BASE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default=BASE)
    parser.add_argument('--output', type=Path, default=OUT)
    args = parser.parse_args()
    BASE = args.base_url
    OUT = args.output.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
        page = context.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(BASE, wait_until='networkidle')
        page.wait_for_function("!document.getElementById('run-sample').disabled")
        assert page.locator('#sample-select').input_value() == 'refocus'
        assert page.locator('#viewer-state').inner_text() == 'Preview · not analyzed'
        screenshot(page, '01-first-input-en.png')
        first = capture_response(page, lambda: page.locator('#run-sample').click())
        assert page.locator('#guidance-pane').is_visible()
        assert page.locator('#guidance-title').inner_text() == 'Refocus'
        assert page.locator('#action-scores .best').count() == 1
        assert page.locator('#viewer-disc').is_visible()
        screenshot(page, '02-guidance-en.png')
        page.locator('#view-result').click()
        assert 'Queued for 10%' in page.locator('#triage-box').inner_text()
        page.locator('#result-retake').click()
        assert page.locator('#run-retake').is_visible()
        screenshot(page, '03-second-input-en.png')
        second = capture_response(page, lambda: page.locator('#run-retake').click())
        assert second['decision']['best_capture_index'] == 1
        assert page.locator('#result-pane').is_visible()
        assert page.locator('#comparison-slider').is_visible()
        assert 'Routine follow-up' in page.locator('#triage-box').inner_text()
        selected = second['captures'][1]
        assert page.locator('#score-after').inner_text() == f"{100 * selected['active_quality']['capture_quality_index']:.1f}"
        assert page.locator('#model-score').inner_text() == f"{selected['disease']['score']:.3f}"
        page.locator('#comparison-slider').fill('65')
        assert '35%' in page.locator('#viewer-image').get_attribute('style')
        page.locator('#photos .photo-card').nth(0).click()
        assert not page.locator('#comparison-slider').is_visible()
        assert page.locator('#model-score').inner_text() == f"{selected['disease']['score']:.3f}"
        page.locator('#toggle-comparison').click()
        page.locator('#comparison-slider').fill('50')
        screenshot(page, '04-result-en.png')
        page.locator('[data-language="zh"]').click()
        assert page.locator('#result-pane h2').inner_text() == '查看保留照片的结果'
        assert page.locator('#decision-result').inner_text() == '研究筛查：阴性'
        screenshot(page, '05-result-zh.png')
        page.locator('[data-language="en"]').click()
        with page.expect_response(lambda r: r.url.endswith('/finish') and r.request.method == 'POST') as response:
            page.locator('#finish').click()
        finished = response.value.json()
        assert finished['closed']
        page.locator('#busy').wait_for(state='hidden')
        page.reload(wait_until='networkidle')
        assert page.locator('#result-pane').is_visible()
        assert 'Session finished' in page.locator('#decision-title').inner_text()
        with page.expect_download() as download:
            page.locator('#export').click()
        download.value.save_as(str(OUT / 'sample-session.json'))
        assert json.loads((OUT / 'sample-session.json').read_text(encoding='utf-8'))['closed']
        mobile = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        mobile.add_init_script('localStorage.setItem("eye-sentinel-session", ' + json.dumps(second['id']) + ');')
        mobile_page = mobile.new_page()
        mobile_page.on('pageerror', lambda e: errors.append(str(e)))
        mobile_page.goto(BASE.replace('lang=en', 'lang=zh'), wait_until='networkidle')
        assert mobile_page.locator('#result-pane').is_visible()
        assert mobile_page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        screenshot(mobile_page, '06-mobile-zh.png')
        # Exercise the real file picker separately from the built-in sample.
        own = browser.new_context(viewport={'width': 1440, 'height': 900})
        upload = own.new_page()
        upload.on('pageerror', lambda e: errors.append(str(e)))
        upload.goto(BASE, wait_until='networkidle')
        upload.wait_for_function("!document.getElementById('run-sample').disabled")
        upload.locator('[data-input-mode="upload"]').click()
        upload.locator('input[name="subject"]').fill('UI-VERIFICATION-ONLY')
        upload.locator('#metadata button').click()
        upload.locator('#image-input').wait_for(state='attached')
        upload.wait_for_function("!document.getElementById('image-input').disabled")
        with upload.expect_response(lambda r: r.url.endswith('/captures') and r.request.method == 'POST') as invalid:
            upload.locator('#image-input').set_input_files({'name': 'invalid.png', 'mimeType': 'image/png', 'buffer': b'not an image'})
        assert invalid.value.status == 422
        upload.locator('#busy').wait_for(state='hidden')
        assert upload.locator('#first-input').is_visible()
        assert upload.locator('#viewer-empty').is_visible()
        assert upload.locator('#toast').is_visible()
        low = ROOT / 'app/static/workbench-samples/refocus.jpg'
        high = ROOT / 'app/static/workbench-samples/refocus-second.jpg'
        own_first = capture_response(upload, lambda: upload.locator('#image-input').set_input_files(str(low)))
        upload.locator('#prepare-retake').click()
        assert upload.locator('#image-input').is_disabled()
        upload.locator('#capture-action').select_option('refocus')
        own_second = capture_response(upload, lambda: upload.locator('#image-input').set_input_files(str(high)))
        assert own_second['captures'][1]['action'] == 'refocus'
        upload.locator('#result-retake').click()
        assert upload.locator('#image-input').is_disabled()
        upload.locator('#capture-action').select_option('routine')
        own_third = capture_response(upload, lambda: upload.locator('#image-input').set_input_files(str(low)))
        assert len(own_third['captures']) == 3 and own_third['decision']['best_capture_index'] == 1
        assert not upload.locator('#result-retake').is_visible()
        assert upload.locator('#viewer-tag-second').inner_text() == 'Retake 1'
        assert upload.locator('#score-after').inner_text() == f"{100 * own_third['captures'][1]['active_quality']['capture_quality_index']:.1f}"
        screenshot(upload, '07-three-captures-en.png')
        for sample_id, expected, name in [('referral', 'refer_clinical_exam', '08-referral-en.png'),
                                           ('ungradable', 'further_imaging_or_exam', '09-ungradable-en.png')]:
            extra = browser.new_context(viewport={'width': 1440, 'height': 900})
            case = extra.new_page()
            case.on('pageerror', lambda e: errors.append(str(e)))
            case.goto(BASE, wait_until='networkidle')
            case.wait_for_function("!document.getElementById('run-sample').disabled")
            case.locator('#sample-select').select_option(sample_id)
            record = capture_response(case, lambda: case.locator('#run-sample').click())
            assert record['decision']['triage']['disposition'] == expected
            if sample_id == 'ungradable':
                assert case.locator('#decision-result').inner_text() == 'Image ungradable'
                assert not case.locator('#screen-score').is_visible()
            else:
                assert case.locator('#decision-result').inner_text() == 'Research screen: positive'
            screenshot(case, name)
            extra.close()
        assert not errors, errors
        browser.close()
        result = dict(status='passed', real_sample_workflow=True, real_upload_workflow=True,
            manual_retake_action_required=True, invalid_file_recovery=True, better_second_photo_retained=True,
            retake_limit_enforced=True, first_screen_specialist_review=True, final_screen_routine_follow_up=True,
            comparison_slider=True, result_stays_with_selected_photo=True, bilingual=True,
            reload_and_json_export=True, mobile_horizontal_overflow=False, browser_errors=errors,
            positive_referral_and_ungradable_dispositions=True,
            photo_scores=[100 * c['active_quality']['capture_quality_index'] for c in second['captures']],
            model_scores=[c['disease']['score'] for c in second['captures']],
            scope='Browser and API workflow verification with existing research photos; not clinical evaluation')
        (OUT / 'verification.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
