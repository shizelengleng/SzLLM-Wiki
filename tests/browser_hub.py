"""Optional local Chrome regression for identical courses under one Hub."""
from pathlib import Path
import sys
import tempfile
import time
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import hub, study, workspace


def prepare(root):
    book = study.load(ROOT/'examples/stack-queue.json')
    topic = book['topics'][0]
    shape = dict(topic['questions'][0], options=[], multi=False, integer=False,
                 answer=['示例'], origin='AI生成')
    topic['questions'].extend([
        dict(shape, id='written-demo', stem='简述栈的特点'),
        dict(shape, id='parts-demo', stem='按顺序作答', parts=[
            dict(prompt=p, standard='示例', grading='agent') for p in ('第一问','第二问')
        ])
    ])
    workspace.run(root, 'init')
    for name in ('甲','乙'):
        out = Path(workspace.run(root,'create',name)['out'])
        workspace.write(out/'manifest.json', [dict(source=topic['source'],sha256=topic['sha256'],units=103)])
        from test_alignment import approve
        approve(out, [t['title'] for t in book['topics']])
        study.publish(out,book)
    return {q['id']:key for key,_,q in study.items(book)}


def check(page, root, keys):
    urls = {n:workspace.run(root,'serve',n)['url'] for n in ('甲','乙')}
    for ident in ('parts-demo','written-demo','top-four','order'):
        answers = page.locator('.exam [name=answer]')
        for i,name in enumerate(urls):
            page.goto(urls[name]+'?q='+keys[ident])
            if ident=='order':
                assert not page.locator('.exam [name=answer]:checked').count()
                answers.nth(i).check()
            else:
                assert answers.last.input_value()==''
                answers.last.fill(name)
        for i,name in enumerate(urls):
            page.goto(urls[name]+'?q='+keys[ident])
            page.reload()
            if ident=='order':
                assert answers.nth(i).is_checked()
            else:
                assert answers.last.input_value()==name
                if ident=='parts-demo':
                    assert answers.first.input_value()==''
    link = page.locator('.exam a[href*="/read/"]').first
    page.route('**/read/**',lambda route:route.fulfill(content_type='text/html; charset=utf-8',body='<pre>乙课原文</pre>'))
    link.click()
    assert page.locator('.peek pre').inner_text()=='乙课原文'
    page.wait_for_selector('.peek')
    assert page.locator('.peek a').get_attribute('href').startswith(urls['乙'][:-5]+'read/')
    page.locator('.peek button').click()
    assert answers.nth(1).is_checked()
    page.unroute('**/read/**')
    page.route('**/read/**',lambda route:route.abort())
    link.click()
    page.get_by_text('该原页暂时无法预览',exact=False).wait_for()
    page.locator('.peek button').click()
    assert answers.nth(1).is_checked()
    page.unroute('**/read/**')
    page.click('.exam button[name=confidence]')
    page.wait_for_selector('[data-completed]')
    assert not study.history(root/'subjects/甲/converted')
    assert len(study.history(root/'subjects/乙/converted'))==1
    page.goto(urls['甲']+'?q='+keys['order'])
    assert answers.first.is_checked()
    topic=study.load(root/'subjects/甲/converted/course.json')['topics'][0]['id']
    page.goto(urls['甲']+'?topic='+topic)
    page.locator('#content').evaluate("""node=>{
      const walker=document.createTreeWalker(node,NodeFilter.SHOW_TEXT)
      while(walker.nextNode()){
        const t=walker.currentNode
        if(t.data.trim().length<4)continue
        const range=document.createRange()
        range.selectNodeContents(t)
        getSelection().removeAllRanges()
        getSelection().addRange(range)
        break
      }
    }""")
    page.click('.note-action')
    page.fill('.note-popup textarea[name=note]','浮窗保存')
    page.click('.note-popup button[value=note]')
    page.wait_for_selector('.note-popup',state='hidden')
    page.click('#notes summary')
    note=page.locator('#notes textarea[name=note]').first
    note.fill('未提交的笔记')
    page.reload()
    assert note.input_value()=='未提交的笔记'


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        root = Path(tmp).resolve()
        keys = prepare(root)
        browser = pw.chromium.launch(channel='chrome', args=['--no-proxy-server'])
        try:
            page = browser.new_page()
            page.set_default_timeout(5000)
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            check(page,root,keys)
            assert not errors,errors
        finally:
            browser.close()
            hub.control(root,'stop')
            time.sleep(.5)
