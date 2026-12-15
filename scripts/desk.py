import workbench, hashlib
import study, practice, catalog, pages, views, optional_env, threading
from urllib.parse import urlsplit, parse_qs, urlencode
lock = threading.Lock()
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from http.client import HTTPConnection
from html import escape
from pathlib import Path
import json, secrets, subprocess, sys, time, os


def do_import(server):
    try:
        from exam import ingest
        with lock:
            skip={}
            for group in catalog.plan(server.raw):
                if not group['supported']:
                    skip[group['ext']]='暂不支持此格式'
                elif group['missing']:
                    skip[group['ext']]='缺少组件，安装后可再次导入'
            result=ingest(server.raw,server.manifest.parent,skip=skip)
        ok=sum('error' not in r for r in result)
        cached=sum(bool(r.get('cached')) for r in result)
        server.progress=f'已导入 {ok} 份，其中 {cached} 份使用缓存。未导入 {len(result)-ok} 份。'
    except Exception as exc:
        server.progress=f'导入未完成，{exc}'


class Catalogue(BaseHTTPRequestHandler):
    def reply(self, body, mime='text/plain', attachment=None):
        if mime=='text/html' and self.server.workspace:
            link=f'<a class="subject-link" href="/subjects">{escape(self.server.raw.parent.name)} ▾</a>'
            body=body.replace('</a><nav>','</a>'+link+'<nav>',1)
        if mime=='text/html' and '</body>' in body:
            course=hashlib.sha256(str(self.server.manifest.resolve()).encode()).hexdigest()[:20]
            script=f'<script defer src="/capture.js" data-scope="{course}" data-course="{escape(self.server.raw.parent.name)}" data-key="{self.server.formkey}"></script>'
            if 'capture' not in workbench.current(self.server.manifest.parent):script=''
            body=body.replace('<body>',f'<body data-course-id="{course}">',1)
            body=body.replace('</body>',script+'</body>') if '</body>' in body else body+script
        data = body if isinstance(body,bytes) else body.encode('utf8')
        self.send_response(200)
        self.send_header('Content-Type', mime if mime.startswith('image/') else mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        if attachment:
            self.send_header('Content-Disposition', f'attachment; filename="{attachment}"')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'none'; img-src 'self'; script-src 'self'; connect-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}':
            return self.send_error(403)
        if self.path=='/health':
            return self.reply('studywiki')
        path=urlsplit(self.path)
        key=path.path.split('/')[-1]
        if path.path in ('/icon32.png', '/icon128.png'):
            asset = Path(__file__).resolve().parents[1] / 'connector' / path.path[1:]
            return self.reply(asset.read_bytes(), 'image/png')
        if path.path=='/journal' or path.path.startswith('/journal-image/'):
            import journal
            root=self.server.manifest.parent
            if path.path=='/journal':
                return self.reply(journal.page(root,parse_qs(path.query),self.server.formkey),'text/html')
            thread=next((t for t in journal.threads(root) if t['id']==key),None)
            image=journal.image(root,thread) if thread else None
            if image:return self.reply(image.read_bytes(),'image/png')
            return self.send_error(404)
        if path.path=='/chapter.md':
            import knowledge
            root = self.server.manifest.parent
            topic = parse_qs(path.query).get('topic', [''])[0]
            try:
                book = study.load(root / 'course.json')
                study.validate(book, study.load(self.server.manifest))
                chapter = knowledge.chapter_markdown(root, book, topic)
            except (OSError, ValueError, KeyError):
                return self.send_error(404)
            return self.reply(chapter, 'text/markdown', 'chapter.md')
        if path.path=='/term-preview.js':
            return self.reply(Path(__file__).with_name('term-preview.js').read_text('utf8'),'text/javascript')
        if path.path=='/position.js':
            return self.reply(Path(__file__).with_name('position.js').read_text('utf8'),'text/javascript')
        if path.path=='/capture.js':
            return self.reply(Path(__file__).with_name('capture.js').read_text('utf-8-sig'),'text/javascript')
        if path.path=='/study.js':
            return self.reply(Path(__file__).with_name('study.js').read_text('utf-8-sig'),'text/javascript')
        if path.path=='/study':
            try:
                return self.reply(practice.practice(self.server.manifest.parent,parse_qs(path.query),self.server.formkey),'text/html')
            except (ValueError,OSError,KeyError,StopIteration):
                return self.reply(views.layout('<h1>课程已更新</h1><p>请返回目录。若资料有变化，请让 Agent 复核知识页和题目出处。</p><a href="/">查看资料</a>'),'text/html')
        if path.path in ('/subjects','/import'):
            try:
                if path.path=='/subjects':
                    if not self.server.workspace:return self.send_error(404)
                    from workspace import manager
                    return self.reply(manager(self.server.raw,self.server.formkey),'text/html')
                return self.reply(views.import_page(self.server.raw,self.server.formkey,self.server.progress),'text/html')
            except (ValueError,OSError,KeyError) as exc:
                return self.reply(views.layout('<section>'+escape(str(exc))+'</section>'),'text/html')
        if path.path=='/settings':
            import workspace
            extra=workspace.preferences(self.server.raw,self.server.formkey,self.server.workspace)
            return self.reply(views.settings(workbench.panel(self.server.manifest.parent,self.server.formkey,self.server.workspace)+extra),'text/html')
        if path.path=='/confirm/'+key and key in optional_env.GROUPS:
            return self.reply(views.confirm(key,self.server.formkey),'text/html')
        manifest=self.server.manifest
        data=manifest.read_text('utf8') if manifest.exists() else '[]'
        if path.path=='/manifest.json':
            return self.reply(data,'application/json')
        if path.path=='/':
            return self.reply(views.home(json.loads(data),manifest.parent,parse_qs(path.query).get('q',[''])[0].strip()),'text/html')
        if path.path.startswith('/preview/'):
            try:
                params=parse_qs(path.query)
                record=json.loads(data)[int(key)]
                if params['v'][0]!=record['sha256']: return self.send_error(409)
                import office
                if Path(record['source']).suffix.lower() in office.FORMATS:
                    return self.reply(office.image(self.server.raw,manifest.parent,record,int(params['n'][0])),'image/png')
                row=pages.read_unit(self.server.raw,manifest.parent,record['source'],int(params['n'][0]))
                return self.reply(Path(row['preview']).read_bytes(),'image/png')
            except (ValueError,OSError,ImportError,KeyError,IndexError,RuntimeError,subprocess.SubprocessError):
                return self.send_error(404)
        if path.path.startswith('/read/'):

            try:
                n=int(parse_qs(path.query).get('n',['1'])[0])
                return self.reply(views.reader(manifest.parent,json.loads(data),int(key),n,self.server.raw,'physical' in parse_qs(path.query),parse_qs(path.query),self.server.formkey),'text/html')
            except (ValueError,KeyError,OSError,StopIteration):
                pass
        self.send_error(404)

    def do_POST(self):
        key=self.path.split('/')[-1]
        if self.path in ('/conversation','/position','/study-copy','/margins'):
            import conversations
            host=f'127.0.0.1:{self.server.server_port}'
            size=self.headers.get('Content-Length','')
            if (self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or
                self.headers.get('X-Study-Key')!=self.server.formkey or not size.isdigit() or not 0<int(size)<=6100000):
                return self.send_error(403)
            try:
                data=json.loads(self.rfile.read(int(size)))
                if not isinstance(data,dict):raise ValueError('请求格式错误')
                if self.path=='/margins':
                    import folio
                    result=folio.margins(self.server.manifest.parent,data)
                elif self.path=='/study-copy':
                    import folio
                    result=folio.study_copy(self.server.manifest.parent,data)
                elif self.path=='/position':
                    import folio
                    result=folio.remember(self.server.manifest.parent,data)
                else:
                    result=conversations.request(self.server.manifest.parent,data)
            except (ValueError,OSError,KeyError) as exc:
                result=dict(error=str(exc) if isinstance(exc,ValueError) else '无法读取对话，请刷新列表')
            return self.reply(json.dumps(result,ensure_ascii=False),'application/json')
        if self.path in ('/layout','/associate','/answer','/followup','/generate','/create','/switch','/annotate','/workspace','/link','/unlink'):
            host=f'127.0.0.1:{self.server.server_port}'
            size=self.headers.get('Content-Length','')
            if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or not size.isdigit() or not 0<int(size)<=(1000000 if self.path=='/annotate' else 24000):
                return self.send_error(403)
            fields=parse_qs(self.rfile.read(int(size)).decode('utf8','replace'))
            get=lambda k:fields.get(k,[''])[0]
            if get('token')!=self.server.formkey: return self.send_error(403)
            try:
                if self.path=='/layout':
                    workbench.update(self.server.manifest.parent,fields,self.server.raw.parents[2] if self.server.workspace else None)
                    self.send_response(303);self.send_header('Location','/settings#workbench');self.end_headers()
                    return
                if self.path in ('/workspace','/link','/unlink'):
                    import workspace
                    dest=workspace.configure(self.server.raw,self.server.workspace,self.path,get)
                    self.send_response(303);self.send_header('Location',dest);self.end_headers()
                    return
                if self.path=='/associate':
                    import journal
                    dest=journal.associate(self.server.manifest.parent,get)
                    self.send_response(303);self.send_header('Location',dest);self.end_headers()
                    return
                if self.path=='/annotate':
                    import knowledge
                    dest=knowledge.mutate(self.server.manifest.parent,get)
                    if get('receipt'):
                        dest=dest.replace('#','&'+urlencode({'saved':get('receipt')})+'#',1)
                    self.send_response(303);self.send_header('Location',dest);self.end_headers()
                    return
                if self.path in ('/create','/switch'):
                    if not self.server.workspace:return self.send_error(404)
                    from workspace import run,check
                    name=check(get('subject').strip())
                    root=self.server.raw.parents[2]
                    if self.path=='/create':run(root,'create',name)
                    result=run(root,'serve',name)
                    self.send_response(303)
                    self.send_header('Location',result['url'])
                    self.end_headers()
                    return
                if self.path=='/generate':
                    with lock:
                        study.request_question(self.server.manifest.parent,get('topic'),get('level'),get('id'))
                    self.send_response(303)
                    self.send_header('Location','/study?bank=ai&'+urlencode(dict(scope=get('topic'))))
                    self.end_headers()
                    return
                if self.path=='/followup':
                    ident=study.followup(self.server.manifest.parent,get('parent'),get('id'),get('request')+' '+get('note'))
                else:
                    ident=study.submit(self.server.manifest.parent,get('key'),get('id'),fields.get('answer',[]),'unsure' if get('uncertain')=='1' else get('confidence'),get('note'),get('confidence')=='help' or get('assisted')=='1')
            except (ValueError,OSError,KeyError) as exc:
                return self.reply(views.layout('<section>'+escape(str(exc))+'　<a href="/study">返回目录</a></section>'),'text/html')
            self.send_response(303)
            self.send_header('Location','/study?'+urlencode(dict(result=ident,**{k:get(k) for k in ('mode','scope','bank') if get(k)})))
            self.end_headers()
            return
        if self.path=='/ingest' or (self.path=='/install/'+key and key in optional_env.GROUPS):
            host=f'127.0.0.1:{self.server.server_port}'
            if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host:
                return self.send_error(403)
            if self.headers.get('Content-Length')!='70' or self.rfile.read(70)!=('token='+self.server.formkey).encode():
                return self.send_error(403)
            if self.path=='/ingest':
                with self.server.guard:
                    if not self.server.progress.startswith('正在'):
                        self.server.progress='正在导入，完成后本页会自动更新。'
                        threading.Thread(target=do_import,args=(self.server,)).start()
                self.send_response(303)
                self.send_header('Location','/import')
                self.end_headers()
                return
            try:
                with lock:
                    optional_env.install(key)
                if not optional_env.available(key): raise RuntimeError
            except (OSError,subprocess.SubprocessError,RuntimeError):
                return self.reply(views.layout('<h1>安装未完成</h1><p>请检查 pip、网络和 Python 版本。已有资料仍可以阅读。</p><a href="/settings">返回设置</a>',True),'text/html')
            self.send_response(303)
            self.send_header('Location','/import')
            self.end_headers()
            return
        if self.path!='/stop' or self.headers.get('X-Desk')!=self.server.key:
            return self.send_error(403)
        try:self.reply('stopped')
        finally:self.server.done=True


def request(state, stop=False):
    conn=None
    try:
        info=json.loads(state.read_text('utf8'))
        port=int(info['port'])
        conn=HTTPConnection('127.0.0.1',port,timeout=3 if stop else 1)
        if stop:
            conn.request('POST','/stop',headers={'X-Desk':info['key']})
        else:
            conn.request('GET','/health')
        if conn.getresponse().read()==(b'stopped' if stop else b'studywiki'):
            return f'http://127.0.0.1:{port}/'
    except (OSError,ValueError,KeyError):
        return None
    finally:
        if conn:
            conn.close()


def control(output, action, port, raw, quiet=False):
    state=output/'.desk.json'
    url=request(state)
    if action=='serve' and not url:
        output.mkdir(parents=True,exist_ok=True)
        with (output/'desk.log').open('ab') as log:
            subprocess.Popen([sys.executable,__file__,str(output),str(port),str(raw)],stdin=subprocess.DEVNULL,
                stdout=log,stderr=log,start_new_session=os.name!='nt',
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        for _ in range(60):
            time.sleep(.1)
            url=request(state)
            if url:
                break
        if not url:
            raise SystemExit('服务未启动，请查看 desk.log')
    if action=='stop' and url:
        if not request(state,True):
            raise SystemExit('服务未确认停止')
        for _ in range(30):
            time.sleep(.05)
            if not state.exists():
                break
        url=request(state)
    if not quiet:print(json.dumps(dict(running=bool(url),url=url)))
    return url


if __name__=='__main__':
    root=Path(sys.argv[1])
    state=root/'.desk.json'
    try:
        local=ThreadingHTTPServer(('127.0.0.1',int(sys.argv[2])),Catalogue)
    except OSError:
        local=ThreadingHTTPServer(('127.0.0.1',0),Catalogue)
    with local as server:
        server.raw=Path(sys.argv[3])
        server.workspace=(server.raw.name=='raw' and server.raw.parent.parent.name=='subjects' and (server.raw.parent/'subject.json').is_file() and (server.raw.parents[2]/'workspace.json').is_file())
        server.guard=threading.Lock()
        server.progress=''
        server.formkey=secrets.token_hex(32)
        server.manifest=root/'manifest.json'
        server.timeout=.25
        server.done=False
        server.key=secrets.token_hex(24)
        state.write_text(json.dumps(dict(port=server.server_port,key=server.key)),'utf8')
        try:
            while not server.done:
                server.handle_request()
        finally:
            state.unlink(missing_ok=True)
