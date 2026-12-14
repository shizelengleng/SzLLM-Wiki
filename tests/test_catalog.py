import sys, tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import catalog, desk, views


class CatalogTest(unittest.TestCase):
    def test_partial_import(self):
        with tempfile.TemporaryDirectory() as d:
            raw=Path(d)/'raw'
            raw.mkdir()
            (raw/'note.md').write_text('循环队列 <b>hello</b>','utf8')
            (raw/'slides.pptx').write_bytes(b'')
            (raw/'~$ignored.docx').touch()
            out=Path(d)/'converted'
            server=SimpleNamespace(raw=raw,manifest=out/'manifest.json')
            with patch('catalog.available',return_value=False):
                self.assertIn('安装PPTX',views.import_page(raw,'test',''))
                desk.do_import(server)
            records=json.loads(server.manifest.read_text('utf8'))
            self.assertEqual(len(records),2)
            self.assertTrue(records[1]['skipped'])
            self.assertEqual(next(catalog.search(out,records,'HELLO'))['source'],'note.md')
            self.assertIn('&lt;b&gt;hello',views.home(records,out,'循环队列'))
            self.assertIn('循环队列',views.reader(out.resolve(),records,0,1))
