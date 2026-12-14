"""Read public shares in an isolated browser. No user profile or cookies."""
from pathlib import Path
import hashlib, re, time, threading
from urllib.parse import urlsplit
import records

reader = threading.BoundedSemaphore(1)


def source(value, public=False):
    pattern = 'share' if public else '(?:share|a/chat/s)'
    if not isinstance(value, str) or not re.fullmatch(r'https://chat\.deepseek\.com/'+pattern+r'/[\w-]{6,128}/?', value, re.ASCII):
        raise ValueError('请粘贴完整的 DeepSeek 分享链接')
    return value.rstrip('/')


def preview(value):
    url = source(value, True)
    try:
        from playwright.sync_api import sync_playwright, Error
    except ImportError:
        raise ValueError('请先在设置中安装分享读取组件，或使用浏览器扩展')
    if not reader.acquire(False):
        raise ValueError('正在读取另一条分享，请稍后再试')
    try:
        js = (Path(__file__).parents[1]/'connector/read.js').read_text('utf-8-sig')
        with sync_playwright() as pw:
            for channel in ['msedge', 'chrome', None]:
                try:
                    browser = pw.chromium.launch(channel=channel, timeout=8000)
                    break
                except Error:
                    continue
            else:
                raise ValueError('未找到可用的 Edge 或 Chrome，请使用扩展收录')
            page = browser.new_page(service_workers='block',accept_downloads=False)
            def route(r):
                req = r.request
                host = urlsplit(req.url).hostname or ''
                allowed = host == 'deepseek.com' or host.endswith('.deepseek.com')
                if (not allowed or not req.url.startswith('https://') or
                    req.resource_type in ('image','media','font') or
                    (req.is_navigation_request() and req.url.rstrip('/') != url)):
                    return r.abort()
                r.continue_()
            page.context.route('**/*', route)
            page.goto(url, wait_until='domcontentloaded',timeout=18000)
            page.wait_for_selector('.ds-assistant-message-main-content',timeout=12000)
            page.wait_for_timeout(800)
            turns = page.evaluate('('+js+')()')
            browser.close()
            return dict(source=url,turns=validate(turns))
    except Error:
        raise ValueError('未能读取分享。请检查链接、网络或改用浏览器扩展。')
    finally:
        reader.release()


def validate(turns):
    if not isinstance(turns,list) or not 1 <= len(turns) <= 500:
        raise ValueError('未找到完整问答，或对话超过 500 轮')
    clean=[]
    for turn in turns:
        if not isinstance(turn,dict) or not all(isinstance(turn.get(k),str) for k in ('question','answer')) or not turn['answer'].strip():
            raise ValueError('问答格式不完整')
        clean.append(dict(question=turn['question'].strip(),answer=turn['answer'].strip()))
    if sum(len(t['question'])+len(t['answer']) for t in clean)>1000000:
        raise ValueError('对话过长，请分段分享')
    return clean


def collect(folder,data):
    url=source(data.get('source'))
    incoming=validate(data.get('turns'))
    pin=data.get('pin') or ''
    if pin and (not isinstance(pin,str) or not re.fullmatch('[0-9a-f]{32}',pin) or not (folder/(pin+'.png')).is_file()):
        raise ValueError('关联贴图已不存在，请重新选择')
    key=hashlib.sha256(url.encode()).hexdigest()[:32]
    path=folder/(key+'.json')
    thread=records.load(path) if path.exists() else dict(id=key,source=url,created=time.time(),turns=[])
    previous=[t for t in thread['turns'] if t.get('route')=='deepseek-web']
    if thread.get('source')!=url or len(incoming)<len(previous):
        raise ValueError('内容不完整，已保留原记录')
    changed=False
    for i,old in enumerate(previous):
        new=incoming[i]
        if old['question']!=new['question'] or old['answer']!=new['answer']:
            if i!=len(previous)-1 or old['question']!=new['question'] or not new['answer'].startswith(old['answer']):
                raise ValueError('历史问答有变化，已保留原记录，请改用新的分享链接')
            changed=True
            old.update(new)
    for turn in incoming[len(previous):]:
        thread['turns'].append(dict(**turn,created=time.time(),route='deepseek-web'))
    added=len(incoming)-len(previous)
    if pin and thread.get('pin')!=pin:
        thread['pin']=pin
        changed=True
    if changed or added:
        records.write(path,thread)
    return dict(id=key,added=added,updated=changed)
