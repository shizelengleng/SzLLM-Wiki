if __name__ == '__main__':
    import integrity
    integrity.guard()

import workbench, hashlib, appearance
import study, practice, catalog, pages, views, optional_env, threading
from urllib.parse import urlsplit, parse_qs, urlencode
lock = threading.Lock()
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from http.client import HTTPConnection, HTTPException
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
            if getattr(self.server,'course_id',None):
                import workspace
                active=self.server.raw.parent.name
                items=''.join(f'<a href="{self.subject_url(n)}">{escape(n)}</a>'
                              for n in workspace.names(self.server.raw.parents[2]) if n!=active)
                link=(f'<details class="quick-course"><summary class="subject-link" title="快速切换学科">{escape(active)} ▾</summary>'
                      f'<div><a href="/study">{escape(active)}　✓</a>{items}<a href="/subjects">管理学科 ↗</a></div></details>')
                current=' aria-current="page"' if urlsplit(self.path).path=='/overview' else ''
                body=body.replace('<nav>',f'<nav><a class="overview-link" href="/overview"{current}>学科总览</a>',1)
            body=body.replace('</a><nav>','</a>'+link+'<nav>',1)
        if mime=='text/html' and '</body>' in body:
            body=appearance.decorate(self.server,body)
            course=hashlib.sha256(str(self.server.manifest.resolve()).encode()).hexdigest()[:20]
            course=getattr(self.server,'course_id',course)
            script=f'<script defer src="/capture.js" data-scope="{course}" data-course="{escape(self.server.raw.parent.name)}" data-key="{self.server.formkey}"></script>'
            if 'capture' not in workbench.current(self.server.manifest.parent):script=''
            body=body.replace('<body>',f'<body data-course-id="{course}">',1)
            body=body.replace('</body>',script+'</body>') if '</body>' in body else body+script
        if hasattr(self, 'scope_body'):
            body = self.scope_body(body, mime)
        data = body if isinstance(body,bytes) else body.encode('utf8')
        self.send_response(200)
        self.send_header('Content-Type', mime if mime.startswith('image/') else mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        if attachment:
            self.send_header('Content-Disposition', f'attachment; filename="{attachment}"')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'none'; img-src 'self'; script-src 'self'; connect-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        if self.path == '/health':
            self.send_header('X-Instance', identity(self.server.manifest.parent, self.server.key))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    def do_HEAD(self):
        if urlsplit(self.path).path not in ('/', '/health', '/study', '/home', '/subject', '/settings', '/import'):
            return self.send_error(404)
        self.do_GET()

    def do_GET(self):
        if self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}':
            return self.send_error(403)
        if self.path=='/health':
            return self.reply('studywiki')
        path=urlsplit(self.path)
        key=path.path.split('/')[-1]
        if path.path=='/overview' and getattr(self.server,'course_id',None):
            return self.reply(appearance.shelf(self.server),'text/html')
        if path.path in ('/home','/subject'):
            return self.reply(appearance.page(self.server,path.path=='/subject',parse_qs(path.query)),'text/html')
        if path.path.startswith('/themes/'):
            asset=appearance.ASSETS/key
            mime={'.webp':'image/webp','.svg':'image/svg+xml','.js':'text/javascript'}.get(asset.suffix)
            if mime and key.isascii() and key.replace('.','').isalnum() and asset.is_file() and asset.resolve().parent==appearance.ASSETS:
                return self.reply(asset.read_bytes(),mime)
            return self.send_error(404)
        if path.path in ('/icon32.png', '/icon128.png'):
            asset = Path(__file__).resolve().parents[1] / 'connector' / path.path[1:]
            return self.reply(asset.read_bytes(), 'image/png')
        if path.path=='/journal' or path.path.startswith('/journal-image/'):
            import journal
            root=self.server.manifest.parent
            if path.path=='/journal':
                body=journal.page(root,parse_qs(path.query),self.server.formkey)
                monitor=getattr(self.server,'monitor',None)
                if monitor:
                    label=monitor.label('/s/'+self.server.course_id,root.parent)
                    body=body.replace('href="/revision">课程修订</a>', 'href="/revision">课程修订<span id="source-status" role="status">'+label+'</span></a><script defer src="/revision-watch.js"></script>',1)
                return self.reply(body,'text/html')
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
        if path.path=='/source-status':
            monitor=getattr(self.server,'monitor',None)
            if not monitor:return self.send_error(404)
            return self.reply(monitor.label('/s/'+self.server.course_id,self.server.raw.parent),'text/plain')
        if path.path in ('/revision','/revision-stamp','/revision-watch.js'):
            import revision_view as rv
            root=self.server.manifest.parent
            try:
                if path.path=='/revision-watch.js':return self.reply(rv.WATCH,'text/javascript')
                if path.path=='/revision-stamp':return self.reply(rv.signature(root,self.server.raw),'text/plain')
                return self.reply(rv.render(root,self.server.raw,self.server.formkey),'text/html')
            except (ValueError,KeyError,OSError):
                return self.send_error(409)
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
            extra=workspace.preferences(self.server.raw,self.server.formkey,self.server.workspace,hub=bool(getattr(self,'scope','')))
            return self.reply(views.settings(appearance.panel(self.server)+workbench.panel(self.server.manifest.parent,self.server.formkey,self.server.workspace)+extra),'text/html')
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
        if self.path in ('/conversation','/position','/study-copy','/margins','/visit'):
            import conversations
            host=f'127.0.0.1:{self.server.server_port}'
            size=self.headers.get('Content-Length','')
            if (self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or
                self.headers.get('X-Study-Key')!=self.server.formkey or not size.isdigit() or not 0<int(size)<=6100000):
                return self.send_error(403)
            try:
                data=json.loads(self.rfile.read(int(size)))
                if not isinstance(data,dict):raise ValueError('请求格式错误')
                if self.path=='/visit':
                    result=appearance.visit(self.server,data.get('topic'))
                elif self.path=='/margins':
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
        if self.path in ('/appearance','/layout','/associate','/answer','/followup','/revision','/self-assess','/generate','/create','/switch','/annotate','/workspace','/link','/unlink','/semester'):
            host=f'127.0.0.1:{self.server.server_port}'
            size=self.headers.get('Content-Length','')
            if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or not size.isdigit() or not 0<int(size)<=(1000000 if self.path=='/annotate' else 24000):
                return self.send_error(403)
            fields=parse_qs(self.rfile.read(int(size)).decode('utf8','replace'))
            get=lambda k:fields.get(k,[''])[0]
            if get('token')!=self.server.formkey: return self.send_error(403)
            try:
                if self.path=='/appearance':
                    if get('op')=='overview' and getattr(self.server,'course_id',None):
                        appearance.save_overview(self.server,get('theme'))
                        return self.reply('ok')
                    if get('op')=='rename':
                        try:
                            appearance.rename_preset(self.server,get('old'),get('name'))
                        except ValueError as exc:
                            return self.reply(str(exc))
                        return self.reply('ok')
                    appearance.save(self.server,get)
                    if get('op')=='apply':
                        return self.reply('ok')
                    self.send_response(303)
                    self.send_header('Location','/settings#appearance' if get('op')=='store' else '/subject' if get('scope')=='local' else '/home')
                    self.end_headers()
                    return
                if self.path=='/layout':
                    workbench.update(self.server.manifest.parent,fields,self.server.raw.parents[2] if self.server.workspace else None)
                    self.send_response(303);self.send_header('Location','/settings#workbench');self.end_headers()
                    return
                if self.path in ('/workspace','/link','/unlink','/semester'):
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
                    if hasattr(self, 'subject_url'):
                        run(root,'switch',name)
                        result={'url':self.subject_url(name)}
                    else:
                        result=run(root,'serve',name)
                    self.send_response(303)
                    self.send_header('Location',result['url'].rsplit('/',1)[0]+'/subject' if get('from_home') else result['url'])
                    self.end_headers()
                    return
                if self.path=='/revision':
                    import revision_view as rv
                    root=self.server.manifest.parent
                    notice=rv.submit(root,self.server.raw,get)
                    return self.reply(rv.render(root,self.server.raw,self.server.formkey,notice),'text/html')
                if self.path=='/self-assess':
                    practice.self_assess(self.server.manifest.parent,get('topic'),get('level'),get('previous'))
                    self.send_response(303)
                    self.send_header('Location','/study?progress=1#state-'+get('topic'))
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


def identity(root, key):
    return hashlib.sha256((os.path.normcase(str(root.resolve())) + ':' + key).encode()).hexdigest()


def request(state, stop=False, *, snapshot=None):
    conn=None
    try:
        data = state.read_bytes() if snapshot is None else snapshot
        info=json.loads(data.decode('utf8'))
        port=int(info['port'])
        if not 1 <= port <= 65535 or not isinstance(info['key'], str) or not info['key']:
            return None
        if stop and not request(state, snapshot=data):
            return None
        conn=HTTPConnection('127.0.0.1',port,timeout=3 if stop else 1)
        if stop:
            conn.request('POST','/stop',headers={'X-Desk':info['key']})
        else:
            conn.request('GET','/health')
        response = conn.getresponse()
        if not stop and not response.getheader('X-Instance') and response.read() == b'studywiki':
            raise SystemExit('检测到旧版工作台，请先使用原版本确认课程并退出，勿重复启动')
        if not stop and response.getheader('X-Instance') != identity(state.parent, info['key']):
            return None
        if response.status == 200 and response.read()==(b'stopped' if stop else b'studywiki'):
            return f'http://127.0.0.1:{port}/'
    except (OSError,ValueError,KeyError,TypeError,HTTPException,OverflowError):
        return None
    finally:
        if conn:
            conn.close()


def acquire_instance(root, filename='.desk.lock'):
    """Keep the lock in the server, not its short-lived launcher."""
    handle = (root / filename).open('a+b')
    try:
        handle.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        raise
    return handle


class LocalServer(ThreadingHTTPServer):
    allow_reuse_address = False


def control(output, action, port, raw, quiet=False, *, entry=None):
    if (entry is None and output.name == 'converted' and output.parent.parent.name == 'subjects'
            and (output.parent/'subject.json').is_file() and (output.parents[2]/'workspace.json').is_file()):
        import hub
        info = hub.control(output.parents[2], 'serve' if action == 'serve' else 'status', output.parent.name)
        if info['running']:
            if action == 'stop':
                raise SystemExit('多个学科共用工作台。退出单科请关闭标签页；关闭整个工作区需确认后使用 hub.py stop --root。')
            base = info['study_url'].rsplit('/', 1)[0] + '/'
            if action == 'status':
                target = urlsplit(base)
                conn = HTTPConnection('127.0.0.1',target.port,timeout=3)
                try:
                    conn.request('HEAD', target.path+'ready')
                    code = conn.getresponse().status
                    if code != 204:
                        raise SystemExit(f'工作台在线，学科路由不可用（HTTP {code}），请检查学科编号和目录。')
                except (OSError, HTTPException) as exc:
                    raise SystemExit('工作台在线，无法确认学科状态，请勿重复启动。') from exc
                finally:
                    conn.close()
            if not quiet:
                print(json.dumps(dict(info, url=base, scope='workspace', hub_url=info['url'])))
            return base
        # A legacy standalone instance may still need to be stopped before migration.
    if action == 'serve':
        output.mkdir(parents=True, exist_ok=True)
    if not output.exists():
        if not quiet:
            print(json.dumps(dict(running=False, url=None, study_url=None)))
        return None
    deadline = time.monotonic() + 12
    while True:
        try:
            guard = acquire_instance(output, '.desk.control.lock')
            break
        except OSError as exc:
            if time.monotonic() >= deadline:
                raise SystemExit('无法获取工作台控制锁，请稍后检查服务状态和目录权限。') from exc
            time.sleep(.05)
    with guard:
        return _control_locked(output, action, port, raw, quiet, entry)


def _control_locked(output, action, port, raw, quiet, entry):
    state=output/'.desk.json'
    try:
        previous = state.read_bytes()
    except OSError:
        previous = None
    url=request(state, snapshot=previous) if previous else None
    if not url:
        try:
            acquire_instance(output).close()
        except OSError as exc:
            raise SystemExit('工作台实例锁不可用，服务状态未知。请稍后检查状态和目录权限。') from exc
    if action=='serve' and not url:
        with (output/'desk.log').open('ab') as log:
            process = subprocess.Popen([sys.executable,entry or __file__,str(output),str(port),str(raw)],stdin=subprocess.DEVNULL,
                stdout=log,stderr=log,start_new_session=os.name!='nt',
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        threading.Thread(target=process.wait, daemon=True).start()
        # A crashed service can leave a port that now belongs to a slow listener.
        # Probe only a newly published instance during startup.
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            time.sleep(.1)
            try:
                published = state.read_bytes()
            except OSError:
                continue
            if published == previous:
                continue
            url=request(state, snapshot=published)
            if url:
                break
            if process.poll() is not None:
                break
        if not url:
            raise SystemExit(f'工作台未通过启动检查，请检查 {output / "desk.log"}，请勿修改源码。')
    if action=='stop' and url:
        if not request(state,True,snapshot=previous):
            raise SystemExit('服务未确认停止')
        for _ in range(60):
            time.sleep(.05)
            if not state.exists():
                try:
                    acquire_instance(output).close()
                except OSError:
                    continue
                break
        else:
            raise SystemExit('工作台已收到停止请求，尚未确认退出。')
        url=request(state)
    if not quiet:print(json.dumps(dict(running=bool(url),url=url,study_url=url+'study' if url else None)))
    return url


if __name__=='__main__':
    root=Path(sys.argv[1])
    state=root/'.desk.json'
    instance_lock = acquire_instance(root)
    try:
        local=LocalServer(('127.0.0.1',int(sys.argv[2])),Catalogue)
    except OSError:
        local=LocalServer(('127.0.0.1',0),Catalogue)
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
        pending = state.with_suffix('.tmp')
        pending.write_text(json.dumps(dict(pid=os.getpid(),port=server.server_port,key=server.key)),'utf8')
        pending.replace(state)
        try:
            while not server.done:
                server.handle_request()
        finally:
            state.unlink(missing_ok=True)
