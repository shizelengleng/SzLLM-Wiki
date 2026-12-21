"""Workspace listener. Never select a write target from global preferences."""
import argparse, json, os, re, secrets, sys, threading
from pathlib import Path
from types import SimpleNamespace

if __name__ == '__main__':
    import integrity
    integrity.guard()
import desk
import workspace


def prefix(root, name):
    return '/s/' + workspace.course_id(root, name)


def routes(root, *, persist=False):
    result = {}
    for name in workspace.names(root):
        scope = '/s/' + workspace.course_id(root, name, persist=persist)
        if scope in result:
            raise ValueError('学科编号重复，请先检查复制的学科目录')
        result[scope] = name
    return result


class Hub(desk.Catalogue):
    scope = ''

    def subject_url(self, name):
        return prefix(self.server.raw.parents[2], name) + '/study'

    def send_header(self, keyword, value):
        if keyword == 'Location' and value.startswith('/') and not value.startswith('/s/'):
            value = self.scope + value
        super().send_header(keyword, value)

    def scope_body(self, body, mime):
        if not self.scope or not isinstance(body, str):
            return body
        pattern = {'text/html': r'''([ ](?:href|src|action|formaction)=["'])/(?!/)''',
                   'text/javascript': r'''((?:fetch[(]|href=)["'])/(?!/)'''}.get(mime)
        if mime == 'text/html':
            body = body.replace('url(/themes/', 'url('+self.scope+'/themes/')
            pattern = pattern + r'(?!s/[0-9a-f]{24}/)'
        return re.sub(pattern, lambda m: m[1] + self.scope + '/', body) if pattern else body

    def dispatch(self, method):
        host = self.server
        if self.headers.get('Host') != f'127.0.0.1:{host.server_port}':
            return self.send_error(403)
        if (method == 'POST' and self.path == '/stop') or (method != 'POST' and self.path == '/health'):
            return getattr(super(), 'do_' + method)()
        root = host.root
        try:
            mapping = routes(root)
            if self.path in ('/', '/home', '/subjects') and method != 'POST':
                active = workspace.config(root)['active']
                if active not in mapping.values():
                    return self.send_error(409)
                self.send_response(302)
                self.send_header('Location', prefix(root, active) + ('/subjects' if self.path == '/subjects' else '/home'))
                self.end_headers()
                return
            match = re.fullmatch(r'(/s/[0-9a-f]{24})(/.*)', self.path)
            if not match:
                return self.send_error(404)
            scope, path = match.groups()
            name = mapping.get(scope)
            if not name or path.startswith('//') or path.split('?')[0] in ('/stop', '/health', '/workspace'):
                return self.send_error(404)
            course = workspace.subject(root, name)
            if not all((course / part).is_dir() for part in ('raw', 'converted')):
                return self.send_error(409)
            with host.guard:
                # A moved directory must not inherit the previous directory's lock.
                if scope in host.leases and host.leases[scope][0] != course:
                    return self.send_error(409, 'Course moved; restart workspace')
                if scope not in host.contexts or host.contexts[scope].raw != course/'raw':
                    if scope not in host.leases:
                        host.leases[scope] = (course, desk.acquire_instance(course/'converted'))
                    host.contexts[scope] = SimpleNamespace(raw=course/'raw', workspace=True,
                        course_id=scope[3:],
                        manifest=course/'converted'/'manifest.json', guard=threading.Lock(),
                        progress='', formkey=secrets.token_hex(32), server_port=host.server_port)
                context = host.contexts[scope]
                context.monitor = getattr(host,"monitor",None)
        except (OSError, ValueError, KeyError):
            return self.send_error(409)
        if method == 'HEAD' and path == '/ready':
            self.send_response(204)
            self.end_headers()
            return
        original = self.path
        self.scope, self.path, self.server = scope, path, context
        try:
            if method == 'HEAD':
                if path.split('?')[0] not in ('/', '/study', '/home', '/overview', '/subject', '/settings', '/import'):
                    return self.send_error(404)
                method = 'GET'
            return getattr(super(), 'do_' + method)()
        finally:
            self.server, self.path, self.scope = host, original, ''

    def do_GET(self):
        self.dispatch('GET')

    def do_HEAD(self):
        self.dispatch('HEAD')

    def do_POST(self):
        self.dispatch('POST')


def serve(state, port, root):
    with desk.acquire_instance(state), desk.LocalServer(('127.0.0.1', port), Hub) as host:
        host.root = root
        host.manifest = state / 'manifest.json'
        host.guard = threading.Lock()
        host.contexts = {}
        host.leases = {}
        for scope,name in routes(root).items():
            course = workspace.subject(root, name)
            host.leases[scope] = (course, desk.acquire_instance(course/'converted'))
        host.key = secrets.token_hex(24)
        host.timeout = .25
        host.done = False
        pending = state / '.desk.tmp'
        pending.write_text(json.dumps(dict(pid=os.getpid(), port=host.server_port, key=host.key)), 'utf8')
        from source_changes import Monitor
        def courses():
            for scope,name in routes(root).items():
                yield scope, workspace.subject(root,name)
        host.monitor = Monitor(courses)
        pending.replace(state / '.desk.json')
        try:
            host.monitor.start()
            while not host.done:
                host.handle_request()
        finally:
            host.monitor.close()
            for _, handle in host.leases.values():
                handle.close()
            (state / '.desk.json').unlink(missing_ok=True)


def control(root, action, name=''):
    root = Path(root).resolve()
    state = root / '.hub'
    if state.resolve() != state:
        raise ValueError('运行目录不能重定向')
    if action not in ('serve', 'stop', 'status'):
        raise ValueError('未知操作')
    if action == 'serve':
        name = name or workspace.config(root)['active']
        if name not in workspace.names(root):
            raise ValueError('请先创建学科')
        for course in routes(root).values():
            out = workspace.subject(root,course)/'converted'
            if desk.request(out/'.desk.json'):
                raise ValueError(f'{course} 正在单科服务中运行，请先退出该服务')
        with workspace.writing(root):
            routes(root, persist=True)
    url = desk.control(state, action, 0, root, True, entry=__file__)
    return dict(running=bool(url), url=url, study_url=url.rstrip('/')+prefix(root,name)+'/study' if url and name else None)


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[2].isdigit():
        serve(Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3]))
    else:
        parser = argparse.ArgumentParser()
        parser.add_argument('action', choices=['serve','status','stop'])
        parser.add_argument('--root', required=True)
        parser.add_argument('--name', default='')
        print(json.dumps(control(**vars(parser.parse_args()))))
