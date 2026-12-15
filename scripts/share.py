"""Standalone public course endpoint. Never route requests through the desktop handler."""
import argparse
import json
import re
import secrets
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from flask import Flask, abort, redirect, request, send_file, session
import knowledge
import practice
import reading
import records
import study
import views
import workbench
from export_public import BOOKS

HERE = Path(__file__).resolve().parent


def pick(row, names):
    return {k: row[k] for k in names.split() if k in row}


def snapshot(source):
    original = records.load(source/'course.json')
    book = pick(original, 'title paths')
    book['topics'] = []
    for t in original['topics']:
        topic = pick(t, 'id chapter title body summary pages source sha256 links evidence card')
        topic['questions'] = [pick(q, 'id stem answer options integer origin hint explain probe page basis topics basis_sha256 source angle multi parts basis_source sha256 aliases')
                              for q in t['questions'] if q['origin']=='AI生成' and not q.get('request_id')]
        book['topics'].append(topic)
    raw = json.dumps(book, ensure_ascii=False)
    manifest = []
    for item in records.load(source/'manifest.json'):
        name = item['source']
        if json.dumps(name, ensure_ascii=False) not in raw:
            continue
        label = next((v for k,v in BOOKS.items() if name.startswith(k)),None)
        if not label:
            raise ValueError('存在未登记的课程来源，请先核对公开书名。')
        raw = raw.replace(name, label)
        manifest.append(dict(source=label, units=item['units'], sha256=item['sha256']))
    if re.search(r'(?i)[a-z]:(?:\\\\|/)|localhost|127\.0\.0\.1|z-library|\.docx|\.txt|\.pdf|@\w+\.com', raw):
        raise ValueError('请先复核课程中的文件名或地址')
    book = json.loads(raw)
    study.validate(book, manifest)
    return book, manifest


def public_page(html):
    doc = BeautifulSoup(html, 'html.parser')
    for form in doc.select('section > form[action="/followup"], section > form[action="/generate"]'):
        if form['action']=='/followup' or form.find('select'):
            form.parent.decompose()
    for tag in doc.select('#edit,form[action="/generate"],form[action="/followup"],button[value="ask"],button[value="summarize"]'):
        tag.decompose()
    for tag in doc.select('button[value="lock"]'):
        tag['hidden'] = ''
        tag['disabled'] = ''
    for tag in doc.select('a[href]'):
        url = tag['href']
        if url == '/':
            tag.decompose()
        elif url.startswith('/read/'):
            tag.replace_with(tag.get_text().replace(' ↗',''))
        elif url.startswith(('/import','/journal','/confirm','/subjects','/chapter.md')) or url in ('/study?bank=original','/study?bank=adapted') or 'papers=' in url:
            tag.decompose()
    for tag in doc.select('label:has(input[value="capture"]),option[value="capture"]'):
        tag.decompose()
    for tag in doc.select('.assessment small, .practice > small'):
        if '即可申请三题测评' in tag.get_text() or '宿主 Agent 出题' in tag.get_text():
            tag.decompose()
    for tag in doc.select('.assessment a'):
        if tag.string:
            tag.string = re.sub(' · 还差[0-9]+题开启测评', '', tag.string)
    for tag in doc.select('.attempt small'):
        if tag.string:
            tag.string = tag.string.replace('已讲评','参考解析').replace('等待 Agent','自行核对')
    for tag in doc.select('.exam summary'):
        if tag.string:
            tag.string = tag.string.replace('或告诉 Agent 卡在哪里','记录卡住的地方')
    for tag in doc.select('#workbench > small:first-child'):
        tag.string = 'SzLLM-Wiki · 共享课程'
    doc.body['data-course-id'] = session['visitor']
    notice = doc.new_tag('small')
    notice.string = '共享课程 · 仅开放 AI 练习。作答与批注暂存于分享者电脑，闲置 24 小时或服务结束后清理。请勿填写隐私信息。'
    doc.main.insert(0, notice)
    return str(doc)


def create(source, base, domain):
    book, manifest = snapshot(source)
    terms = reading.glossary(source,book['topics'])
    questions = {k:q for k,t,q in study.items(book)}
    app = Flask(__name__, static_folder=None)
    app.config.update(SECRET_KEY=secrets.token_hex(32), SESSION_COOKIE_SECURE=True,
                      SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_NAME='__Host-szll',
                      MAX_CONTENT_LENGTH=32000, TRUSTED_HOSTS=[domain,'127.0.0.1'])
    visitors = {}
    lock = threading.RLock()

    def expire(*, all_visitors=False):
        with lock:
            for sid,(folder,seen) in list(visitors.items()):
                if all_visitors or time.monotonic()-seen >= 86400:
                    folder.cleanup()
                    del visitors[sid]

    app.expire = expire

    def workspace():
        sid = session.get('visitor')
        if sid not in visitors:
            if request.method != 'GET':
                abort(403)
            if len(visitors)>=150:
                expire()
            if len(visitors)>=150:
                abort(503)
            sid = secrets.token_hex(20)
            session.update(visitor=sid, token=secrets.token_hex(24))
            folder = tempfile.TemporaryDirectory(dir=base)
            if terms:
                records.write(Path(folder.name)/'wiki'/'terms.json',terms)
            for name,data in [('course',book),('manifest',manifest)]:
                records.write(Path(folder.name)/(name+'.json'),data)
        else:
            folder = visitors[sid][0]
        visitors[sid] = folder,time.monotonic()
        return Path(folder.name)

    @app.after_request
    def headers(res):
        res.headers.update({'Cache-Control':'private, no-store','Referrer-Policy':'no-referrer',
            'X-Robots-Tag':'noindex','Content-Security-Policy':"default-src 'none'; img-src 'self' data:; script-src 'self'; connect-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"})
        return res

    @app.get('/<asset>')
    def assets(asset):
        if asset in ('icon32.png','icon128.png'):
            return send_file(HERE.parent/'connector'/asset)
        if asset in ('study.js','term-preview.js','position.js','books.svg'):
            return send_file(HERE/asset)
        abort(404)

    @app.get('/')
    def home():
        return redirect('/study')

    @app.get('/study')
    @app.get('/settings')
    @app.post('/layout')
    @app.post('/answer')
    @app.post('/annotate')
    def run():
        if request.method=='POST' and (request.headers.get('Origin')!='https://'+domain or
                not session.get('token') or request.form.get('token')!=session['token']):
            abort(403)
        with lock:
            root = workspace()
            token = session['token']
            get = lambda k: request.form.get(k,'')
            try:
                if request.path=='/study':
                    if request.args.get('q') and request.args['q'] not in questions:
                        abort(404)
                    return public_page(practice.practice(root,request.args.to_dict(flat=False),token))
                if request.path=='/settings':
                    return public_page(views.layout(workbench.panel(root,token,False),True))
                if request.path=='/layout':
                    workbench.update(root,request.form.to_dict(flat=False),None)
                    return redirect('/settings#workbench',303)
                if request.path=='/annotate':
                    if get('op') not in ('note','update','remove'):
                        abort(403)
                    if get('op')=='note' and get('style') not in ('高亮','下划线'):
                        abort(400)
                    if len(get('note'))+len(get('quote'))>4000 or sum(p.stat().st_size for p in root.rglob('*.json') if p.name!='course.json')>12000000:
                        abort(413)
                    return redirect(knowledge.mutate(root,get),303)
                if len(list((root/'attempts').glob('*.json')))>=600:
                    abort(429)
                key = get('key')
                if key not in questions:
                    abort(404)
                ident = study.submit(root,key,get('id'),request.form.getlist('answer'),
                    'unsure' if get('uncertain')=='1' else 'sure',get('note'),get('assisted')=='1')
                records.reply(root,ident,questions[key]['explain'],'参考解析')
                query = {k:get(k) for k in ('mode','bank','scope') if get(k)}
                return redirect('/study?'+urlencode(dict(result=ident,**query)),303)
            except (KeyError,ValueError,StopIteration,IndexError):
                abort(400)
    return app


if __name__=='__main__':
    from waitress import serve
    parser = argparse.ArgumentParser()
    parser.add_argument('course',type=Path)
    parser.add_argument('--domain',default='wiki.shizelengleng.site')
    parser.add_argument('--port',type=int,default=58119)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='szll-share-') as base:
        app = create(args.course,base,args.domain)
        def sweep():
            while True:
                time.sleep(60)
                app.expire()
        threading.Thread(target=sweep,daemon=True).start()
        try:
            serve(app,host='127.0.0.1',port=args.port,threads=4,connection_limit=48,max_request_body_size=32000)
        finally:
            app.expire(all_visitors=True)
