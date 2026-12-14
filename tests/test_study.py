import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import study,practice

class CourseTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.root=Path(d.name);self.book=study.load(ROOT/'examples/stack-queue.json')
        t=self.book['topics'][0]
        study.save(self.root/'manifest.json',study.encode([dict(source=t['source'],sha256=t['sha256'],units=103)]))
        study.publish(self.root,self.book)
        self.keys=[k for k,t,q in study.items(self.book)]
    def test_dialogue(self):
        for _ in range(2):study.submit(self.root,self.keys[0],'a'*32,['123'],'sure','',False)
        job=study.pending(self.root)
        self.assertEqual(job['result'],'wrong')
        study.reply(self.root,job['id'],'先想想 3 弹出时谁在栈顶。')
        with self.assertRaises(ValueError):study.reply(self.root,job['id'],'twice')
        study.followup(self.root,job['id'],'b'*32,'换个例子')
        self.assertIn('栈顶',study.pending(self.root)['first_reply'])
        study.reply(self.root,'b'*32,'试着叠三本书。')
        page=practice.practice(self.root,{'result':[job['id']]},'x')
        self.assertIn('三本书',page);self.assertIn('再练一次 · 1',page)
        self.assertEqual(len(study.history(self.root)),2)
        self.assertIsNone(study.pending(self.root))
    def test_grading(self):
        q=self.book['topics'][0]['questions'][1]
        study.submit(self.root,self.keys[1],'1'*32,q['answer'][::-1],'unsure','',False)
        for i,ans in enumerate(['03','-1','三个'],2):
            study.submit(self.root,next(k for k in self.keys if k.startswith('length-')),str(i)*32,[ans],'sure','',False)
        self.assertEqual([r['payload']['result'] for r in study.history(self.root)],['correct','correct','wrong','review'])
        self.assertIn('再练一次 · 2',practice.practice(self.root,{},'x'))
    def test_source_version(self):
        self.book['topics'][0]['sha256']='different'
        with self.assertRaises(ValueError):study.publish(self.root,self.book)
    def test_remote_opt_in(self):
        study.submit(self.root,self.keys[0],'a'*32,['312'],'sure','',False)
        with patch.dict('os.environ',{'STUDYWIKI_API_URL':'http://127.0.0.1:1234'}):
            with self.assertRaises(ValueError):study.fallback(self.root,'a'*32)
        self.assertIsNotNone(study.pending(self.root))
    def test_api_mock(self):
        from io import BytesIO
        study.submit(self.root,self.keys[0],'a'*32,['312'],'sure','',False)
        env=dict(STUDYWIKI_API_URL='https://example.org/api',STUDYWIKI_API_KEY='mock',STUDYWIKI_API_MODEL='mock')
        with patch.dict('os.environ',env),patch('socket.getaddrinfo',return_value=[(0,0,0,'',('8.8.8.8',443))]),patch('urllib.request.build_opener') as mock:
            mock.return_value.open.return_value=BytesIO(b'{"choices":[{"message":{"content":"ok"}}]}')
            study.fallback(self.root,'a'*32)
            self.assertNotIn('source',json.loads(json.loads(mock.return_value.open.call_args.args[0].data)['messages'][1]['content']))
            self.assertEqual(study.history(self.root)[0]['feedback'],'ok')

    def test_generation(self):
        token='f'*32
        study.submit(self.root,self.keys[0],'a'*32,['312'],'sure','',False)
        study.request_question(self.root,'stack','变式',token)
        study.request_question(self.root,'stack','变式',token)
        self.assertEqual(len(study.requests_for_agent(self.root)),1)
        base=self.book['topics'][0]['questions'][0]
        q=dict(base,origin='AI生成',stem='new stem',id='new-id',parent='invalid')
        with self.assertRaises(ValueError):study.add_question(self.root,token,q)
        q['parent']=base['id']
        study.add_question(self.root,token,q)
        with self.assertRaises(ValueError):study.add_question(self.root,token,q)
        self.assertIn('已发布',practice.practice(self.root,{'bank':['ai']},'x'))
        self.assertIn('独立答对',practice.practice(self.root,{'history':['1']},'x'))
        self.assertNotIn('new stem',practice.practice(self.root,{'bank':['original']},'x'))
