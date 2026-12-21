import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import test_course_revision as base
import revision_view as view


class Review(unittest.TestCase):
    setUp=base.Revision.setUp
    plan=base.Revision.plan

    def test_review(self):
        raw=self.root/'raw'
        raw.mkdir()
        key=self.plan()
        page=view.render(self.root,raw,'token')
        self.assertIn('采纳此项',page)
        self.assertIn('x²',page)
        data=dict(key=key,topic=self.t['id'],action='reject',base=view.signature(self.root,raw))
        (raw/'new.md').write_bytes(b'x')
        self.assertIn('变化',view.submit(self.root,raw,data.get))
        data['base']=view.signature(self.root,raw)
        self.assertIn('已更新',view.submit(self.root,raw,data.get))
        self.assertIn('已保留旧版',view.render(self.root,raw,'token'))
        self.assertIn('&lt;script&gt;',view.difference(dict(before={},after={'body':'<script>'})))
