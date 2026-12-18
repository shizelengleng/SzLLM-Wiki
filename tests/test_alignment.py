from pathlib import Path
import sys, unittest, tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import agent, alignment, records


def propose(root, stage, titles=None):
    data={field:alignment.OPTIONS.get(field,['测试内容'])[0] for field in alignment.FIELDS[stage]}
    if stage=='wiki':
        source=records.load(root/'manifest.json')[0]['source']
        data['blueprint']=[dict(chapter='章节', concept='概念', priority='普通',reason='测试',titles=titles or ['队列'],
                                refs=[dict(source=source,page=1)])]
    return alignment.change(root,'propose',stage,data)['revision']


def approve(root,titles=None):
    for stage in alignment.FIELDS:
        revision=propose(root,stage,titles)
        alignment.change(root,'confirm',stage,revision=revision,reply='确认本轮')


class Alignment(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        records.write(self.root/'manifest.json',[dict(source='书',sha256='abc',units=1)])

    def test_sample_check(self):
        data=dict(rounds=dict(wiki=dict(reply='确认本轮',proposal=dict(sample_title='队列',sample='定义\n案例'))))
        topic=dict(title='队列',id='q',body='定义  \r\n案例')
        book=dict(topics=[topic])
        self.assertEqual(alignment.sample_status(data,book)['state'],'matched')
        topic['body']='定义'
        self.assertEqual(alignment.sample_status(data,book)['state'],'changed')
        book['topics']=[]
        self.assertEqual(alignment.sample_status(data,book)['state'],'missing')

    def test_roles(self):
        root=self.root
        for bad in ({'未知':['例题']},{'书':['例题','例题']},{'书':[]}):
            with self.assertRaises(ValueError):alignment.validate_roles(root,bad)
        d={k:alignment.OPTIONS.get(k,['内容'])[0] for k in alignment.FIELDS['scope']}
        d['source_roles']={'书':['定义','习题']}
        rev=alignment.change(root,'propose','scope',d)['revision']
        alignment.change(root,'confirm','scope',revision=rev,reply='确认本轮')
        self.assertEqual(alignment.handoff(root)['unassigned_sources'],[])

    def test_handoff(self):
        root=self.root
        propose(root,'scope')
        self.assertEqual(alignment.handoff(root)['next_action'],'wait_student')
        self.assertFalse((root/'course.json').exists())

    def test_resume_snapshot(self):
        root=self.root
        approve(root,['队列','栈'])
        self.assertTrue(alignment.handoff(root)['check_inventory'])
        records.write(root/'wiki-plan.json',{})
        book=dict(topics=[dict(title='队列',id='q')])
        records.write(root/'course.json',book)
        result=alignment.handoff(root)
        self.assertEqual(result['missing_preview'],['栈'])
        self.assertNotIn('blueprint',result['confirmed']['wiki'])
        book['topics'].append(dict(title='栈',id='s'))
        records.write(root/'course.json',book)
        self.assertEqual(alignment.handoff(root)['next_action'],'audit_course')
        book['topics'][1]['questions']=[dict(id='a',origin='原题')]
        records.write(root/'course.json',book)
        self.assertEqual(alignment.handoff(root)['next_action'],'check_questions')
        self.assertEqual(alignment.handoff(root)['published_questions']['原题'],1)
        records.write(root/'manifest.json',[dict(source='书',sha256='changed',units=2)])
        result=alignment.handoff(root)
        self.assertFalse(result['confirmed'])
        self.assertEqual(result['previous_versions'],1)
        self.assertEqual(result['published_pages'],2)

    def test_default_spot_only_after_confirmation(self):
        self.assertEqual(alignment.status(alignment.state(self.root))['proposed_review_mode'],'spot')
        rev=propose(self.root,'scope')
        data=alignment.state(self.root)
        self.assertEqual(alignment.review_policy(data),'self')
        self.assertEqual(data['rounds']['scope']['proposal']['review_mode'],'spot')
        result=alignment.change(self.root,'confirm','scope',revision=rev,reply='确认本轮')
        self.assertEqual(result['review_mode'],'spot')
        data=alignment.state(self.root)
        data['rounds']['scope']['proposal'].pop('review_mode')
        self.assertEqual(alignment.review_policy(data),'self')
        proposal=dict(data['rounds']['scope']['proposal'],review_mode='self')
        rev=alignment.change(self.root,'propose','scope',proposal)['revision']
        result=alignment.change(self.root,'confirm','scope',revision=rev,reply='确认本轮')
        self.assertEqual(result['review_mode'],'self')

    def test_disclosure(self):
        root = Path(__file__).resolve().parents[1]
        release = (root/'release-files.txt').read_text('utf8').splitlines()
        for stage in alignment.FIELDS:
            result = alignment.status(alignment.state(self.root))
            self.assertEqual(result['stage'],stage)
            self.assertFalse(result['awaiting_student'])
            revision = propose(self.root,stage)
            self.assertEqual(result['next_action'],'prepare_proposal')
            waiting=alignment.status(alignment.state(self.root))
            self.assertTrue(waiting['awaiting_student'])
            self.assertEqual(waiting['next_action'],'wait_student')
            self.assertEqual(waiting['revision'],revision)
            self.assertFalse(waiting['read_next'])
            result = alignment.change(self.root,'confirm',stage,revision=revision,reply='确认本轮')
        self.assertTrue(result['ready'])
        self.assertEqual(result['next_action'],'resume_build')
        self.assertEqual(result['read_next'],['references/build.md'])
        self.assertIn('references/setup.md',release)
        for names in alignment.READ.values():
            for name in names:
                file = 'references/'+name+'.md'
                self.assertIn(file,release)
                self.assertTrue((root/file).is_file())
        self.assertNotIn('questions',alignment.READ['scope'])

    def test_no_commit(self):
        with self.assertRaisesRegex(ValueError,'等待学生'):
            agent.study.publish(self.root,dict(title='空课',topics=[]))
        file=Path(agent.prepare(self.root,'书',1)['file'])
        with self.assertRaisesRegex(ValueError,'等待学生'):
            agent.commit(self.root,file,reviewed=True)
        self.assertFalse((self.root/'course.json').exists())

    def test_redraft(self):
        with self.assertRaises(ValueError):
            propose(self.root,'wiki')
        approve(self.root)
        alignment.require(self.root)
        with self.assertRaisesRegex(ValueError,'不在已确认'):
            agent.study.publish(self.root,dict(topics=[dict(id='x',title='未讨论的新章')]))
        old=propose(self.root,'wiki')
        new=propose(self.root,'wiki')
        with self.assertRaises(ValueError):
            alignment.change(self.root,'confirm','wiki',revision=old,reply='确认本轮')
        with self.assertRaises(ValueError):
            alignment.change(self.root,'confirm','wiki',revision=new,reply='不同意，请修改')
        alignment.change(self.root,'confirm','wiki',revision=new,reply='确认本轮')
        with self.assertRaisesRegex(ValueError,'practice'):
            alignment.require(self.root)
        records.write(self.root/'manifest.json',[])
        with self.assertRaisesRegex(ValueError,'scope'):
            alignment.require(self.root)

    def test_blueprint(self):
        item=dict(chapter='一',concept='甲',reason='测试',priority='重点',refs=[dict(source='书',page=1)])
        for items in ([],[item,item],[dict(item,refs=[dict(source='书',page=2)])]):
            with self.assertRaises(ValueError):
                alignment.validate_blueprint(self.root,items)

    def test_practice_append_only(self):
        topic=dict(title='原页',questions=[dict(id='old')])
        records.write(self.root/'course.json',dict(topics=[topic]))
        for changed in (dict(topic,title='新页'),dict(topic,questions=[])):
            with self.assertRaisesRegex(ValueError,'只允许追加'):
                agent.study._publish(self.root,dict(topics=[changed]),practice_only=True)

    def test_multi_patterns(self):
        def report(keys):
            qs = [dict(origin='AI生成', options=list('ABCDE'[:size]), multi=True,
                       answer=list(key)) for size, key in keys]
            return agent.quality(dict(topics=[dict(title='页', questions=qs)]))
        result = report([(4,'CBA'), (5,'ABCD')]*5)
        self.assertEqual(result['multi_choice']['4选项/ABC'], 5)
        self.assertIn('10/10', result['review'][0])
        self.assertTrue(report([(4,'BD')]*8)['review'])
        self.assertFalse(report([(4,'AB'), (4,'BD')]*5)['review'])
        self.assertFalse(report([(4,'AB')]*7)['review'])

    def test_quality(self):
        q=dict(origin='AI生成',options=list('1234'),answer=['1'])
        report=agent.quality(dict(topics=[dict(title='页',focus=True,questions=[q]*3)]*5))
        self.assertEqual(len(report['review']),3)
        self.assertEqual(report['single_choice'],{'A':15})
