import time
import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import desk
import exam


class Runtime(unittest.TestCase):
    def test_missing_state_with_live_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with desk.acquire_instance(root):
                for action in ('serve','status','stop'):
                    with self.assertRaisesRegex(SystemExit,'状态未知'):
                        desk.control(root, action, 0, root, True)

    def test_stop_queues_behind_start(self):
        from threading import Event
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(2) as pool:
            root = Path(tmp)
            started, release = Event(), Event()
            original = desk._control_locked
            def paused(output, action, *args):
                if action == 'serve':
                    started.set()
                    release.wait(5)
                return original(output, action, *args)
            with patch.object(desk, '_control_locked', paused):
                launch = pool.submit(desk.control, root,'serve',0,root,True)
                self.assertTrue(started.wait(3))
                stop = pool.submit(desk.control, root,'stop',0,root,True)
                time.sleep(.2)
                queued = not stop.done()
                release.set()
                self.assertTrue(launch.result())
                self.assertIsNone(stop.result())
                self.assertTrue(queued)
                self.assertFalse((root/'.desk.json').exists())
                # Windows closes inherited log handles after releasing the instance lock.
                for _ in range(60):
                    try:
                        (root/'desk.log').rename(root/'finished.log')
                        break
                    except PermissionError:
                        time.sleep(.05)

    def test_detached_hub_and_recovery(self):
        import hub, workspace
        with tempfile.TemporaryDirectory(prefix='课程 测试 ') as tmp:
            root = Path(tmp).resolve()
            workspace.run(root, 'init')
            for name in ('甲', '乙'):
                workspace.run(root, 'create', name)
            state = root / '.hub' / '.desk.json'
            def launch():
                result = subprocess.run([sys.executable, '-X', 'utf8', hub.__file__,
                    'serve', '--root', str(root)], capture_output=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stderr.decode('utf8'))
                return json.loads(result.stdout)['url']
            try:
                url = launch()
                time.sleep(.4)
                self.assertEqual(desk.request(state), url)
                self.assertEqual(launch(), url)
                self.assertFalse(hub.control(root, 'stop')['running'])
                with subprocess.Popen([sys.executable, hub.__file__, str(state.parent),
                                       '0', str(root)], stderr=subprocess.PIPE) as child:
                    try:
                        for _ in range(100):
                            if desk.request(state) or child.poll() is not None:
                                break
                            time.sleep(.05)
                        self.assertTrue(desk.request(state))
                        dead = json.loads(state.read_bytes())
                        self.assertEqual(dead['pid'], child.pid)
                    finally:
                        child.kill()
                        child.wait(timeout=5)
                self.assertTrue(state.exists())
                self.assertIsNone(desk.request(state))
                restored = launch()
                self.assertNotEqual(json.loads(state.read_bytes())['key'], dead['key'])
                for name in ('甲','乙'):
                    course = root / 'subjects' / name
                    self.assertEqual(desk.control(course/'converted','status',0,course/'raw',True),
                                     restored.rstrip('/') + hub.prefix(root,name) + '/')
            finally:
                hub.control(root,'stop')
                for _ in range(60):
                    try:
                        (state.parent / 'desk.log').rename(root / 'finished.log')
                        break
                    except PermissionError:
                        time.sleep(.05)

    def test_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / 'raw'
            out = Path(tmp) / 'converted'
            self.assertEqual(exam.preflight(raw, out)['status'], 'blocked')
            raw.mkdir()
            (raw / '1.txt').touch()
            self.assertEqual(exam.preflight(raw, out)['status'], 'ready')
            (raw / '2.epub').touch()
            self.assertEqual(exam.preflight(raw, out)['status'], 'partial')
            self.assertEqual(exam.preflight(raw, raw)['status'], 'blocked')
            self.assertFalse(out.exists())

    def test_parallel_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / 'raw'
            raw.mkdir()
            out = Path(tmp) / 'converted'
            def run(action):
                return desk.control(out, action, 0, raw, quiet=True)
            try:
                with ThreadPoolExecutor(3) as pool:
                    urls = list(pool.map(run, ['serve'] * 3))
                self.assertEqual(len(set(urls)), 1)
                client = build_opener(ProxyHandler({}))
                for page in ('health', 'study', 'settings'):
                    for method in ('HEAD', 'GET'):
                        with client.open(Request(urls[0]+page, method=method), timeout=5) as response:
                            self.assertEqual(response.status, 200)
                            self.assertEqual(bool(response.read()), method == 'GET')
                stale = raw / '.desk.json'
                stale.write_bytes((out / '.desk.json').read_bytes())
                self.assertIsNone(desk.request(stale))
                self.assertIsNone(desk.request(stale, stop=True))
                self.assertEqual(run('status'), urls[0])
                self.assertIsNone(run('stop'))
                self.assertTrue(run('serve'))
            finally:
                run('stop')
                # Windows keeps the redirected log open until interpreter shutdown.
                for _ in range(60):
                    try:
                        (out / 'desk.log').rename(out / 'finished.log')
                        break
                    except PermissionError:
                        time.sleep(.05)
