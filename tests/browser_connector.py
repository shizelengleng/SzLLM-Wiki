"""Optional offline Edge smoke test. Run from the extracted project root."""
from pathlib import Path
from playwright.sync_api import sync_playwright


def smoke():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge')
        page = browser.new_page()
        page.route('**/*', lambda route: route.fulfill(
            content_type='text/html', body='<textarea>Q</textarea><input type=file accept="image/png">'))
        page.goto('https://fixture.invalid/a/chat')
        page.evaluate('window.chrome.runtime={onMessage:{addListener:f=>window.fill=f}}')
        for name in ('prompt', 'draft', 'read'):
            page.add_script_tag(path=str(Path('connector') / (name+'.js')))
        result = page.evaluate("""() => new Promise(resolve => fill({
            op:'fill', explain:true, png:document.createElement('canvas').toDataURL()
        }, {}, resolve))""")
        assert 'message' in result, result
        assert page.evaluate("""() => document.querySelector('textarea').value===studyExplainPrompt+'Q'
            && document.querySelector('input').files[0].type==='image/png'""")
        page.locator('button').first.click()
        assert page.locator('textarea').input_value() == 'Q'
        page.set_content('<div class="ds-message">Q</div><div class="ds-message">'
                         '<div class="ds-assistant-message-main-content"><button>copy</button>'
                         '<p>A</p></div></div>')
        assert page.evaluate('readStudyTurns()') == [dict(question='Q', answer='A')]
        browser.close()
        print('Connector mock passed')


if __name__ == '__main__':
    smoke()
