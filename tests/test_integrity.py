import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_release
import integrity


class Distribution(unittest.TestCase):
    def test_missing_checker_blocks_build(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            names = (ROOT / build_release.LIST).read_text('utf8').splitlines()
            names.remove('scripts/integrity.py')
            (root / build_release.LIST).write_text(chr(10).join(names), 'utf8')
            with patch.object(build_release, 'ROOT', root), self.assertRaisesRegex(ValueError, 'integrity'):
                build_release.build(root / 'bad.zip')
            self.assertFalse((root / 'bad.zip').exists())

    def test_modified_missing_and_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / '发行副本'
            if integrity.PACKAGED:
                for name in [integrity.MANIFEST, *json.loads((ROOT / integrity.MANIFEST).read_text('utf8'))]:
                    (target / name).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT / name, target / name)
            else:
                archive = Path(folder) / 'release.zip'
                build_release.build(archive)
                with zipfile.ZipFile(archive) as z:
                    z.extractall(target)
            self.assertTrue(integrity.verify(target)['verified'])
            (target / 'scripts/desk.py').write_text('raise RuntimeError()', 'utf8')
            (target / 'scripts/study.js').unlink()
            cmd = [sys.executable, '-B', '-X', 'utf8', 'scripts/launcher.py', 'doctor']
            def blocked():
                result = subprocess.run(cmd, cwd=target, capture_output=True, timeout=15)
                self.assertNotEqual(result.returncode, 0)
                return json.loads(result.stderr)
            self.assertEqual(blocked()['files'], ['scripts/desk.py', 'scripts/study.js'])
            (target / integrity.MANIFEST).unlink()
            self.assertEqual(blocked()['code'], 'INVALID_RELEASE_MANIFEST')
