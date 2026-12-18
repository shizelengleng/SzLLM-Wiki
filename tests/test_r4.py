import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import adaptive, agent, practice, records, study


class LearningState(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root=Path(directory.name)
        book=records.load(ROOT/'examples/stack-queue.json')
        self.bank={k:(t,q) for k,t,q in study.items(book)}
        self.key=next(k for k,(_,q) in self.bank.items() if not q.get('options'))
        t=self.bank[self.key][0]
        records.write(self.root/'manifest.json',[dict(source=t['source'],sha256=t['sha256'],units=103)])
        from test_alignment import approve
        approve(self.root, [t['title'] for t in book['topics']])
        study.publish(self.root,book)

    def page(self,**params):
        return practice.practice(self.root,{k:[v] for k,v in params.items()},'test')

    def test_pending_then_graded_then_corrected(self):
        for i,verdict in enumerate(('wrong','correct')):
            token=f'{i:032x}'
            study.submit(self.root,self.key,token,['三个'],'sure','',False)
            home=self.page()
            for label in ('待讲评 1','待重练 0','已评错题 0','独立答对 0','已订正 0'):
                self.assertIn(label,home)
            self.assertNotIn('class="correction"',self.page(mode='review'))
            self.assertIn('?result='+token,self.page(mode='review',tab='pending'))
            state=agent.next_task(self.root,token)['student_state']
            self.assertEqual(state['strategy'],'未评估')
            self.assertEqual((state['distinct'],state['gaps'],state['independent']),(0,0,0))
            records.reply(self.root,token,'已核对',verdict=verdict)
            self.assertIn('待讲评 0',self.page())
            self.assertIn('?result='+token,self.page(mode='review',tab='fixed' if i else 'wrong'))
            self.assertIn('待重练 '+str(1-i),self.page())

    def test_assistance_is_not_an_error(self):
        key=next(iter(self.bank))
        study.submit(self.root,key,'a'*32,self.bank[key][1]['answer'],'sure','',True)
        self.assertIn('待重练 1',self.page())
        self.assertIn('已评错题 0',self.page())
        self.assertIn('?q='+key,self.page(mode='review'))

    def test_default_off_across_processes(self):
        self.assertNotIn('到期',self.page())
        for i,(key,(_,q)) in enumerate(self.bank.items()):
            token=f'{i:032x}'
            study.submit(self.root,key,token,q['answer'],'sure','',False)
            path=self.root/'attempts'/(token+'.json')
            row=records.load(path)
            row['created']-=86400*10
            records.write(path,row)
        rows=records.history(self.root)
        plan=adaptive.schedule(self.bank,rows)
        self.assertTrue(adaptive.recommend(self.bank,rows,self.bank,plan=plan))
        self.assertFalse(adaptive.recommend(self.bank,rows,self.bank))
        self.assertNotIn('下次复习',self.page(result=token))
        self.assertIn('再做这题',self.page(result=token))
        self.assertEqual(agent.next_task(self.root,token)['student_state']['due_reviews'],0)
        code="""import practice,sys
from pathlib import Path
print(practice.practice(Path(sys.argv[1]),{},'test'))"""
        home=subprocess.check_output([sys.executable,'-B','-X','utf8','-c',code,str(self.root)],
                                     cwd=ROOT/'scripts').decode()
        self.assertIn('mode=free',home)
        self.assertNotIn('到期',home)
        self.assertNotIn('下次复习',home)
