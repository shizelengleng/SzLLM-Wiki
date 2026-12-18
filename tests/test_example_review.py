import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class Review(unittest.TestCase):
    def test_reviewed_versions(self):
        names = {p.relative_to(ROOT).as_posix() for p in (ROOT/'examples').rglob('*') if p.is_file()}
        names.add('references/editorial.md')
        reviewed = json.loads((ROOT/'docs/example-review.json').read_text('utf8'))
        self.assertEqual(names,set(reviewed))
        release = (ROOT/'release-files.txt').read_text('utf8').splitlines()
        for name in names:
            with self.subTest(name=name):
                self.assertIn(name,release)
                data = (ROOT/name).read_text('utf8')
                if name.endswith('.json'):
                    json.loads(data)
                self.assertEqual(hashlib.sha256(data.encode()).hexdigest(),reviewed[name]['sha256'],'内容变化，重新独立审稿后登记')
