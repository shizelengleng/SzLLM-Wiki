import sys, unittest, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import adaptive, agent, study, records, practice

bank={k:({'id':'x' if k!='c' else 'y'}, {}) for k in 'acbd'}
def attempt(key,result='correct',**kw):
    return dict(question=key,payload=dict({'result':result,'confidence':'sure','assisted':False},**kw))

class Adaptive(unittest.TestCase):
    def test_targeted_steps(self):
        rows=[attempt('a','wrong'),attempt('b','review')]
        state=adaptive.profiles(bank,rows)['x']
        self.assertEqual(state['confident_errors'],1)
        self.assertEqual(state['next_steps'][0],'概念辨析')
        state=adaptive.profiles(bank,rows+[attempt('a'),attempt('d')])['x']
        self.assertEqual(state['recovered'],1)
        self.assertEqual(state['next_steps'][0],'延迟复测')
        self.assertEqual(adaptive.profiles(bank,[attempt('a',assisted=True)])['x']['next_steps'][0],'撤去提示独立作答')

    def test_repeats(self):
        rows=[attempt('a')]*4+[attempt('b',parent='chat')]
        self.assertEqual(adaptive.profiles(bank,rows)['x']['independent'],1)
        self.assertEqual(adaptive.profiles(bank,rows+[attempt('b')])['x']['strategy'],'迁移')
    def test_order(self):
        for row in [attempt('a','wrong'),attempt('a',assisted=True),attempt('a',confidence='unsure')]:
            self.assertEqual(adaptive.recommend(bank,[row],bank,'a')[0],'b')
            self.assertEqual(adaptive.recommend(bank,[row,attempt('c'),attempt('b')],bank,'b')[0],'a')
            self.assertEqual(adaptive.recommend(bank,[row],['c'],'a'),['c'])
        self.assertEqual(adaptive.profiles(bank,[attempt('a','review')])['x']['gaps'],0)
    def test_agent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);book=records.load(ROOT/'examples/stack-queue.json');k,t,q=next(study.items(book))
            records.write(root/'manifest.json',[dict(source=t['source'],sha256=t['sha256'],units=103)])
            from test_alignment import approve
            approve(root, [t['title'] for t in book['topics']])
            study.publish(root,book)
            token=study.submit(root,k,'a'*32,q['answer'],'sure','',True)
            self.assertEqual(agent.next_task(root,token)['student_state']['strategy'],'巩固')
            self.assertIn('下一题',practice.practice(root,{'result':[token]},'test'))

from datetime import date,datetime,timedelta

def on(day,**kwargs):
    return dict(attempt('a',**kwargs),created=datetime(2026,12,day,12).timestamp())

class Spaced(unittest.TestCase):
    def test_spacing(self):
        rows=[on(1),on(1),on(2),on(3)]
        self.assertEqual(adaptive.schedule(bank,rows)['a'],(date(2026,12,5),1))
        self.assertEqual(adaptive.recommend(bank,rows,['a'],today=date(2026,12,4)),[])
        self.assertEqual(adaptive.recommend(bank,rows,bank,plan=adaptive.schedule(bank,rows),today=date(2026,12,5))[0],'a')
        self.assertEqual(adaptive.schedule(bank,rows+[on(7)])['a'],(date(2026,12,14),2))
    def test_reset(self):
        for failed in [on(4,result='wrong'),on(4,assisted=True),on(4,confidence='unsure')]:
            rows=[on(1),on(2),failed]
            self.assertFalse(adaptive.schedule(bank,rows))
            self.assertEqual(adaptive.schedule(bank,rows+[on(4)])['a'],(date(2026,12,5),0))
    def test_pending(self):
        rows=[on(1),on(2,parent='chat'),on(3,result='review')]
        self.assertEqual(adaptive.schedule(bank,rows)['a'][1],0)
        self.assertFalse(adaptive.recommend(bank,rows,['a'],today=date(2026,12,5)))
    def test_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);book=records.load(ROOT/'examples/stack-queue.json');k,t,q=next(study.items(book))
            records.write(root/'manifest.json',[dict(source=t['source'],sha256=t['sha256'],units=103)])
            from test_alignment import approve
            approve(root, [t['title'] for t in book['topics']])
            study.publish(root,book)
            for i,(key,_,question) in enumerate(study.items(book)):
                token=study.submit(root,key,f'{i:032x}',question['answer'],'sure','',False)
            self.assertIn('mode=free',practice.practice(root,{},'test'))
            path=root/'attempts'/('0'*32+'.json');row=records.load(path);row['created']-=3*86400;records.write(path,row)
            self.assertNotIn('题到期',practice.practice(root,{},'test'))
            self.assertEqual(agent.next_task(root,'0'*32)['student_state']['due_reviews'],0)
