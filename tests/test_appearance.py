import sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import appearance as ui
import records, workspace


class AppearanceTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        workspace.run(self.root,'init')
        def server(name):
            out=Path(workspace.run(self.root,'create',name)['out'])
            return SimpleNamespace(workspace=True,manifest=out/'manifest.json',
                                   raw=out.parent/'raw',formkey='test')
        self.a,self.b=server('甲'),server('乙')
        self.book=self.a.manifest.parent/'course.json'

    def test_inheritance(self):
        ui.save(self.a,dict(ui.DEFAULT,home='traverse',subject='edition',startup='home').get)
        ui.save(self.a,dict(scope='local',subject='cosmos',reader='inherit').get)
        self.assertEqual(ui.settings(self.a)[1],{'subject':'cosmos'})
        self.assertEqual(ui.settings(self.b)[0]['subject'],'edition')
        self.assertFalse(ui.settings(self.b)[1])
        ui.save(self.a,dict(scope='local',op='reset').get)
        self.assertFalse(ui.settings(self.a)[1])
        self.assertEqual(ui.startup(self.root),'home')

    def test_rename_preset(self):
        for key in ('甲','乙'):
            ui.save(self.a,dict(ui.DEFAULT,home='cosmos',op='store',name=key).get)
        before=ui.settings(self.a)
        ui.rename_preset(self.a,'甲',' 夜读 ')
        self.assertEqual(list(ui.presets_for(self.b)),['夜读','乙'])
        self.assertEqual(ui.presets_for(self.b)['夜读']['home'],'cosmos')
        self.assertEqual(ui.settings(self.a),before)
        path=ui.saved_path(self.a)
        data=path.read_bytes()
        for old,new in [('甲','丙'),('乙','夜读'),('乙',' '),('乙','x'*41)]:
            with self.assertRaises(ValueError):
                ui.rename_preset(self.a,old,new)
            self.assertEqual(path.read_bytes(),data)

    def test_bad_config(self):
        shared,local=ui.paths(self.a)
        records.write(shared,{'version':1,'reader':'<x>','home':[]})
        local.write_text('{')
        self.assertEqual(ui.settings(self.a),(ui.DEFAULT,{}))
        with self.assertRaises(ValueError):
            ui.save(self.a,dict(ui.DEFAULT,reader='other').get)

    def test_counts(self):
        for n in (0,1,3,9,20,50,100,1001):
            records.write(self.book,dict(title='<title>',topics=[
                dict(id=str(i),title='A&B',chapter='长标题'*20+str(i)) for i in range(n)]))
            before=self.book.read_bytes()
            for theme in ui.NAMES:
                ui.save(self.a,dict(ui.DEFAULT,subject=theme).get)
                result=ui.page(self.a,True,{'chapter':[str(n)]})
                self.assertEqual(result.count('class="star"'),(n-1)%9+1 if n else 0)
                self.assertIn('&lt;title&gt;',result)
                if n:self.assertIn('topic='+str(n-1)+'&amp;view=chapter',result)
            self.assertEqual(before,self.book.read_bytes())

    def test_relations(self):
        chapters={'A':[dict(id='x',links={'y':'应用'})],'B':[dict(id='y')],'C':[dict(id='z')]}
        for k,num in zip(chapters,[1,1,0]):
            self.assertEqual(ui.chart('cosmos',chapters,k,0,0)[1],num)

    def test_standalone(self):
        self.a.workspace=False
        self.assertEqual(ui.paths(self.a)[0].parent,self.book.parent)
        self.book.write_text('invalid')
        self.assertIn('无法读取',ui.page(self.a,True,{}))


    def test_save_preset_does_not_apply_or_replace(self):
        data=dict(ui.DEFAULT,op='store',name='晚间',home='cosmos')
        ui.save(self.a,data.get)
        self.assertEqual(ui.settings(self.a)[0],ui.DEFAULT)
        self.assertEqual(ui.presets_for(self.b)['晚间']['home'],'cosmos')
        with self.assertRaises(ValueError):
            ui.save(self.a,dict(data,home='edition').get)
        self.assertEqual(ui.presets_for(self.a)['晚间']['home'],'cosmos')

    def test_invalid_preset_file_kept(self):
        p=ui.saved_path(self.a)
        records.write(p,{'bad':{}})
        self.assertIn('appearance-presets.json',ui.panel(self.a))
        with self.assertRaises(ValueError):
            ui.save(self.a,dict(ui.DEFAULT,op='store',name='x').get)
        self.assertEqual(records.load(p),{'bad':{}})
