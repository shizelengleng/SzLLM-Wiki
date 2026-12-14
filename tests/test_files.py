import json,sys,tempfile,unittest,sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import study,agent,records,practice

class FilesTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);book=study.load(ROOT/'examples/stack-queue.json')
        t=book['topics'][0]
        records.write(self.root/'manifest.json',[dict(source=t['source'],sha256=t['sha256'],units=103)])
        study.publish(self.root,book)
        self.key=next(study.items(book))[0]
    def test_repeat(self):
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(lambda n:study.submit(self.root,self.key,'1'*32,['123'],'sure','',False),range(10)))
        self.assertEqual(len(study.history(self.root)),1)
        self.assertFalse((self.root/'practice.sqlite3').exists())
        task=agent.next_task(self.root)
        with self.assertRaises(ValueError):agent.apply(self.root,task['id'])
        Path(task['file']).write_text('换一个角度想。','utf8')
        with self.assertRaises(ValueError):agent.apply(self.root,'2'*32)
        agent.apply(self.root,task['id'])
        self.assertEqual(agent.next_task(self.root)['action'],'idle')
    def test_damage(self):
        study.submit(self.root,self.key,'2'*32,['312'],'sure','',False)
        bad=self.root/'attempts'/'broken.json';bad.write_text('{','utf8')
        self.assertFalse(agent.inspect(self.root)['ok'])
        self.assertEqual(agent.next_task(self.root)['id'],'2'*32)
        self.assertEqual(bad.read_text(),'{')
    def test_migrate_once(self):
        path=self.root/'practice.sqlite3';con=sqlite3.connect(path)
        con.execute('create table attempts(id,question,created,payload,feedback,provider)')
        payload=dict(answer=['1'],note='',result='correct',assisted=False,confidence='sure',question=dict(stem='test',origin='原题'))
        con.execute('insert into attempts values(?,?,?,?,?,?)',('a'*32,self.key,2,json.dumps(payload),None,None));con.commit();con.close()
        old=path.read_bytes();self.assertEqual(len(study.history(self.root)),1)
        study.reply(self.root,'a'*32,'test')
        self.assertEqual(study.history(self.root)[0]['feedback'],'test');self.assertEqual(old,path.read_bytes())
    def test_repair(self):
        study.request_question(self.root,'stack','变式','b'*32)
        task=agent.next_task(self.root);p=Path(task['file']);q=records.load(p)
        before=(self.root/'course.json').read_bytes()
        with self.assertRaisesRegex(ValueError,'stem'):agent.apply(self.root,task['id'])
        q.update(stem='1、2 顺序入栈，弹出一次后栈顶是多少？',answer='1',hint='先弹出栈顶',explain='先弹出2，留下1。',probe='再弹一次呢？')
        records.write(p,q)
        with self.assertRaisesRegex(ValueError,'answer'):agent.apply(self.root,task['id'])
        self.assertEqual(before,(self.root/'course.json').read_bytes())
        q.update(answer=['1']);records.write(p,q);agent.apply(self.root,task['id'])
        self.assertEqual(agent.next_task(self.root)['action'],'idle')
    def test_review(self):
        for n,x in enumerate(['123','312']):study.submit(self.root,self.key,str(n)*32,[x],'sure','',False)
        html=practice.practice(self.root,dict(mode=['review'],tab=['fixed']),'x')
        self.assertIn('订正后',html);self.assertIn('123',html);self.assertIn('312',html)
    def test_first_topic(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);records.write(out/'manifest.json',[dict(source='第一章.md',sha256='abc',units=1)])
            path=Path(agent.prepare(out,'第一章.md',1)['file']);draft=records.load(path)
            with self.assertRaises(ValueError):agent.commit(out,path)
            self.assertFalse((out/'course.json').exists())
            draft.update(title='队列',body='先进先出。');draft['question'].update(stem='队列遵循什么规则？',answer=['先进先出'],hint='想想排队',explain='先到先服务',probe='和栈有何不同？')
            records.write(path,draft);agent.commit(out,path)
            self.assertTrue(agent.inspect(out)['ok'])
            with self.assertRaises(ValueError):agent.commit(out,path)
            self.assertEqual(len(records.load(out/'course.json')['topics']),1)
