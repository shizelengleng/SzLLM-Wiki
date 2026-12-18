import sys, unittest, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import records
import wiki_plan as plan


class PlanTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.rows = [dict(source='高数', sha256='a'), dict(source='讲义', sha256='b')]
        records.write(self.root/'manifest.json', self.rows)
        records.write(self.root/'course.json', dict(topics=[dict(id='limit', body='极限')]))
        self.prefs = dict(scope='全部资料', granularity='细致', depth='教材')

    def test_reverse(self):
        source=dict(sha256='a',units=3)
        data=dict(sources={'书':dict(sha256='a',sections=[
            dict(location='第3页',status='跳过',reason='空白')])})
        refs=[dict(source='书',sha256='a',page=1),dict(source='书',sha256='old',page=2)]
        topics={'t':dict(evidence={'e':dict(refs=refs)})}
        result=plan.reverse({'书':source},topics,data)
        self.assertEqual((result['cited'],result['exceptions']),(1,1))
        self.assertEqual([r['page'] for r in result['review']],[2])

    def ready(self):
        r = self.root
        plan.sync(r, self.prefs)
        plan.record(r,'高数','a','第一节','已核对',['limit'])
        plan.record(r,'讲义','b','全文','同源',[],'高数第一节复印件')
        self.assertFalse(plan.report(r)['ok'])
        plan.confirm(r,'高数','a',['第一节'])
        plan.confirm(r,'讲义','b',['全文'])
        self.assertTrue(plan.report(r)['ok'])

    def test_preferences(self):
        self.assertEqual(plan.sync(self.root)['choices'], plan.OPTIONS)
        self.ready()
        path = self.root/'wiki-plan.json'
        before = path.read_bytes()
        self.assertEqual(plan.sync(self.root)['changed'], [])
        self.assertEqual(before, path.read_bytes())
        other = self.root/'other'
        other.mkdir()
        records.write(other/'manifest.json', [])
        self.assertFalse(plan.sync(other)['preferences'])
        plan.sync(self.root, dict(depth='速记'))
        self.assertFalse(plan.report(self.root)['ok'])

    def test_change(self):
        self.ready()
        self.rows[0]['sha256']='new'
        records.write(self.root/'manifest.json',self.rows)
        with self.assertRaises(ValueError):
            plan.record(self.root,'高数','a','第一节','已核对',['limit'])
        with self.assertRaises(ValueError):
            plan.confirm(self.root,'高数','a',['第一节'])
        self.assertEqual(plan.sync(self.root)['changed'],['高数'])
        sources = records.load(self.root/'wiki-plan.json')['sources']
        self.assertTrue(sources['讲义']['inventory_complete'])
        self.assertEqual(sources['高数']['history'][0]['sha256'],'a')
        self.assertFalse(sources['高数']['sections'])

    def test_review(self):
        self.ready()
        records.write(self.root/'course.json',dict(topics=[dict(id='limit',body='新定义')]))
        self.assertEqual(plan.report(self.root)['gaps'],['高数 · 第一节 · 需复核 limit'])
        records.write(self.root/'manifest.json',self.rows[:1])
        plan.sync(self.root)
        self.assertTrue(any('讲义' in s for s in plan.report(self.root)['gaps']))

    def test_inventory(self):
        self.ready()
        with self.assertRaises(ValueError):
            plan.record(self.root,'高数','a','第二节','跳过',[])
        plan.record(self.root,'高数','a','第二节','跳过',[],'空白页')
        with self.assertRaises(ValueError):
            plan.confirm(self.root,'高数','a',['第一节'])
        self.assertFalse(plan.report(self.root)['ok'])
        plan.confirm(self.root,'高数','a',['第二节','第一节'])
        self.assertTrue(plan.report(self.root)['ok'])
