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
        from test_alignment import approve
        approve(self.root, [t['title'] for t in self.book['topics']])
        study.publish(self.root,self.book)
        self.keys=[k for k,t,q in study.items(self.book)]
    def test_import_revised_topic_preserves_keys(self):
        topic=self.book['topics'][0]
        topic['body']+='\n\n补充说明'
        with tempfile.TemporaryDirectory() as directory:
            dest=Path(directory)
            (dest/'manifest.json').write_bytes((self.root/'manifest.json').read_bytes())
            from test_alignment import approve
            approve(dest, [t['title'] for t in self.book['topics']])
            study.publish(dest,self.book)
            topic['version_body']='外部的错误版本'
            study.publish(dest,self.book)
            self.assertEqual(self.keys,[k for k,_,_ in study.items(study.load(dest/'course.json'))])

    def test_written_response_editor(self):
        q=dict(stem='说明算法',answer=['第一步\n第二步'])
        self.assertTrue(practice.written_response(q))
        self.assertTrue(practice.written_response(dict(q,answer=['甲'],stem='名词解释　栈')))
        self.assertFalse(practice.written_response(dict(q,answer=['42'])))
        self.assertFalse(practice.written_response(dict(q,parts=[{},{}])))
        self.assertFalse(practice.written_response(dict(q,options=['甲','乙'])))

    def test_directory_filters(self):
        t=self.book['topics'][0]
        t['chapter']='第一章 & 栈'
        study.publish(self.root,self.book)
        page=practice.practice(self.root,{},'token')
        self.assertIn('data-progress="new" data-chapter="第一章 &amp; 栈"',page)
        self.assertIn('class="index-tools" hidden',page)
        study.submit(self.root,self.keys[0],'a'*32,['312'],'sure','',False)
        self.assertIn('data-progress="started"',practice.practice(self.root,{},'token'))

    def test_assessment_batch(self):
        import agent, records
        t=self.book['topics'][0]
        token='e'*32
        for i in range(5):
            t['questions'].append(dict(id=f'seed-{i}',stem=f'题目{i}',answer=['1'],options=[],integer=True,
                origin='AI生成',basis=t['pages'][0],page=t['pages'][0],hint='提示',probe='追问',explain='讲解'))
        study.publish(self.root,self.book)
        keys=[k for k,_,q in study.items(self.book) if q['id'].startswith('seed-')]
        for i,k in enumerate(keys[:2]+keys[:1]):
            study.submit(self.root,k,f'{i:032x}',['1'],'sure','',False)
        def request(ident):study.request_question(self.root,t['id'],'自适应',ident)
        with self.assertRaises(ValueError):request(token)
        study.submit(self.root,keys[-1],'c'*32,['2'],'sure','把下标当作长度',False)
        html=practice.practice(self.root,{'bank':['ai'],'scope':[t['id']]},token)
        self.assertIn('申请自适应测评',html)
        request(token);request('d'*32)
        for i in range(8):
            study.submit(self.root,keys[0],f'{100+i:032x}',['1'],'sure','',False)
        self.assertEqual(len(study.requests_for_agent(self.root)),1)
        task=agent.next_task(self.root)
        self.assertEqual(task['student_state']['strategy'],'巩固')
        self.assertEqual(len(task['attempts']),3)
        missed=next(attempt for attempt in task['attempts'] if attempt['stem']=='题目4')
        self.assertEqual((missed['answer'],missed['standard'],missed['outcome']),(['2'],['1'],'答错'))
        self.assertEqual(missed['reasoning'],'把下标当作长度')
        path=Path(task['file']);draft=records.load(path)
        for j,q in enumerate(draft):q.update(angle=str(j),stem=f'测评{j}',answer=['1'],hint='提示',probe='追问',explain='解析')
        draft[2]['angle']='0';records.write(path,draft)
        with self.assertRaises(ValueError):agent.apply(self.root,token)
        self.assertEqual(records.load(self.root/'course.json'),self.book)
        draft[2]['angle']='2';records.write(path,draft)
        self.assertEqual(agent.apply(self.root,token)['count'],3)
        self.assertEqual(len(study.requests_for_agent(self.root)[0]['questions']),3)
        with self.assertRaises(ValueError):request('d'*32)

    def test_subjective_verdict_updates_review_plan(self):
        import adaptive, agent, records
        bank = {k:(t,q) for k,t,q in study.items(self.book)}
        key = next(k for k,(_,q) in bank.items() if not q.get('options'))
        for i, verdict in enumerate(('wrong','correct'),1):
            token = f'{i:032x}'
            study.submit(self.root,key,token,['先压栈再弹出'],'sure','',False)
            task = agent.next_task(self.root,token)
            self.assertIn(verdict, task['verdict_options'])
            records.save(Path(task['file']), '核对入栈与出栈的先后顺序。')
            agent.apply(self.root,token,verdict)
            rows=study.history(self.root)
            self.assertEqual(rows[-1]['payload']['result'],'review')
            self.assertEqual(rows[-1]['verdict'],verdict)
            html=practice.practice(self.root,{'result':[token]},'x')
            self.assertIn(f'data-result="{verdict}"',html)
            self.assertIn('已由宿主 Agent 复核',html)
            self.assertEqual(key in adaptive.schedule(bank,rows),verdict=='correct')

    def test_retry_wrong_preserves_filters(self):
        key=self.keys[0]
        ident='f'*32
        study.submit(self.root,key,ident,['123'],'sure','',False)
        topic=self.book['topics'][0]['id']
        page=practice.practice(self.root,dict(result=[ident],mode=['free'],bank=['original'],scope=[topic]),'x')
        self.assertIn(f'<a class="verdict" data-result="wrong" href="/study?q={key}&amp;mode=free&amp;bank=original&amp;scope={topic}">',page)
        self.assertEqual(len(study.history(self.root)),1)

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
        home=practice.practice(self.root,{},'x')
        self.assertIn('待重练 1',home)
        self.assertIn('待讲评 1',home)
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

    def test_compound_results_keep_each_answer(self):
        question = self.book['topics'][0]['questions'][0]
        question.pop('options', None)
        question.pop('multi', None)
        question.pop('integer', None)
        question['answer'] = ['1012']
        question['parts'] = [
            dict(prompt='写出推导', standard='1000 + 3 × 4', grading='agent'),
            dict(prompt='填写地址', standard='1012', grading='integer'),
        ]
        study.publish(self.root, self.book)
        key = next(key for key, _, _ in study.items(self.book))
        token = 'b' * 32
        with self.assertRaises(ValueError):
            study.submit(self.root, key, token, [' ', '1016'], 'sure', '', False)
        study.submit(self.root, key, token, ['1000 + 4 × 4', '1016'], 'sure', '', False)
        payload = study.history(self.root)[0]['payload']
        self.assertEqual(payload['result'], 'review')
        self.assertEqual([step['result'] for step in payload['steps']], ['review', 'wrong'])
