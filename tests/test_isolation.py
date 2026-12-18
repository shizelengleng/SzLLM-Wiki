"""R5 integration checks with synthetic sources and disposable workspaces."""
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen

from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import conversations
import desk
import exam
import folio
import journal
import knowledge
import records
import share
import stage_workspace
import study
import workspace


SOURCE = '数据结构复习纲要.md'
QUOTE = '栈是后进先出的线性表'


def import_course(subject, edition):
    raw, out = subject / 'raw', subject / 'converted'
    (raw / SOURCE).write_text(QUOTE + '。' + edition, encoding='utf8')
    item, = exam.ingest(raw, out)
    from test_alignment import approve
    approve(out, ['栈'])
    ref = dict(source=SOURCE, sha256=item['sha256'], page=1)
    evidence = dict(kind='原文', quote=QUOTE, refs=[ref], verified=True)
    question = dict(id='order', origin='AI生成', page=1, basis=1,
                    stem='依次压入甲乙后先弹出谁？', options=['甲', '乙'],
                    answer=['乙'], hint='看栈顶', explain='乙最后入栈', probe='下一个呢？')
    topic = dict(id='stack', title='栈', source=SOURCE, sha256=item['sha256'],
                 pages=[1], body=QUOTE + '[@rule]。', evidence={'rule': evidence},
                 questions=[question])
    return dict(title=subject.name, topics=[topic])


class TestIsolation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        source, self.copy = base / 'seed', base / 'copy'
        workspace.run(source, 'init')
        for name in ('甲', '乙'):
            workspace.run(source, 'create', name)
            subject = workspace.subject(source, name)
            study.publish(subject / 'converted', import_course(subject, '初版'))
        self.guard_tree(source)
        stage_workspace.stage(source, self.copy, purpose='test')
        self.subject = workspace.subject(self.copy, '甲')
        self.other = workspace.subject(self.copy, '乙')
        self.out = self.subject / 'converted'
        self.topic = self.book()['topics'][0]
        self.before = self.signature()

    def guard_tree(self, path):
        initial = stage_workspace.inventory(path)
        self.addCleanup(lambda: self.assertEqual(initial, stage_workspace.inventory(path)))

    def book(self):
        return records.load(self.out / 'course.json')

    def signature(self):
        book = self.book()
        topic, = book['topics']
        return (knowledge.digest(knowledge.read(self.out, topic)),
                knowledge.digest(topic['body']), tuple(k for k, _, _ in study.items(book)))

    def mutate(self, op, **fields):
        data = dict(topic='stack', revision=self.before[0], quote=QUOTE,
                    note='私人疑问', style='yellow', op=op, **fields)
        knowledge.mutate(self.out, data.get)

    def answer(self):
        study.submit(self.out, self.before[2][0], 'a' * 32, ['乙'], 'sure', '私人思路', False)
        self.assertEqual(self.signature(), self.before)
        row, = study.history(self.out)
        self.assertEqual(row['question'], self.before[2][0])
        self.assertEqual(row['payload']['answer'], ['乙'])
        return row

    def serve(self, subject):
        server = desk.ThreadingHTTPServer(('127.0.0.1', 0), desk.Catalogue)
        self.addCleanup(server.server_close)
        server.raw = subject / 'raw'
        server.manifest = subject / 'converted' / 'manifest.json'
        server.workspace = True
        server.formkey = 'b' * 64
        thread = threading.Thread(target=server.serve_forever, args=(0.02,))
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        return f'http://127.0.0.1:{server.server_port}'

    def page(self, base, path):
        with urlopen(base + path, timeout=5) as response:
            return BeautifulSoup(response.read().decode('utf8'), 'html.parser')

    def test_personal_records_and_public_snapshot(self):
        self.guard_tree(self.other)
        public = share.snapshot(self.out)
        self.assertTrue(public[0]['topics'][0]['questions'])
        a, b = self.serve(self.subject), self.serve(self.other)
        self.assertNotEqual(a, b)
        attempt = self.answer()
        self.mutate('note')
        self.assertEqual(self.signature(), self.before)
        note, = knowledge.state(self.out, self.topic)[1]['notes']
        self.mutate('ask', id=note['id'])
        (_, job), = knowledge.pending_notes(self.out)
        knowledge.answer_note(self.out, job['id'], '私人回复')
        self.assertEqual(self.signature(), self.before)
        conversations.request(self.out, dict(
            op='collect', source='https://chat.deepseek.com/share/abcdef',
            turns=[dict(question='私人提问', answer='私人讲解')]))
        self.assertEqual(self.signature(), self.before)
        events = {e['kind']: e for e in journal.events(self.out)}
        self.assertEqual(events['attempt']['data']['note'], '私人思路')
        self.assertEqual(events['turn']['data']['answer'], '私人讲解')
        self.assertEqual(events['note']['data']['quote'], QUOTE)
        self.assertEqual(study.history(self.out), [attempt])
        profile = self.page(a, '/journal?profile=1')
        link = profile.find('a', string='回看批注 ↗')['href']
        self.assertEqual(link, '/study?topic=stack#notes')
        notes = self.page(a, link).select_one('#notes')
        self.assertEqual(notes.blockquote.get_text(), QUOTE)
        self.assertIn('私人疑问', notes.get_text())
        self.assertIn('私人回复', notes.get_text())
        self.assertNotIn('私人疑问', self.page(b, link).get_text())
        self.assertEqual(list(journal.events(self.other / 'converted')), [])
        self.assertEqual(share.snapshot(self.out), public)

    def test_reimport_and_margin_location(self):
        where = dict(document=self.topic['sha256'], unit=1)
        note, = folio.margins(self.out, dict(where, start=0, quote='栈', comment='私人标记'))['notes']
        self.assertEqual(note['after'][:3], '是后进')
        self.assertEqual(folio.margins(self.out, where)['notes'], [note])
        self.assertEqual(self.signature(), self.before)
        updated = import_course(self.subject, '第二版')
        with self.assertRaises(ValueError):
            study.publish(self.out, self.book())
        study.publish(self.out, updated)
        new = self.book()['topics'][0]
        self.assertNotEqual(self.signature()[2], self.before[2])
        self.assertEqual(new['evidence']['rule']['refs'][0]['sha256'], new['sha256'])
        with self.assertRaisesRegex(ValueError, '资料已变化'):
            folio.margins(self.out, where)
        self.assertEqual(folio.margins(self.out, dict(document=new['sha256'], unit=1))['notes'], [])
        old = records.load(self.out / 'history/course.previous.json')
        self.assertEqual(old['topics'][0], self.topic)
        self.assertEqual(records.load(self.out / 'margins' / where['document'] / '1.json'), [note])

    def test_attempt_blocks_version_loss(self):
        attempt = self.answer()
        evidence = list(journal.events(self.out))
        updated = import_course(self.subject, '第二版')
        with self.assertRaisesRegex(ValueError, '断开已有作答'):
            study.publish(self.out, updated)
        self.assertEqual(self.signature(), self.before)
        self.assertEqual(study.history(self.out), [attempt])
        self.assertEqual(list(journal.events(self.out)), evidence)

    def test_invalid_source_reverts_after_answer(self):
        self.answer()
        old = self.book()
        original = records.load(self.out/'manifest.json')
        import_course(self.subject,'第二版')
        with self.assertRaises(ValueError):
            study.publish(self.out,old)
        self.assertEqual(records.load(self.out/'manifest.json'),original)
        study.validate(old,original)

    def test_rejected_upgrade_keeps_course_readable(self):
        self.answer()
        updated = import_course(self.subject, '第二版')
        with self.assertRaisesRegex(ValueError, '断开已有作答'):
            study.publish(self.out, updated)
        page = self.page(self.serve(self.subject), '/study?topic=stack')
        self.assertIsNotNone(page.select_one('#notes'), page.h1)

    def test_repeated_import_keeps_last_readable_manifest(self):
        self.answer()
        original = records.load(self.out / 'manifest.json')
        import_course(self.subject, '第二版')
        updated = import_course(self.subject, '第三版')
        candidate = records.load(self.out / 'manifest.json')
        self.assertNotEqual(original, candidate)
        with self.assertRaisesRegex(ValueError, '断开已有作答'):
            study.publish(self.out, updated)
        self.assertEqual(records.load(self.out / 'manifest.json'), original)
        self.assertEqual(records.load(self.out / 'history/manifest.rejected.json'), candidate)
        self.assertIn('第三版', (self.subject / 'raw' / SOURCE).read_text('utf8'))
        knowledge.check_quotes(self.out, self.topic, original)
        study.submit(self.out, self.before[2][0], 'c' * 32, ['甲'], 'sure', '', False)
        self.assertEqual(len(study.history(self.out)), 2)

    def test_locked_text_keeps_proposal(self):
        self.mutate('lock')
        updated = self.book()
        updated['topics'][0]['body'] += '自动补充'
        with self.assertRaisesRegex(ValueError, '锁定'):
            study.publish(self.out, updated)
        self.assertEqual(self.signature(), self.before)
        self.assertIn(QUOTE, knowledge.state(self.out, self.topic)[1]['locks'])
        self.assertIn('自动补充', (self.out / 'drafts/proposal-stack.md').read_text('utf8'))

    def test_retry_after_interrupted_course_replace(self):
        attempt = self.answer()
        events = list(journal.events(self.out))
        previous = self.book()
        updated = self.book()
        updated['topics'][0]['body'] += '补充示例'
        replace = Path.replace

        def interrupt(path, target):
            if target == self.out / 'course.json':
                raise InterruptedError('course.json')
            return replace(path, target)

        with patch.object(Path, 'replace', interrupt):
            with self.assertRaisesRegex(InterruptedError, 'course.json'):
                study.publish(self.out, updated)
        self.assertEqual(self.book(), previous)
        self.assertEqual(records.load(self.out / 'history/course.previous.json'), previous)
        self.assertFalse(list(self.out.rglob('*.tmp')))
        study.publish(self.out, updated)
        self.assertEqual(self.book(), updated)
        self.assertEqual(knowledge.read(self.out, self.topic), updated['topics'][0]['body'])
        self.assertEqual(self.signature()[2], self.before[2])
        self.assertEqual(study.history(self.out), [attempt])
        self.assertEqual(list(journal.events(self.out)), events)
