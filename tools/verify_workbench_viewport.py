"""Check that desktop workflow steps fit the browser viewport without clipping."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.build/workbench-viewport-20261206'


def check(page, label):
    page.wait_for_timeout(120)
    result = page.evaluate('''() => {
      const board=document.getElementById('workbench-board').getBoundingClientRect();
      const controls=Array.from(document.querySelectorAll('.analysis-panel button,.analysis-panel input,.analysis-panel select,.export-actions a'))
        .filter(e=>e.getClientRects().length && !e.closest('details:not([open])') && getComputedStyle(e).visibility!=='hidden' && e.type!=='file')
        .map(e=>({id:e.id || e.name || e.textContent.slice(0,30),bottom:e.getBoundingClientRect().bottom}));
      return {viewport:[innerWidth,innerHeight],bodyHeight:document.documentElement.scrollHeight,
        boardBottom:board.bottom,controls,scale:document.body.dataset.panelScale};
    }''')
    assert result['bodyHeight'] <= result['viewport'][1] + 1, (label, result)
    assert result['boardBottom'] <= result['viewport'][1], (label, result)
    assert all(c['bottom'] <= result['boardBottom'] + 1 for c in result['controls']), (label, result)
    return dict(label=label, **result)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    results, errors = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width':1440,'height':900})
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto('http://127.0.0.1:8011/capture?lang=en', wait_until='networkidle')
        page.wait_for_function("!document.getElementById('run-sample').disabled")
        sizes=[(1920,1080),(1440,900),(1366,768),(1280,720),(1024,768)]
        for w,h in sizes:
            page.set_viewport_size({'width':w,'height':h})
            results.append(check(page,f'input-{w}x{h}'))
        page.set_viewport_size({'width':1440,'height':900})
        page.locator('#run-sample').click()
        page.locator('#guidance-pane').wait_for()
        page.locator('#busy').wait_for(state='hidden')
        for lang in ['en','zh']:
            page.locator(f'[data-language="{lang}"]').click()
            for w,h in sizes:
                page.set_viewport_size({'width':w,'height':h})
                results.append(check(page,f'guidance-{lang}-{w}x{h}'))
        page.locator('#prepare-retake').click()
        for w,h in sizes:
            page.set_viewport_size({'width':w,'height':h})
            results.append(check(page,f'retake-{w}x{h}'))
        page.set_viewport_size({'width':1440,'height':900})
        page.locator('#run-retake').click()
        page.locator('#result-pane').wait_for()
        page.locator('#busy').wait_for(state='hidden')
        for lang in ['en','zh']:
            page.locator(f'[data-language="{lang}"]').click()
            for w,h in sizes:
                page.set_viewport_size({'width':w,'height':h})
                results.append(check(page,f'result-{lang}-{w}x{h}'))
                if (w,h)==(1280,720): page.screenshot(path=str(OUT/f'result-{lang}-1280x720.png'))
        page.set_viewport_size({'width':1440,'height':900})
        page.locator('.technical-details>summary').click()
        assert page.evaluate('document.documentElement.scrollHeight <= innerHeight + 1')
        page.locator('.technical-details>summary').click()
        assert not errors, errors
        browser.close()
    (OUT/'verification.json').write_text(json.dumps(dict(status='passed',checks=results,browser_errors=errors),indent=2)+'\n',encoding='utf-8')
    print('Passed',len(results),'viewport and workflow checks',flush=True)


if __name__=='__main__': main()
