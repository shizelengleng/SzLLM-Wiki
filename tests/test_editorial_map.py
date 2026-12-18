from pathlib import Path
import sys, unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import editorial

class EditorialMap(unittest.TestCase):
    def test_locations(self):
        t=dict(id='p',chapter='章',title='页',source='书',pages=[1],body='## 插入\n~~~\n## 插入\n~~~',questions=[dict(id='q')])
        a=dict(title='页',section='插入',questions=['q'])
        item=dict(chapter='章',concept='页',refs=[dict(source='书',page=1)],anchors=[a])
        result=editorial.review([t],[item,dict(item,concept='新概念',titles=['页'])])
        self.assertEqual(result['mapped_questions'],1)
        self.assertFalse(result['gaps'])
        for bad in (dict(t,chapter='其他'),dict(t,pages=[2]),dict(t,body='## 删除'),dict(t,questions=[])):
            self.assertTrue(editorial.review([bad],[item])['gaps'])
        self.assertTrue(editorial.review([t,t],[item])['gaps'])

    def test_pair(self):
        q=dict(id='q',stem='判断',answer=['甲'],parts=[dict(prompt='说明',standard='乙')])
        t=dict(id='p',body='## 定义\n正文\n### 分支\n另一段',questions=[q])
        a=editorial.pair(t,'定义','q')
        self.assertEqual(a['body'],'正文')
        self.assertNotIn('reference',a)
        self.assertEqual(a['parts'],['说明'])
        b=editorial.pair(t,'定义','q',True)
        self.assertEqual(a['revision'],b['revision'])
        self.assertEqual(b['reference']['answer'],['甲'])
        q['answer']=['丙']
        self.assertNotEqual(a['revision'],editorial.pair(t,'定义','q')['revision'])
        with self.assertRaises(ValueError):
            editorial.pair(t,'定义','不存在')
