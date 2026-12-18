import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from agent import heading_warnings, lesson_gaps
from question_bank import duplicate_originals
from knowledge import outline, broken_sections


class EditorialReview(unittest.TestCase):
    def test_blind(self):
        from editorial import blind
        q=dict(id='q',stem='题',answer=['隐藏'],hint='隐藏',parts=[dict(prompt='小题',answer='隐藏')])
        t=dict(id='a',body='隐藏',questions=[q])
        card=blind(t,'q')
        self.assertNotIn('隐藏',str(card))
        self.assertEqual(card['parts'],['小题'])
        self.assertIn('reference',blind(t,'q',card['revision']))
        q['answer']=['新答案']
        with self.assertRaises(ValueError):
            blind(t,'q',card['revision'])

    def test_changed_heading(self):
        try:
            import mistune
        except ImportError:
            self.skipTest('Markdown 排版未安装')
        topics=[dict(id='a',body='[队列](b.md#sec-队列)'),dict(id='b',body='## 队列')]
        self.assertFalse(list(broken_sections(topics)))
        topics[1]['body']='## 队列操作'
        self.assertIn('b#sec-队列',next(broken_sections(topics)))

    def test_section_navigation(self):
        html=outline('<h2>栈</h2><h3>栈</h3><h2>栈--2</h2>')
        for slug in ['栈','栈--2','栈-2']:
            self.assertEqual(html.count(f'id="sec-{slug}"'),1)
            self.assertIn(f'href="#sec-{slug}"',html)
        self.assertNotIn('lesson-toc',outline('<h2>短文</h2>'))
        self.assertNotIn('<script>',outline('<h2>&lt;script&gt;</h2><h2>术语</h2>'))

    def test_duplicate_judgments(self):
        q=dict(id='a',origin='原题',page=10,stem='允许空表。',options=['正确','错误'])
        other=dict(q,id='b',stem='允许空表。（　）')
        book=dict(topics=[dict(source='讲义',questions=[q,other])])
        self.assertEqual(len(list(duplicate_originals(book))),1)
        for change in [dict(page=11),dict(source='教材'),dict(origin='改编'),dict(options=['是','否'])]:
            book['topics'][0]['questions'][1]=dict(other,**change)
            self.assertFalse(list(duplicate_originals(book)))

    def lesson(self):
        return dict(body='## 二分查找的插入位置',questions=[
            dict(id=str(i),stem=f'题目{i}',angle=f'考点{i}',origin='AI生成',
                 hint='提示',explain='推导',probe='追问') for i in range(3)])

    def test_initial_exercises(self):
        for change in [dict(origin='改编'),dict(origin='原题'),dict(angle='考点1'),
                       dict(stem='题目1'),dict(request_id='extra'),dict(hint=' ')]:
            topic=self.lesson()
            topic['questions'][0].update(change)
            self.assertIn('2/3',next(lesson_gaps(topic,{})))

    def test_optional_lesson(self):
        topic=dict(self.lesson(),focus=False,questions=[])
        self.assertFalse(list(lesson_gaps(topic,{})))
        self.assertIn('缺少正文分节',list(lesson_gaps(dict(topic,body='正文'),{})))
        self.assertIn('0/3',next(lesson_gaps(dict(topic,focus=True),{})))

    def test_legacy_angle(self):
        topic=self.lesson()
        del topic['questions'][0]['angle']
        self.assertFalse(list(lesson_gaps(topic,{'0':'边界'})))
        self.assertNotIn('angle',topic['questions'][0])

    def test_example_as_section(self):
        self.assertEqual(len(list(heading_warnings('## 把 15 插在 10 与 20 之间'))), 1)

    def test_terms_and_code(self):
        body = '## 0–1 背包的状态转移\n~~~\n## 每轮翻倍\n~~~\n## 单链表的插入操作'
        self.assertFalse(list(heading_warnings(body)))
