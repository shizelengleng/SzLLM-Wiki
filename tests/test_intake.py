import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import agent,records,study,question_bank,practice

class Intake(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        records.write(self.root/'manifest.json',[dict(source=x,sha256=x,units=3) for x in ('书','卷','解')])
        from test_alignment import approve
        approve(self.root)
        self.path=Path(agent.prepare(self.root,'书',1)['file'])
        self.topic=records.load(self.path);self.topic.update(title='队列',body='队列先进先出。',question=None)
        self.q=dict(number='一、1',origin='原题',page=2,stem='1、2 依次入队，先出哪个？',options=['1','2'],answer=['1'],basis=3,hint='看队首',explain='先入先出',probe='如何判空？')

    def commit(self,d,path=None):
        path=path or self.path;records.write(path,d);return agent.commit(self.root,path)

    def test_type_backfill(self):
        self.topic['questions']=[self.q]
        self.commit(self.topic)
        old=next(study.items(records.load(self.root/'course.json')))[0]
        study.submit(self.root,old,'e'*32,['1'],'sure','',False)
        self.assertEqual(agent.audit(self.root)['question_types']['missing_originals'],1)
        self.q.update(source_type='选择题',question_type='单选')
        self.assertEqual(self.commit(self.topic)['added'],0)
        book=records.load(self.root/'course.json')
        self.assertEqual(next(study.items(book))[0],old)
        self.assertEqual(agent.audit(self.root)['question_types']['mapping'][0]['source_type'],'选择题')
        self.q.update(source_type='简答')
        with self.assertRaises(ValueError):self.commit(self.topic)

    def test_types_pending(self):
        self.topic['questions']=[dict(self.q,answer=[],source_type='<综合>',question_type='单选')]
        self.commit(self.topic)
        html=practice.practice(self.root,dict(papers=['pending']),'t')
        self.assertIn('&lt;综合&gt;',html)
        self.topic['questions']=[self.q]
        self.commit(self.topic)
        self.assertEqual(agent.audit(self.root)['question_types']['published']['原题'],{'单选':1})

    def test_provenance(self):
        self.topic.update(source_kind='教师资料',provided_by='教师',questions=[
            dict(self.q,source_kind='教材',source_note='<书名> 3.2'),
            dict(self.q,number='二',stem='讲义题'),
            dict(self.q,number='三',stem='自拟',origin='AI生成')])
        self.commit(self.topic)
        report=agent.audit(self.root)['question_types']
        self.assertEqual(report['provenance_gaps'],0)
        self.assertEqual({(r['source_kind'],r['provided_by'],r['count']) for r in report['provenance']},
                         {('教材','教师',1),('教师资料','教师',1)})
        self.topic['questions'][2]['provided_by']='教师'
        with self.assertRaises(ValueError):self.commit(self.topic)

    def test_provenance_pending(self):
        self.topic['questions']=[dict(self.q,answer=[],source_kind='教材',source_note='<书名>')]
        self.commit(self.topic)
        self.assertIn('&lt;书名&gt;',practice.practice(self.root,dict(papers=['pending']),'t'))
        self.topic['questions']=[self.q]
        self.commit(self.topic)
        report=agent.audit(self.root)['question_types']
        self.assertEqual(report['provenance_preview'][0]['missing'],['provided_by'])
        self.assertEqual(report['provenance'][0]['provided_by'],'待核实')
        self.q.update(provided_by='教师')
        self.assertEqual(self.commit(self.topic)['added'],0)
        self.q.update(source_kind='教师资料')
        with self.assertRaises(ValueError):self.commit(self.topic)

    def test_extra_locations(self):
        self.topic['questions']=[self.q]
        self.commit(self.topic)
        old=next(study.items(records.load(self.root/'course.json')))[0]
        ref=dict(source='卷',sha256='卷',page=1,number='<二>',provided_by='教师')
        self.q.update(also_seen=[ref],answer_kind='教材参考答案')
        self.commit(self.topic)
        self.commit(self.topic)
        self.assertEqual(next(study.items(records.load(self.root/'course.json')))[0],old)
        report=agent.audit(self.root)['question_types']
        self.assertEqual(report['answer_sources'],{'教材参考答案':1})
        self.assertEqual(report['originals_by_source']['卷']['additional'],1)
        html=practice.practice(self.root,dict(papers=['all']),'t')
        self.assertIn('&lt;二&gt;',html)
        self.assertIn('教材参考答案',html)
        for refs in ([],[ref,ref],[ref,dict(ref,page=4)],[dict(ref,sha256='错')]):
            self.q.update(also_seen=refs)
            with self.assertRaises(ValueError):self.commit(self.topic)
        self.q.update(also_seen=[ref,dict(ref,page=2)])
        self.commit(self.topic)
        self.assertEqual(agent.audit(self.root)['question_types']['extra_locations'],2)

    def test_false_answer_label(self):
        self.topic['questions']=[dict(self.q,origin='AI生成',answer_kind='教师参考答案')]
        with self.assertRaises(ValueError):self.commit(self.topic)

    def test_candidate_only(self):
        a=dict(self.q,source='书',id='a')
        b=dict(a,id='b',source='卷',options=['2','1'])
        book=dict(topics=[dict(questions=[a,b])])
        self.assertEqual(len(question_bank.cross_source_candidates(book)),1)
        self.assertEqual(len(book['topics'][0]['questions']),2)
        b['stem']='另一题'
        self.assertFalse(question_bank.cross_source_candidates(book))

    def test_batch(self):
        self.topic['questions']=[self.q,dict(self.q,number='二',stem='改编示例',origin='改编'),dict(self.q,number='三',stem='自拟示例',origin='AI生成')]
        self.assertEqual(self.commit(self.topic)['added'],3)
        self.assertEqual(self.commit(self.topic)['added'],0)
        for bank,stem in [('original',self.q['stem']),('adapted','改编示例'),('ai','自拟示例')]:
            html=practice.practice(self.root,dict(bank=[bank]),'token')
            self.assertIn(stem,html);self.assertEqual(html.count('class="item"'),1)
        old=next(study.items(records.load(self.root/'course.json')))[0]
        study.submit(self.root,old,'d'*32,['1'],'sure','',False)
        self.topic['questions'].append(dict(self.q,number='四',stem='第四题'))
        self.assertEqual(self.commit(self.topic)['added'],1)
        self.assertEqual(next(study.items(records.load(self.root/'course.json')))[0],old)
        self.assertIn('答对了',practice.practice(self.root,dict(result=['d'*32]),'token'))

    def test_paper_first(self):
        path=Path(question_bank.prepare(self.root,'卷')['file']);paper=records.load(path)
        paper['questions']=[dict(self.q,stem="待校正的转录",answer=[],score=5)]
        self.assertEqual(self.commit(paper,path)['pending'],1)
        self.assertFalse(list(study.items(records.load(self.root/'course.json'))))
        self.assertIn('5 分',practice.practice(self.root,dict(papers=['pending']),'t'))
        topic=self.commit(self.topic)['topic']
        paper['questions']=[dict(self.q,topic=topic,score=5,basis_source='解',basis_sha256='解')]
        self.assertEqual(self.commit(paper,path)['pending'],0)
        key=next(study.items(records.load(self.root/'course.json')))[0]
        self.assertIn('/read/1?n=2',practice.practice(self.root,dict(q=[key]),'t'))
        study.submit(self.root,key,'a'*32,['1'],'sure','',False)
        self.assertIn('/read/2?n=3',practice.practice(self.root,dict(result=['a'*32]),'t'))
        self.assertEqual(self.commit(paper,path)['added'],0)
        paper['questions'][0]['answer']=['2']
        with self.assertRaises(ValueError):self.commit(paper,path)

    def test_invalid_batch(self):
        for item in (self.q,dict(self.q,number='二',basis=4),dict(self.q,number='二',basis_source='解',basis_sha256='过期')):
            self.topic['questions']=[self.q,item]
            with self.assertRaises(ValueError):self.commit(self.topic)
            self.assertFalse((self.root/'course.json').exists())

    def test_previous_course_and_old_draft(self):
        import copy
        tid=self.commit(self.topic)['topic'];book=records.load(self.root/'course.json')
        path=Path(question_bank.prepare(self.root,'卷')['file']);paper=records.load(path)
        paper['questions']=[dict(self.q,topic=tid,answer=[])]
        self.commit(paper,path)
        self.assertEqual(records.load(self.root/'history/course.previous.json'),book)
        study.publish(self.root,copy.deepcopy(book))
        current=records.load(self.root/'course.json');self.assertTrue(current['papers'])
        with self.assertRaises(ValueError):study.publish(self.root,dict(book,papers={}))
        paper['questions']=[dict(self.q,topic=tid)];self.commit(paper,path)
        with self.assertRaises(ValueError):study.publish(self.root,book)
        self.assertEqual(len(list(study.items(records.load(self.root/'course.json')))),1)

    def test_answered_question_protected(self):
        self.topic['questions']=[self.q];self.commit(self.topic)
        book=records.load(self.root/'course.json');key=next(study.items(book))[0]
        study.submit(self.root,key,'f'*32,['1'],'sure','',False)
        book['topics'][0]['questions'][0]['answer']=['2']
        with self.assertRaises(ValueError):study.publish(self.root,book)
        self.assertEqual(next(study.items(records.load(self.root/'course.json')))[0],key)
