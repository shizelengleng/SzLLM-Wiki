import sys,tempfile,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import knowledge as kb, records, study, practice, agent

class WikiTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.book=records.load(ROOT/'examples/stack-queue.json');self.t=self.book['topics'][0]
        self.refs=[dict(source=self.t['source'],sha256=self.t['sha256'],units=103),dict(source='讲义.pdf',sha256='b'*64,units=1,folder='extra')]
        records.write(self.root/'manifest.json',self.refs)
        records.save(self.root/'extra'/'blocks.jsonl',study.encode(dict(number=1,method='native',text='栈的定义。')))
        from test_alignment import approve
        approve(self.root, [t['title'] for t in self.book['topics']])
        study.publish(self.root,self.book)
    def change(self,op,**kw):
        fields=dict(topic=self.t['id'],op=op,revision=kb.digest(kb.read(self.root,self.t)))
        fields.update(kw);kb.mutate(self.root,lambda k:fields.get(k,''))
    def test_quote(self):
        self.t.update(body='栈的定义。[@a]',evidence={'a':dict(kind='原文',quote='栈的定义。',refs=[dict(source='讲义.pdf',sha256='b'*64,page=1)])})
        study.publish(self.root,self.book)
        self.t['evidence']['a']['refs'][0]['page']=2
        with self.assertRaises(ValueError):study.publish(self.root,self.book)
        self.t['evidence']['a']['refs'][0]['page']=1
        self.t['body']='无依据。[@a]';self.t['evidence']['a']['quote']='无依据。'
        with self.assertRaises(ValueError):study.publish(self.root,self.book)
    def test_protection(self):
        old=self.t['body'];self.change('note',quote='栈',note='回顾');self.change('edit',body='个人修订')
        study.publish(self.root,self.book);self.assertEqual(kb.read(self.root,self.t),'个人修订')
        with self.assertRaises(ValueError):self.change('edit',revision=kb.digest(old),body='过期')
        self.change('lock',quote='个人')
        with self.assertRaises(ValueError):self.change('edit',body='清空')
        self.change('unlock',quote='个人');version=next((self.root/'history'/self.t['id']).glob('*.md')).stem
        self.change('restore',version=version);self.assertEqual(kb.read(self.root,self.t),old.strip())
        self.assertEqual(kb.state(self.root,self.t)[1]['notes'][0]['note'],'回顾')
    def test_preflight(self):
        other=self.book['topics'][1];orig=self.t['body'];self.t['body']='新内容'
        records.save(kb.topicfile(self.root,other),'手改');other['body']='Agent 新内容'
        with self.assertRaises(ValueError):study.publish(self.root,self.book)
        self.assertEqual(kb.read(self.root,self.t),orig.strip());self.assertEqual(kb.read(self.root,other),'手改')
    def test_progress(self):
        keys=[k for k,t,q in study.items(self.book)];self.t['body']='文本更新';study.publish(self.root,self.book)
        self.assertEqual(keys,[k for k,t,q in study.items(self.book)])
    def test_read_only_topic(self):
        for t in self.book['topics']:t['questions']=[]
        study.publish(self.root,self.book);self.assertIn('准备练习',practice.practice(self.root,{},'x'))
        self.assertIn('暂未收录练习',practice.practice(self.root,{'wiki':['1']},'x'))
    def test_resume(self):
        for ch in 'ab':study.request_question(self.root,self.t['id'],'基础',ch*32)
        self.assertEqual(len(agent.queue(self.root)['tasks']),2)
        job=agent.next_task(self.root,'b'*32);path=Path(job['file']);records.save(path,'未完成草稿')
        self.assertEqual(Path(agent.next_task(self.root,'b'*32)['file']).read_text('utf8'),'未完成草稿')
        self.assertEqual(agent.next_task(self.root)['id'],'a'*32)
    def test_render(self):
        self.assertNotIn('<script>',kb.render('<script>1</script>',{}))
        self.assertIn('原文',kb.render('定义[@a]',{'a':'原文'}))
