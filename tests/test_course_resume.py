import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import records, study


class CourseResume(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        records.write(self.root/'manifest.json', [dict(source='书', sha256='v1', units=2)])
        from test_alignment import approve
        approve(self.root, ['下界','后继'])

    def run_agent(self, *args, success=True):
        p = subprocess.run([sys.executable, '-B', '-X', 'utf8', SCRIPTS/'agent.py',
                            *args, '--out', self.root], capture_output=True, encoding='utf8')
        self.assertEqual(p.returncode, 0 if success else 1, p.stderr+p.stdout)
        return json.loads(p.stdout)

    def test_handoff_after_course_change(self):
        prepare = ('prepare','--source','书')
        job = self.run_agent(*prepare)
        path = Path(job['file'])
        draft = records.load(path)
        draft.update(title='下界', body='## 查找下界\n返回首个不小于目标值的位置。',
                     preview=dict(definition='首个不小于目标值的位置', condition='非递减数组',
                                  example='在 [1,3,3,6] 中查 3，下界为 1。'))
        records.write(path,draft)
        records.write(self.root/'course.json',dict(title='手工课名',topics=[]))
        self.assertEqual(self.run_agent(*prepare)['action'],'busy')
        self.assertNotIn(job['lease'],str(self.run_agent('builds')))
        release = ('release-build','--id',job['id'],'--lease',job['lease'])
        self.run_agent(*release)
        records.write(path,dict(draft,title='迟到的修改'))
        self.assertEqual(self.run_agent('builds')['tasks'][0]['status'],'review')
        other = self.run_agent(*prepare)
        self.assertEqual(records.load(Path(other['file'])),draft)
        send = ('commit','--file',other['file'],'--lease',other['lease'],'--revision',other['revision'])
        self.assertIn('reviewed',self.run_agent(*send,success=False)['error'])
        self.run_agent(*send,'--reviewed')
        self.assertEqual(records.load(self.root/'course.json')['title'],'手工课名')
        self.assertEqual(self.run_agent('builds')['tasks'][0]['status'],'committed')

    def test_interrupted_after_publish(self):
        from unittest.mock import patch
        import agent
        job = self.run_agent('prepare','--source','书')
        path = Path(job['file'])
        draft = records.load(path)
        draft.update(title='下界',body='## 下界\n返回首个不小于目标值的位置。',
                     preview=dict(definition='首个不小于目标值的位置',condition='非递减数组',
                                  example='在 [1,3,3,6] 中查 3，下界为 1。'))
        records.write(path,draft)
        with patch.object(agent,'_finish_build',side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):
                agent.commit(self.root,path,job['lease'],job['revision'])
        original = (self.root/'course.json').read_bytes()
        records.write(path,dict(draft,title='迟到的修改'))
        self.assertEqual(self.run_agent('builds')['tasks'][0]['status'],'committed')
        self.assertEqual(records.load(Path(self.run_agent('prepare','--source','书')['file'])),draft)
        self.assertEqual((self.root/'course.json').read_bytes(),original)

    def test_paper_handoff(self):
        args = ('paper','--source','书')
        job = self.run_agent(*args)
        self.run_agent('release-build','--id',job['id'],'--lease',job['lease'])
        self.assertEqual(self.run_agent('builds')['tasks'][0]['status'],'available')
        self.assertNotEqual(job['file'],self.run_agent(*args)['file'])
        records.write(self.root/'manifest.json',[dict(source='书',sha256='v2',units=2)])
        self.assertEqual(self.run_agent('builds')['tasks'][0]['status'],'source_changed')

    def test_separate_hosts_and_late_write(self):
        prepare = ('prepare', '--source', '书')
        job = self.run_agent(*prepare)
        path = Path(job['file'])
        resumed = self.run_agent(*prepare, '--lease', job['lease'])
        self.assertEqual(resumed['file'], str(path))
        data = records.load(path)
        data.update(title='下界', body='## 查找下界\n返回首个不小于目标值的位置。',
                    preview=dict(definition='首个不小于目标值的位置', condition='非递减数组',
                                 example='在 [1,3,3,3,6,8] 中查 3，下界为 1（从 0 计）。'))
        records.write(path, data)
        send = ('commit', '--file', path, '--lease', job['lease'], '--revision', job['revision'])
        self.run_agent('commit', '--file', path, success=False)
        self.run_agent(*send[:-1], 'wrong', success=False)
        records.write(path, dict(data, page=2))
        self.run_agent(*send, success=False)
        self.assertFalse((self.root/'course.json').exists())
        records.write(path, data)
        self.assertFalse(self.run_agent(*send)['ready'])
        records.write(path, dict(data, title='迟到的修改'))
        self.run_agent(*send, success=False)
        fresh = self.run_agent(*prepare)
        self.assertEqual(records.load(Path(fresh['file'])), data)
        self.assertEqual(records.load(path)['title'], '迟到的修改')

    def test_legacy_angles_survive_import(self):
        questions = [dict(id=f'q-{i}', stem=f'{i} 加一是多少？', answer=[str(i+1)],
                          page=1, basis=1, origin='AI生成', hint='加一', explain='取后继', probe='减一呢？')
                     for i in range(5)]
        topic = dict(id='t', title='后继', source='书', sha256='v1', pages=[1],
                     summary='自然数加一', body='## 后继\n自然数加一。[@a]',
                     evidence=dict(a=dict(kind='归纳',refs=[dict(source='书',sha256='v1',page=1)])),
                     questions=questions)
        book = dict(title='数学', topics=[topic], question_angles={q['id']:q['id'] for q in questions})
        self.assertTrue(study.publish(self.root,book)['ready'])
        keys = [k for k,_,_ in study.items(book)]
        study.submit(self.root,keys[0],'a'*32,['1'],'sure','',False)
        del book['question_angles']
        topic['preview'] = dict(definition='自然数的后继是它加一的结果',condition='自然数',example='1 的后继是 2')
        self.assertTrue(study.publish(self.root,book)['ready'])
        saved = records.load(self.root/'course.json')
        self.assertEqual(saved['topics'][0]['preview'], topic['preview'])
        self.assertEqual([k for k,_,_ in study.items(saved)],keys)
        self.assertEqual(study.history(self.root)[0]['question'],keys[0])
