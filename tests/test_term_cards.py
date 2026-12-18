import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import knowledge,reading,records


class TermCards(unittest.TestCase):
    def setUp(self):
        self.card=dict(definition='<定义>',condition='边界',example='实例',aliases=['队列'])
        self.topic=dict(id='queue',title='队列',body='正文',preview=self.card)

    def test_direct_preview(self):
        t=self.topic
        knowledge.validate(t,{},set())
        html=knowledge.term_previews('',[t],current=t)
        for token in ('term-self','&lt;定义&gt;','边界','实例'):
            self.assertIn(token,html)
        self.card['example']=' '
        with self.assertRaises(ValueError):
            knowledge.validate(t,{},set())

    def test_ambiguous_aliases(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            topics=[self.topic]
            self.assertEqual(reading.glossary(root,topics),{'队列':'queue'})
            topics.append(dict(self.topic,id='other'))
            self.assertEqual(reading.glossary(root,topics),{})
            records.write(root/'wiki/terms.json',{'队列':'other'})
            self.assertEqual(reading.glossary(root,topics),{'队列':'other'})

