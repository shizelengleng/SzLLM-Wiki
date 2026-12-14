import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import figures

class DiagramTests(unittest.TestCase):
    def test_examples(self):
        for name, count in dict(chain=3, traverse=28, bfs=12, huffman=6, hash=3, quick=5).items():
            self.assertEqual(figures.panel(ROOT/'examples',name).count('class="stage"'),count)

    def test_invalid_and_escaped(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);(r/'figures').mkdir();f=r/'figures/test.json'
            data=json.loads((ROOT/'examples/figures/chain.json').read_text('utf8'))
            data['title']='<test>'
            f.write_text(json.dumps(data),'utf8')
            self.assertIn('&lt;test&gt;', figures.panel(r,'test'))
            data['tracks'][0]['frames'][0]['edges']=[[0,99]]
            f.write_text(json.dumps(data),'utf8')
            self.assertNotIn('<figure', figures.panel(r,'test'))
