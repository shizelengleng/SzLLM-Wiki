import sys, tempfile, unittest
from pathlib import Path
from importlib.util import find_spec

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import records, study

@unittest.skipUnless(all(find_spec(k) for k in ('flask','bs4','mistune')), '需安装分享依赖')
class ShareTests(unittest.TestCase):
    def setUp(self):
        import share
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        book=records.load(ROOT/'examples/stack-queue.json')
        t=book['topics'][0]
        t['body']+='\n\n队列的顺序不同。'
        book['topics'][1]['summary']='队列遵循先进先出。'
        records.write(self.root/'course.json',book)
        records.write(self.root/'manifest.json',[dict(source=t['source'],sha256=t['sha256'],units=103)])
        records.write(self.root/'wiki/terms.json',{'队列':'queue'})
        self.app=share.create(self.root,tmp.name,'demo.example')
        self.addCleanup(self.app.expire,all_visitors=True)
        self.app.testing=True
        self.a,self.b=self.app.test_client(),self.app.test_client()
        self.url='https://demo.example'

    def page(self,client,path):
        from bs4 import BeautifulSoup
        response=client.get(path,base_url=self.url)
        self.assertEqual(response.status_code,200)
        return BeautifulSoup(response.data,'html.parser')

    def submit(self,form,**extra):
        data={el['name']:el['value'] for el in form.select('input[type=hidden]')}
        res=self.a.post(form['action'],base_url=self.url,headers={'Origin':self.url},data=dict(data,**extra))
        self.assertEqual(res.status_code,303)
        return self.page(self.a,res.location)

    def test_guest_notes(self):
        url='/study?topic=stack'
        page=self.page(self.a,url)
        self.assertIsNotNone(page.select_one('.term-peek'))
        self.assertIsNone(page.select_one('template a[href^="/read/"]'))
        self.assertIn('页',str(page.select_one('template[id^=sources-]')))
        self.assertIsNone(page.select_one('#edit'))
        note='已讲评，等待 Agent，或告诉 Agent 卡在哪里'
        self.submit(page.select_one('#notes form'),op='note',style='高亮',note=note)
        self.assertIn(note,self.page(self.a,url).text)
        self.assertNotIn(note,self.page(self.b,url).text)

    def test_guest_answer(self):
        link=self.page(self.a,'/study').select_one('a[href^="/study?q="]')
        form=self.page(self.a,link['href']).select_one('.exam form')
        page=self.submit(form,answer='2')
        self.assertIn('答对了',page.text)
        self.assertNotIn('接着聊这一步',page.text)
        self.assertNotIn('还没有提交',self.page(self.a,'/study?history=1').text)
        self.assertIn('还没有提交',self.page(self.b,'/study?history=1').text)
        self.assertNotIn('请 Agent 出一题',self.page(self.a,'/study?bank=ai').text)

    def test_guest_layout(self):
        form=self.page(self.a,'/settings').select_one('form[action="/layout"]')
        self.submit(form,op='save',module=['directory'])
        page=self.page(self.a,'/study?topic=stack')
        self.assertIsNone(page.select_one('.term-peek'))
        self.assertIsNotNone(page.select_one('#content a[href="/study?topic=queue"]'))
        self.assertIsNotNone(self.page(self.b,'/study?topic=stack').select_one('.term-peek'))

    def test_cleanup_and_restart(self):
        page=self.page(self.a,'/study?topic=stack')
        self.submit(page.select_one('#notes form'),op='note',style='高亮',note='本次会话')
        self.app.expire(all_visitors=True)
        self.assertFalse(list(self.root.glob('*/notes/*.json')))
        self.assertNotIn('本次会话',self.page(self.a,'/study?topic=stack').text)
