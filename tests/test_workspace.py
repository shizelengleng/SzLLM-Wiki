import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from workspace import run
from exam import ingest,read_unit
import catalog

class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'主目录'
        run(self.root,'init')
        self.src=self.root.parent/'讲义';self.src.mkdir()
        (self.src/'笔记.md').write_text('第一章','utf8')
        self.a=run(self.root,'create','甲')
    def test_multiple(self):
        for name in ['甲','乙']:
            run(self.root,'create',name)
            info=run(self.root,'link',name,self.src)
            raw,out=Path(info['raw']),Path(info['out'])
            (raw/'笔记.md').write_text(name,'utf8')
            self.assertEqual(catalog.plan(raw)[0]['count'],2)
            items=ingest(raw,out)
            self.assertEqual(len(items),2)
            self.assertEqual(items[1]['cached'],name=='乙')
            self.assertEqual(read_unit(raw,out,'@讲义/笔记.md',1)['text'],'第一章')
            self.assertEqual(read_unit(raw,out,'笔记.md',1)['text'],name)
        self.assertEqual(run(self.root,'current')['subject'],'乙')
        self.assertEqual(run(self.root,'switch','甲')['out'],self.a['out'])
    def test_copy(self):
        run(self.root,'copy','甲',self.src)
        with self.assertRaises(ValueError):run(self.root,'copy','甲',self.src)
        with self.assertRaises(ValueError):run(self.root,'create','../bad')
        self.assertEqual((Path(self.a['raw'])/'讲义'/'笔记.md').read_text('utf8'),'第一章')
    def test_offline(self):
        run(self.root,'link','甲',self.src)
        raw,out=Path(self.a['raw']),Path(self.a['out'])
        ingest(raw,out);before=(out/'manifest.json').read_bytes()
        self.src.rename(self.root.parent/'离线')
        with self.assertRaises(ValueError):ingest(raw,out)
        self.assertEqual((out/'manifest.json').read_bytes(),before)
