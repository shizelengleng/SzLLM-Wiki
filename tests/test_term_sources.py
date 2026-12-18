import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import knowledge


class TermSources(unittest.TestCase):
    def test_group_and_check_versions(self):
        a=dict(source='A&B.pdf',sha256='v1',page=3)
        b=dict(source='B.docx',sha256='v2',page=7)
        topic={'evidence':{'a':{'refs':[a,b,a,dict(a,page=99)]}}}
        html=knowledge.term_sources(topic,{('A&B.pdf','v1'):(2,10),('B.docx','old'):(1,20)})
        self.assertIn('A&amp;B.pdf',html)
        self.assertIn('第 7 块',html)
        self.assertEqual(html.count('/read/'),1)
        self.assertEqual(html.count('第 3 页'),1)
        self.assertIn('/read/2?n=3',html)

    def test_repeat_and_fallback(self):
        topic=dict(id='abc',title='队列',summary='先进先出',source='教材',pages=[2])
        link='<a href="/study?topic=abc">队列</a>'
        html=knowledge.term_previews(link*2,[topic])
        self.assertEqual(html.count('<template'),1)
        self.assertIn('相关资料',html)
        self.assertNotIn('/read/',html)
