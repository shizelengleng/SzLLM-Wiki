import subprocess
import time
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import desk


class DeskIsolationTest(unittest.TestCase):
    def launch(self, base):
        raw = base / 'raw'
        raw.mkdir(parents=True)
        output = base / 'converted'
        output.mkdir()
        (output / 'manifest.json').write_text('[]', encoding='utf8')
        child = subprocess.Popen([sys.executable, desk.__file__, str(output), '0', str(raw)],
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        url = None
        def close():
            try:
                if not url:
                    return
                desk.control(output, 'stop', 0, raw, True)
                child.wait(timeout=5)
            finally:
                if child.poll() is None:
                    child.terminate()
                    child.wait(timeout=5)
        self.addCleanup(close)
        for _ in range(100):
            self.assertIsNone(child.poll(), 'Desk exited during startup')
            try:
                url = desk.control(output, 'status', 0, raw, True)
            except SystemExit as exc:
                if not str(exc).startswith('工作台实例锁不可用') or child.poll() is not None:
                    raise
            if url:
                return url
            time.sleep(.05)
        self.fail('Temporary desk did not start')

    def test_independent_services(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        first, second = (Path(temp.name) / name for name in ('first', 'second'))
        a, b = self.launch(first), self.launch(second)
        self.assertNotEqual(a, b)
        self.assertFalse(desk.control(first / 'converted', 'stop', 0, first / 'raw', True))
        self.assertEqual(b, desk.control(second / 'converted', 'status', 0, second / 'raw', True))
        with urlopen(b, timeout=5) as response:
            self.assertEqual(response.status, 200)
