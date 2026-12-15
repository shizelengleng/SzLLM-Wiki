import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import knowledge, records, workbench, reading

class ReadingTests(unittest.TestCase):
    def test_link_rules(self):
        terms={'二叉树':'tree','平衡二叉树':'avl','栈顶':'stack'}
        html='<p class="paragraph"><code>二叉树</code>平衡二叉树，二叉树，二叉树。栈顶</p>'
        out=reading.link_terms(html,terms,'stack')
        self.assertEqual(out.count('href='),2)
        self.assertIn('<code>二叉树</code>',out)
        self.assertIn('topic=avl">平衡二叉树',out)
        self.assertNotIn('topic=stack',out)
        self.assertEqual(reading.link_terms(out,terms,'stack'),out)

    def test_search(self):
        try: import mistune
        except ImportError: self.skipTest('需要 Markdown')
        topics=[dict(id='tree',title='二叉树',body='## 遍历\n\n中序遍历[@case] <script>\n\n## 遍历\n\n左子树优先'),
                dict(id='order',title='中序遍历',body='简述')]
        result=reading.results(topics,lambda t:t['body'],'中序')
        self.assertLess(result.index('topic=order'),result.index('topic=tree'))
        self.assertIn('tree#sec-遍历',result)
        self.assertNotIn('[@case]',result)
        self.assertNotIn('<script>',result)
        self.assertIn('遍历--2',reading.results(topics,lambda t:t['body'],'左子树'))

    def test_settings(self):
        with tempfile.TemporaryDirectory() as base:
            root=Path(base)
            self.assertIn('terms',workbench.current(root))
            workbench.update(root,dict(active=['daily'],op=['save'],module=['directory']))
            self.assertNotIn('terms',workbench.current(root))
            records.write(root/'wiki/terms.json',{'二叉树':'tree','链表':'missing','无效':[]})
            self.assertEqual(reading.glossary(root,[dict(id='tree',summary='定义')]),{'二叉树':'tree'})
            records.save(root/'wiki/terms.json','{')
            self.assertEqual(reading.glossary(root,[]),{})
