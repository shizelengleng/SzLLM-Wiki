from pathlib import Path
import tempfile,unittest,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import records,course_checks,agent,alignment,chapter_review
from test_alignment import approve

class Checks(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        records.write(self.root/'manifest.json',[dict(source='书',units=4,sha256='x')])
        self.data=dict(version=course_checks.report(self.root)['version'],
            inventory={'书':dict(checked=True,basis='逐页核对',items=[
                dict(page=1,number='1'),dict(page=2,number='2',skip='课外')])},
            terms={'秩':dict(refs=[dict(source='书',page=3,statement='定义')],check_forms=['旧称'])})

    def test_inventory(self):
        result=course_checks.update(self.root,self.data)
        self.assertEqual(result['missing'],1)
        self.assertEqual(result['unresolved'],['秩'])
        self.assertEqual(len(result['sources']['书']['skipped']),1)
        records.write(self.root/'course.json',dict(topics=[dict(id='t',body='旧称')],
            papers={'a':dict(source='书',entries=[dict(origin='原题',page=1,number='1',pending='缺图')])}))
        result=course_checks.report(self.root)
        self.assertEqual(result['missing'],0)
        self.assertEqual(len(result['sources']['书']['pending']),1)
        self.assertEqual(result['review_forms'][0]['topic'],'t')
        records.write(self.root/'manifest.json',[])
        self.assertTrue(course_checks.report(self.root)['stale'])
        with self.assertRaises(ValueError):course_checks.update(self.root,self.data)

    def test_decision_invalidates_claim(self):
        before=agent._build_input(self.root)
        course_checks.update(self.root,self.data)
        self.assertNotEqual(before,agent._build_input(self.root))

    def test_invalid(self):
        for item in [dict(page=5,number='2'),dict(page=1,number='1'),dict(page=4,number='3',skip='')]:
            items=self.data['inventory']['书']['items']
            items.append(item)
            with self.assertRaises(ValueError):course_checks.update(self.root,self.data)
            items.pop()

    def test_prepare(self):
        approve(self.root)
        self.data['terms']['秩']['decision']='按教材'
        course_checks.update(self.root,self.data)
        result=agent.prepare(self.root,'书',1)
        self.assertEqual(result['terms']['秩'],'按教材')
        self.assertTrue(result['sample'])
        data=alignment.state(self.root)
        data['rounds']['wiki']['proposal']['sample_title']='样章'
        records.write(self.root/'alignment.json',data)
        records.write(self.root/'course.json',dict(title='课程',topics=[
            dict(id='a',title='样章',focus=False),dict(id='b',title='重点',focus=True)]))
        self.assertEqual(len(chapter_review.prose_queue(self.root,independent=True)[1]),2)
