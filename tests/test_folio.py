import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import folio, stage_workspace, workspace

class ReaderTest(unittest.TestCase):
    def test_long_lines(self):
        text = 'a'*3499+'队列'+ 'b'*3600+'队列'
        self.assertEqual(folio.boundaries(text), [0,3500,7000])
        html = folio.render(text,1,{'q':['队列'],'hit':['2']})
        self.assertIn('第 3 / 3 段',html)
        self.assertIn('<mark id="passage">队列</mark>',html)
        self.assertNotIn('a'*100,html)

    def test_literal(self):
        self.assertIn('&lt;img&gt;',folio.render('<img>',1,{}))
        with self.assertRaises(ValueError):
            folio.render('hello',1,{'part':['0']})

    def test_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/'original'
            target = Path(tmp)/'review'
            workspace.run(source,'init')
            workspace.run(source,'create','示例')
            state = source/'subjects/示例/converted/.desk.json'
            state.write_text('{}')
            stage_workspace.stage(source,target)
            self.assertFalse((target/state.relative_to(source)).exists())
            self.assertTrue(state.exists())
            self.assertEqual(workspace.config(target)['purpose'],'review')
            with self.assertRaises(ValueError):
                stage_workspace.stage(source,target)

    def test_copy_conflict(self):
        import records
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            doc='b'*64
            records.write(root/'manifest.json',[dict(folder='file',sha256=doc,units=1)])
            records.save(root/'file/blocks.jsonl','{"text":"教材"}\n')
            request=dict(document=doc,unit=1)
            self.assertEqual(folio.study_copy(root,request)['text'],'教材')
            folio.study_copy(root,dict(request,text='窗口一',version=0))
            stale=folio.study_copy(root,dict(request,text='窗口二',version=0))
            self.assertIn('error',stale)
            self.assertEqual(folio.study_copy(root,request)['text'],'窗口一')
            folder=root/'copies'/doc/'1'
            self.assertEqual(next((folder/'drafts').glob('*.md')).read_text('utf8'),'窗口二')
            self.assertEqual((folder/'history/0.md').read_text('utf8'),'教材')
            history=folio.study_copy(root,request)
            self.assertEqual(folio.study_copy(root,dict(request,revision=0))['text'],'教材')
            self.assertEqual(folio.study_copy(root,dict(request,draft=history['drafts'][0]))['text'],'窗口二')
            with self.assertRaises(ValueError):
                folio.study_copy(root,dict(request,revision=-1))

    def test_margin_overlap_and_version(self):
        import records
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            doc='a'*64
            records.write(root/'manifest.json',[dict(folder='book',sha256=doc,units=1)])
            records.save(root/'book/blocks.jsonl','{"text":"📖队列定义"}\n')
            req=dict(document=doc,unit=1,start=1,quote='队列',comment='')
            note=folio.margins(root,req)['notes'][0]
            self.assertEqual(note['before'],'📖')
            with self.assertRaises(ValueError):folio.margins(root,req)
            update=dict(req,id=note['id'],version=1,comment='先进先出')
            self.assertEqual(folio.margins(root,update)['notes'][0]['version'],2)
            with self.assertRaises(ValueError):folio.margins(root,update)

    def test_page_rect(self):
        import records
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            doc='d'*64
            records.write(root/'manifest.json',[dict(sha256=doc,units=2)])
            req=dict(document=doc,unit=1,comment='检查下标')
            for bad in [[0,0,0,1],[0,0,1,1.1],[-1,0,1,1],None,[0,0,1]]:
                with self.assertRaises(ValueError):folio.margins(root,dict(req,rect=bad))
            rect=[.12,.15,.58,.27]
            note=folio.margins(root,dict(req,rect=rect))['notes'][0]
            result=folio.margins(root,dict(req,id=note['id'],version=1,comment='修改'))
            self.assertEqual(result['notes'][0]['rect'],rect)
            self.assertEqual(folio.margins(root,dict(document=doc,unit=2))['notes'],[])

    def test_pdf_text_view_and_registered_pair(self):
        import records
        import views
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf = dict(source='guide.pdf', sha256='c'*64, folder='pdf', units=1)
            transcript = dict(source='guide.txt', sha256='d'*64, folder='txt', units=1)
            records.write(root/'manifest.json', [pdf, transcript])
            folio.register_pair(root, 'guide.pdf', 'guide.txt')
            with self.assertRaises(ValueError):
                folio.register_pair(root, 'guide.pdf', 'missing.txt')
            records.save(root/'pdf/blocks.jsonl', '{"text":"线性表"}\n')
            self.assertIn('href="/read/1">关联文本', views.document_pair(root,[pdf,transcript],0))
            self.assertIn('href="/read/0">关联原件', views.document_pair(root,[pdf,transcript],1))
            html = views.reader(root,[pdf,transcript],0,1,params={'view':['text']})
            self.assertIn('线性表',html)
            self.assertIn('name="view" value="text"',html)
            self.assertNotIn('class="original"',html)
            html = views.reader(root,[pdf,transcript],0,1)
            self.assertIn('class="original"',html)
