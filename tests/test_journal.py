import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import journal,records,conversations

class Journal(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        records.write(self.root/'course.json',dict(topics=[dict(id='queue',title='队列',questions=[])]))
        self.data=dict(op='collect',source='https://chat.deepseek.com/share/example123',turns=[dict(question='为什么',answer='第一轮')])
        self.key=conversations.request(self.root,self.data)['id']
        self.file=self.root/'review.json'

    def draft(self):
        rows=journal.batch(self.root)['events']
        records.write(self.file,[dict(id=r['id'],revision=r['revision'],observation='观察结果',next_step='独立试做') for r in rows])
        return rows

    def test_incremental(self):
        self.draft();journal.apply(self.root,self.file)
        self.assertFalse(journal.batch(self.root)['events'])
        self.data['turns'].append(dict(question='继续',answer='答'))
        conversations.request(self.root,self.data)
        self.assertEqual([r['data']['question'] for r in self.draft()],['继续'])
        journal.apply(self.root,self.file)
        self.data['turns'][1]['answer']='答案补充'
        conversations.request(self.root,self.data)
        self.assertEqual(len(self.draft()),1)
        self.assertEqual(journal.page(self.root,{'id':[self.key]},'token').count('独立试做'),1)

    def test_association_invalidates(self):
        self.draft();journal.associate(self.root,dict(topic='queue',id=self.key).get)
        with self.assertRaises(ValueError):journal.apply(self.root,self.file)
        self.assertEqual(self.draft()[0]['topic'],'queue')
        journal.apply(self.root,self.file)
        with self.assertRaises(ValueError):journal.apply(self.root,self.file)
        self.assertIn('独立试做',journal.page(self.root,{'id':[self.key]},'token'))
        with self.assertRaises(ValueError):journal.associate(self.root,dict(topic='missing',id=self.key).get)

    def test_limit_and_notes(self):
        records.write(self.root/'notes/queue.json',dict(notes=[dict(id='abc',quote='摘录',note='批注')]))
        self.data['turns'] += [dict(question='Q',answer='X'*2000)]*10
        conversations.request(self.root,self.data)
        rows=self.draft();self.assertEqual(len(rows),8);self.assertEqual(rows[0]['kind'],'note');self.assertTrue(rows[-1]['truncated'])
        journal.apply(self.root,self.file);self.assertEqual(len(self.draft()),4)

    def test_profile_evidence(self):
        query={'profile':['1']}
        before=(self.root/'course.json').read_bytes()
        records.write(self.root/'notes/queue.json',dict(notes=[dict(id='abc',quote='队首',note='我的注释')]))
        self.draft()
        journal.apply(self.root,self.file)
        page=journal.page(self.root,query,'token')
        self.assertIn(self.key+'#turn-1',page)
        self.assertIn('我的注释',page)
        self.assertIn('Agent 观察',page)
        notes=journal.page(self.root,dict(query,topic=['queue']),'token')
        self.assertNotIn(self.key,notes)
        journal.associate(self.root,dict(topic='queue',id=self.key).get)
        turns=journal.page(self.root,dict(query,kind=['turn']),'token')
        self.assertNotIn('独立试做',turns)
        self.assertNotIn('我的注释',turns)
        self.assertEqual(before,(self.root/'course.json').read_bytes())

    def test_profile_paging(self):
        self.data['turns']+=[dict(question='题目'+str(i),answer='回答') for i in range(12)]
        conversations.request(self.root,self.data)
        page=journal.page(self.root,{'profile':['1']},'token')
        self.assertIn('下一页',page)
        self.assertEqual(page.count('回看答疑'),12)
        page=journal.page(self.root,{'profile':['1'],'start':['12']},'token')
        self.assertIn('上一页',page)
        self.assertEqual(page.count('回看答疑'),1)

    def test_search(self):
        self.assertIn(self.key,journal.page(self.root,{'q':['第一轮']},'token'))
        self.assertNotIn(self.key,journal.page(self.root,{'topic':['queue']},'token'))

    def test_manual_override(self):
        self.draft();entry=records.load(self.file)[0];entry.update(topic='queue',verify=True)
        records.write(self.file,[entry]);journal.apply(self.root,self.file)
        self.assertIn('Agent 关联',journal.page(self.root,{'id':[self.key]},'token'))
        journal.associate(self.root,dict(topic='',id=self.key).get)
        self.assertNotIn('Agent 关联',journal.page(self.root,{'id':[self.key]},'token'))
        entry['revision']=journal.batch(self.root)['events'][0]['revision'];records.write(self.file,[entry])
        with self.assertRaises(ValueError):journal.apply(self.root,self.file)

    def test_verification(self):
        import study,agent,practice,adaptive
        book=records.load(Path(__file__).resolve().parents[1]/'examples/stack-queue.json');t=book['topics'][0]
        records.write(self.root/'manifest.json',[dict(source=t['source'],sha256=t['sha256'],units=103)])
        from test_alignment import approve
        approve(self.root, [t['title'] for t in book['topics']])
        study.publish(self.root,book)
        self.draft();entry=records.load(self.file)[0];entry.update(topic='stack',verify=True)
        records.write(self.file,[entry]);journal.apply(self.root,self.file)
        self.assertIn('值得再练',practice.practice(self.root,{},'key'))
        token='a'*32
        for ident in (token,'b'*32):study.request_question(self.root,'stack','验证',ident)
        self.assertEqual(len(study.requests_for_agent(self.root)),1)
        task=agent.next_task(self.root,token)
        self.assertEqual(task['student_state']['verification']['direction'],'独立试做')
        records.write(Path(task['file']),dict(stem='A、B 依次入栈，第一次弹出哪个？',answer=['B'],options=['A','B'],hint='回忆栈顶',explain='B 最后入栈，先弹出。',probe='若再压入 C 呢？',basis=35))
        agent.apply(self.root,token)
        bank={k:(t,q) for k,t,q in study.items(records.load(self.root/'course.json'))}
        key=next(k for k,(_,q) in bank.items() if q.get('level')=='验证')
        self.assertEqual(adaptive.recommend(bank,[],bank,focus=journal.focus(self.root,bank,[]))[0],key)
        other=next(k for k,(t,q) in bank.items() if t['id']=='stack' and q['id']=='order')
        study.submit(self.root,other,'e'*32,['312'],'sure','',False)
        self.assertIn('值得再练',practice.practice(self.root,{},'key'))
        study.submit(self.root,key,'c'*32,['B'],'sure','',True)
        self.assertIn('值得再练',practice.practice(self.root,{},'key'))
        study.submit(self.root,key,'d'*32,['B'],'sure','',False)
        self.assertNotIn('值得再练',practice.practice(self.root,{},'key'))
