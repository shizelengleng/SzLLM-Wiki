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
        from test_alignment import approve
        approve(self.root, [t['title'] for t in book['topics']])
        study.publish(self.root,book)
        self.key=next(study.items(book))[0]
    def test_legacy_changed_input(self):
        token='8'*32
        study.submit(self.root,self.key,token,['123'],'sure','',False)
        job=agent.legacy(self.root,token)
        Path(job['file']).write_text('old','utf8')
        path=self.root/'attempts'/(token+'.json')
        row=records.load(path)
        row['payload']['note']='changed'
        records.write(path,row)
        self.assertEqual(agent.legacy(self.root,token)['action'],'claim_required')
        with self.assertRaisesRegex(ValueError,'输入版本变化'):
            agent.apply(self.root,token)
        fresh=agent.take(self.root,token)
        self.assertEqual(Path(fresh['file']).read_text('utf8'),'')

    def test_same_id_new_input(self):
        token='9'*32
        study.submit(self.root,self.key,token,['123'],'sure','',False)
        job=agent.take(self.root,token)
        lease=job['lease']
        draft=Path(job['file'])
        draft.write_text('旧讲评','utf8')
        path=self.root/'attempts'/(token+'.json')
        row=records.load(path)
        row['payload']['note']='我的思路变了'
        records.write(path,row)
        with self.assertRaisesRegex(ValueError,'输入版本变化'):
            agent.context(self.root,token,lease,'stem',study.knowledge.digest(job['stem']))
        with self.assertRaisesRegex(ValueError,'输入版本变化'):
            agent.take(self.root,token,lease)
        with self.assertRaisesRegex(ValueError,'输入版本变化'):
            agent.apply(self.root,token,lease=lease)
        agent.release(self.root,token,lease)
        new=agent.take(self.root,token)
        self.assertNotEqual(new['input_revision'],job['input_revision'])
        self.assertEqual(Path(new['file']).read_text('utf8'),'')
        self.assertEqual(draft.read_text('utf8'),'旧讲评')

    def test_parallel_claim_and_handoff(self):
        import subprocess
        token='7'*32
        study.submit(self.root,self.key,token,['123'],'sure','',False)
        cmd=[sys.executable,'-X','utf8',str(ROOT/'scripts/agent.py'),'claim','--out',str(self.root)]
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(lambda _:json.loads(subprocess.check_output(cmd,timeout=20)),range(2)))
        self.assertEqual(sorted(r['action'] for r in results),['busy','reply'])
        first=next(r for r in results if r['action']=='reply')
        self.assertEqual(agent.legacy(self.root,token)['action'],'claim_required')
        Path(first['file']).write_text('第一步','utf8')
        renewed=agent.take(self.root,token,first['lease'])
        self.assertEqual(renewed['file'],first['file'])
        agent.release(self.root,token,first['lease'])
        second=agent.take(self.root)
        Path(first['file']).write_text('迟到的内容','utf8')
        self.assertEqual(Path(second['file']).read_text('utf8'),'第一步')
        for stale in (None,first['lease']):
            with self.assertRaises(ValueError):
                agent.apply(self.root,token,lease=stale)
        agent.apply(self.root,token,lease=second['lease'])
        with self.assertRaises(ValueError):
            agent.apply(self.root,token,lease=second['lease'])
        self.assertEqual(records.history(self.root)[0]['feedback'],'第一步')
        self.assertEqual(agent.take(self.root)['action'],'idle')

    def test_expired_claim(self):
        from unittest.mock import patch
        for n in ('3','4'):
            study.submit(self.root,self.key,n*32,['123'],'sure','',False)
        first=agent.take(self.root)
        self.assertNotEqual(first['id'],agent.take(self.root)['id'])
        Path(first['file']).write_text('保留进度','utf8')
        with patch('agent.time.time',return_value=first['until']+1):
            with self.assertRaises(ValueError):
                agent.apply(self.root,first['id'],lease=first['lease'])
            new=agent.take(self.root,first['id'])
            self.assertNotEqual(new['lease'],first['lease'])
            self.assertEqual(Path(new['file']).read_text('utf8'),'保留进度')

    def test_context_pages(self):
        token='8'*32
        book=records.load(self.root/'course.json')
        body='## 栈的次序\n'+'入栈→出栈📚\n'*1500
        book['topics'][0]['body']=body
        study.publish(self.root,book)
        study.request_question(self.root,'stack','基础',token)
        task=agent.take(self.root,token)
        self.assertLessEqual(len(study.encode(task)),agent.CONTEXT_LIMIT)
        self.assertNotIn('body',task)
        meta=task['deferred']['body']
        self.assertEqual(meta['chars'],len(body))
        def fetch(offset):
            return agent.context(self.root,token,task['lease'],'body',meta['revision'],offset)
        chunks=[]
        offset=0
        while offset is not None:
            page=fetch(offset)
            chunks.append(page['chunk'])
            offset=page['next_offset']
        self.assertEqual(''.join(chunks),body)
        for offset in (-1,len(body)):
            with self.assertRaises(ValueError):fetch(offset)
        book['topics'][0]['body']+='更新'
        study.publish(self.root,book)
        with self.assertRaisesRegex(ValueError,'版本变化'):fetch(0)
        agent.release(self.root,token,task['lease'])
        with self.assertRaisesRegex(ValueError,'认领已失效'):fetch(0)

    def test_context_json(self):
        values=['循环队列'+str(i) for i in range(1400)]
        packed=agent.compact(dict(existing=values,action='generate',answer=['A']))
        self.assertEqual(packed['deferred']['existing']['format'],'json')
        self.assertEqual(packed['answer'],['A'])
        self.assertEqual(json.loads(agent._content(values)),values)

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
    def test_reading_only_topic(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)
            records.write(out/'manifest.json',[dict(source='notes.md',sha256='abc',units=1)])
            from test_alignment import approve
            approve(out)
            path=Path(agent.prepare(out,'notes.md',1)['file'])
            draft=records.load(path)
            draft.update(title='队列',body='## 队列的次序\n先进先出。',focus=False)
            records.write(path,draft)
            agent.commit(out,path)
            topic=records.load(out/'course.json')['topics'][0]
            self.assertFalse(topic['focus'])
            self.assertEqual(topic['questions'],[])

    def test_first_topic(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);records.write(out/'manifest.json',[dict(source='第一章.md',sha256='abc',units=1)])
            from test_alignment import approve
            approve(out)
            path=Path(agent.prepare(out,'第一章.md',1)['file']);draft=records.load(path)
            with self.assertRaises(ValueError):agent.commit(out,path)
            self.assertFalse((out/'course.json').exists())
            draft.update(title='队列',body='先进先出。');draft['question'].update(stem='队列遵循什么规则？',answer=['先进先出'],hint='想想排队',explain='先到先服务',probe='和栈有何不同？')
            records.write(path,draft);agent.commit(out,path)
            self.assertTrue(agent.inspect(out)['ok'])
            with self.assertRaises(ValueError):agent.commit(out,path)
            self.assertEqual(len(records.load(out/'course.json')['topics']),1)
