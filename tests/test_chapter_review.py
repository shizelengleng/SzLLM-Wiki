import sys, unittest, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import chapter_review as cr
from records import write, load

class ChapterReview(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.path=self.root/'course.json'
        self.log=self.root/'chapter-reviews.json'
        write(self.root/'manifest.json',[dict(source='书',units=1,sha256='x')])
        self.t=dict(id='a',chapter='章',source='书',pages=[1],title='页',body='## 节\n内容',
                    questions=[dict(id=str(i),stem='题',answer=['甲']) for i in range(3)])
        write(self.path,dict(topics=[self.t]))

    def rows(self):
        result=cr.run(self.root,'章',limit=2)
        self.assertEqual(result['remaining'],1)
        self.assertFalse(self.log.exists())
        return [dict(row,checks=[dict(section='节',verdict='直接支持',basis='依据',action='保留')]) for row in result['items']]

    def test_review_mapping_expires(self):
        rows=self.rows()
        rows[1]['checks'][0]['verdict']='错节'
        result=cr.run(self.root,'章',rows)
        self.assertEqual(result['bindings'],[dict(topic='a',question='0',sections=['节'])])
        self.t['questions'][0]['stem']='改题'
        write(self.path,dict(topics=[self.t]))
        self.assertFalse(cr.run(self.root,'章')['bindings'])

    def test_blueprint_and_review_union(self):
        plan=[dict(chapter='章',concept='页',refs=[dict(source='书',page=1)],
                   anchors=[dict(title='页',section='节',questions=['0'])])]
        bindings=[dict(topic='a',question=q,sections=['节']) for q in ('0','1','2')]
        bindings[2]['sections']=['错节']
        result=cr.editorial.review([self.t],plan,bindings)
        self.assertEqual((result['mapped_questions'],result['review_only'],result['unresolved']),(1,1,1))
        self.assertEqual(result['missing_preview'][0]['question'],'2')
        self.assertEqual(cr.editorial.review([self.t],[],bindings)['unresolved'],3)

    def test_recheck_trail_and_samples(self):
        import agent
        history={'k':[dict(verdict='revise',revision='a',finding='缺条件'),
                      dict(verdict='supported',revision='b',finding='已复验',action='保留')]}
        result=agent.recheck_trail(history,{'k':dict(topic='x',state='stale')})
        self.assertEqual(result[0]['state'],'stale')
        self.assertTrue(result[0]['content_revision_changed'])
        self.assertEqual(result[0]['finding'],'缺条件')
        questions=[dict(id=i,origin='AI生成',angle='判断',options=['A','B']) for i in ['1','2']]
        sample=agent.teaching_samples(dict(topics=[dict(self.t,questions=questions),dict(self.t,chapter='拓展',questions=[])]))
        self.assertEqual(sample[0]['repeated_angles'],['判断'])
        self.assertIsNone(sample[1]['question'])

    def test_independent(self):
        with self.assertRaises(ValueError):
            cr.prose(self.root,'章',independent=True)
        data=cr.alignment.state(self.root)
        data['rounds']['scope']=dict(reply='确认本轮',proposal=dict(review_mode='spot'))
        write(self.root/'alignment.json',data)
        write(self.path,dict(topics=[self.t,dict(self.t,id='b',focus=True)]))
        page=cr.prose(self.root,'章',independent=True)['items'][0]
        self.assertEqual(page['topic'],'b')
        row=dict(page,comparison='条件',basis='定义',scaffold='例子',action='保留',verdict='supported')
        with self.assertRaises(ValueError):
            cr.prose(self.root,'章',[row],independent=True)
        row.update(reviewer='审稿人',finding='核对定义')
        self.assertFalse(cr.prose(self.root,'章',[row],independent=True)['items'])
        self.assertEqual(cr.prose(self.root,'章')['counts']['pending'],2)
        data['rounds']['scope']['proposal']['review_mode']='full'
        write(self.root/'alignment.json',data)
        self.assertEqual(len(cr.prose(self.root,'章',independent=True,include_done=True)['items']),2)

    def test_prose(self):
        self.t['questions']=[]
        write(self.path,dict(topics=[self.t]))
        page=cr.prose(self.root,'章')['items'][0]
        self.assertFalse(self.log.exists())
        row=dict(page,comparison='条件',basis='定义',scaffold='例子',action='保留',verdict='supported')
        for bad in (dict(row,basis=' '),row):
            with self.assertRaises(ValueError):
                cr.prose(self.root,'章',[row,bad])
            self.assertFalse(self.log.exists())
        self.assertFalse(cr.prose(self.root,'章',[row])['items'])
        with self.assertRaises(ValueError):
            cr.prose(self.root,'章',[row])
        self.t['body']+='原页'
        write(self.path,dict(topics=[self.t]))
        item=cr.prose(self.root,'章')['items'][0]
        self.assertEqual(item['state'],'stale')
        self.assertEqual(item['cues'],['原页'])

    def test_resume(self):
        rows=self.rows()
        rows[1]['checks'][0]['verdict']='错节'
        result=cr.run(self.root,'章',rows)
        self.assertEqual(result['counts'],dict(pending=1,supported=1,revise=1,stale=0))
        self.assertEqual(result['items'][0]['question'],'2')
        with self.assertRaises(ValueError):cr.run(self.root,'章',rows)
        self.t['questions'][0]['answer']=['乙']
        write(self.path,dict(topics=[self.t]))
        self.assertEqual(cr.run(self.root,'章')['counts']['stale'],1)
        self.t['body']+='改'
        write(self.path,dict(topics=[self.t]))
        self.assertEqual(cr.run(self.root,'章')['counts']['stale'],2)
        self.assertEqual(len(load(self.log)),2)

    def test_atomic(self):
        rows=self.rows()
        for bad in (dict(rows[1],checks=[]),rows[0],dict(rows[1],revision='旧')):
            with self.assertRaises(ValueError):cr.run(self.root,'章',[rows[0],bad])
            self.assertFalse(self.log.exists())

    def test_sources(self):
        rows=self.rows()
        write(self.root/'manifest.json',[dict(source='书',units=1,sha256='y')])
        with self.assertRaises(ValueError):cr.run(self.root,'章',rows)
        self.assertFalse(self.log.exists())

    def test_legacy_title(self):
        self.t.pop('chapter')
        write(self.path,dict(title='章',topics=[self.t]))
        rows=self.rows()
        with self.assertRaises(ValueError):cr.run(self.root,'章',rows,offset=1)
        self.assertEqual(cr.run(self.root,'章',rows)['counts']['supported'],2)
