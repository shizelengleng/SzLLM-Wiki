import sys, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import agent, records, study


class Build(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.manifest=self.root/'manifest.json'
        self.course=self.root/'course.json'
        self.ref=dict(source='书',sha256='v1',page=1)
        records.write(self.manifest,[dict(source='书',sha256='v1',units=2,folder='src')])
        from test_alignment import approve
        approve(self.root)
        records.save(self.root/'src/blocks.jsonl',study.encode(dict(number=1,method='native',text='队列先进先出。')))

    def take(self):
        return agent.prepare(self.root,'书',1,claim=True)

    def fill(self,job,focus=False):
        path=Path(job['file'])
        d=records.load(path)
        d.update(title='队列',body='## 队列的次序\n队列先进先出。[@a]',focus=focus,
                 evidence=dict(a=dict(kind='原文',quote='队列先进先出。',refs=[self.ref])),
                 preview=dict(definition='先进先出的线性表',condition='队尾入队，队首出队',example='1、2 入队，先出 1'),
                 question=None)
        records.write(path,d)
        return d

    def send(self,job):
        return agent.commit(self.root,Path(job['file']),job['lease'],job['revision'])

    def test_angle_matching_is_order_independent(self):
        from itertools import permutations
        questions=[dict(origin='AI生成',stem=k,angle=a,hint='提示',explain='解释',probe='追问')
                   for k,a in ('Ax','Ay','Bx','Cz')]
        for order in permutations(questions):
            topic=dict(body='## 队列',questions=order)
            self.assertEqual(list(agent.lesson_gaps(topic,{})),[])

    def test_batch(self):
        job=self.take()
        d=self.fill(job,True)
        for i,angle in enumerate(['入队','出队','原题','入队','判空']):
            d['questions'].append(dict(number=i,origin='原题' if i==2 else 'AI生成',angle=angle,
                stem=f'{i} 先入队，谁先出？',answer=[str(i)],basis=1,hint='看队首',explain='先进先出',probe='如何判空？'))
            if i<2:
                continue
            if i>2:
                job=self.take()
            records.write(Path(job['file']),d)
            result=self.send(job)
            self.assertEqual(result['ready'],i==4,result)
            if i<4:
                self.assertIn('2/3',str(result))
        book=records.load(self.course)
        self.assertEqual(book['topics'][0]['preview'],d['preview'])
        keys=[k for k,_,_ in study.items(book)]
        study.submit(self.root,keys[0],'a'*32,['0'],'sure','',False)
        del book['topics'][0]['preview']
        study.publish(self.root,book)
        saved=records.load(self.course)
        self.assertEqual(keys,[k for k,_,_ in study.items(saved)])
        saved['topics'][0]['preview']['example']=' '
        with self.assertRaises(ValueError):
            study.publish(self.root,saved)

    def test_handoff(self):
        with ThreadPoolExecutor(2) as pool:
            jobs=list(pool.map(lambda _:self.take(),range(2)))
        old,=[j for j in jobs if 'file' in j]
        self.fill(old)
        with patch('agent.time.time',return_value=old['until']+1):
            new=self.take()
        self.assertNotEqual(old['file'],new['file'])
        self.assertEqual(records.load(Path(old['file'])),records.load(Path(new['file'])))
        with self.assertRaises(ValueError):
            self.send(old)
        self.assertTrue(self.send(new)['ready'])
        with self.assertRaises(ValueError):
            self.send(new)

    def test_changed_input(self):
        j=self.take()
        self.fill(j)
        records.write(self.manifest,[dict(records.load(self.manifest)[0],units=3)])
        with self.assertRaises(ValueError):
            self.send(j)
        self.assertFalse(self.course.exists())
        self.assertEqual(j['id'],self.take()['id'])

    def test_old_five(self):
        j=self.take()
        self.fill(j,True)
        self.send(j)
        book=records.load(self.course)
        t=book['topics'][0]
        del t['preview']
        t['summary']='先进先出'
        t['questions']=[dict(id=f'q{i}',origin='AI生成',page=1,basis=1,stem=f'题{i}',
                            hint='提示',explain='说明',probe='追问',answer=['1']) for i in range(5)]
        old=self.root/'old'
        records.write(old/'manifest.json',records.load(self.manifest))
        records.save(old/'src/blocks.jsonl',(self.root/'src/blocks.jsonl').read_text('utf8'))
        from test_alignment import approve
        approve(old)
        study.publish(old,book)
        keys=[k for k,_,_ in study.items(book)]
        study.submit(old,keys[0],'b'*32,['1'],'sure','',False)
        book['question_angles']={f'q{i}':str(i) for i in range(5)}
        self.assertTrue(study.publish(old,book)['ready'])
        self.assertEqual(keys,[k for k,_,_ in study.items(records.load(old/'course.json'))])

    def test_invalid_claim_and_card(self):
        j=self.take()
        d=self.fill(j)
        for changes in [dict(lease='0'*32),dict(revision='bad'),dict(lease=None,revision=None)]:
            with self.assertRaises(ValueError):
                self.send(dict(j,**changes))
        d['preview']['condition']=''
        records.write(Path(j['file']),d)
        with self.assertRaises(ValueError):
            self.send(j)
        self.assertFalse(self.course.exists())

    def test_paper(self):
        j=agent.prepare_paper(self.root,'书')
        path=Path(j['file'])
        records.write(path,dict(records.load(path),questions=[dict(number=1,page=1,stem='题目')]))
        self.assertFalse(self.send(j)['ready'])
        with self.assertRaises(ValueError):
            self.send(j)
