import base64
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import conversations, records


class Pins(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.png = base64.b64encode(b'\x89PNG\r\n\x1a\n').decode()

    def call(self, op, **data):
        return conversations.request(self.root, dict(op=op, **data))

    def test_history_read_only(self):
        key = 'a'*32
        path = self.root/'conversations'/(key+'.json')
        old = dict(id=key, turns=[dict(route='workspace', created=1, question='历史问题', answer='历史回复')])
        records.write(path,old)
        path.with_suffix('.png').write_bytes(base64.b64decode(self.png))
        self.assertEqual(self.call('list')['items'][0]['id'],key)
        self.assertEqual(self.call('get',id=key)['turns'],old['turns'])
        self.assertEqual(records.load(path),old)

    def test_pins(self):
        key = self.call('new',png=self.png)['id']
        self.call('answer',id=key,answer='笔记')
        self.assertEqual(self.call('get',id=key)['turns'][0]['answer'],'笔记')
        self.call('delete',id=key)
        self.assertEqual(self.call('list')['items'],[])

    def test_retired_routes(self):
        for op in ['snip','window','reroute','probe','ask','presence','stop']:
            with self.assertRaises(ValueError): self.call(op)
        with self.assertRaises(ValueError): self.call('get',id='../other')

    def test_collect_incremental_and_isolated(self):
        data=dict(source='https://chat.deepseek.com/share/example123',turns=[dict(question='',answer='第一轮')])
        first=self.call('collect',**data)
        self.assertEqual(first['added'],1)
        self.assertEqual(self.call('collect',**data)['added'],0)
        data['turns'].append(dict(question='为什么',answer='第二轮'))
        self.assertEqual(self.call('collect',**data)['added'],1)
        self.assertEqual(conversations.request(self.root/'other',dict(op='list'))['items'],[])
        data['turns'][0]['answer']='其他内容'
        with self.assertRaises(ValueError): self.call('collect',**data)
        self.assertEqual(self.call('get',id=first['id'])['turns'][0]['answer'],'第一轮')

    def test_linked_pin(self):
        pin=self.call('new',png=self.png)['id']
        key=self.call('collect',source='https://chat.deepseek.com/a/chat/s/abcdef',turns=[dict(question='题目',answer='回答')],pin=pin)['id']
        self.assertEqual(self.call('get',id=key)['png'],self.png)
        self.call('delete',id=key)
        self.assertEqual(self.call('get',id=pin)['png'],self.png)

    def test_invalid_links(self):
        for url in ['https://chat.deepseek.com.evil/share/abcdef','http://localhost/','https://chat.deepseek.com/a/chat/s/abcdef','https://chat.deepseek.com/share/../../abc']:
            with self.assertRaises(ValueError): self.call('preview',source=url)
