import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import workbench as wb,workspace,records

class Layout(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name);workspace.run(self.base,'init')
        self.out=Path(workspace.run(self.base,'create','甲')['out'])

    def change(self,op,modules=None):
        wb.update(self.out,dict(active=[wb.config(self.out)[0]],op=[op],module=modules or []),self.base)

    def test_presets(self):
        self.change('save',['capture']);self.change('exam')
        self.assertIn('slot2',wb.current(self.out));self.change('daily')
        self.assertEqual(wb.current(self.out),['capture']);self.change('reset')
        self.assertIn('progress',wb.current(self.out))

    def test_default_only_new_courses(self):
        previous=Path(workspace.run(self.base,'create','乙')['out'])
        self.change('default',['directory']);new=Path(workspace.run(self.base,'create','丙')['out'])
        self.assertEqual(wb.current(new),['directory']);self.assertIn('practice',wb.current(previous))

    def test_cards(self):
        records.write(self.out/'modules/tip.json',dict(title='提示',text='<b>test</b>',route='review'))
        records.write(self.out/'modules/bad.json',dict(title='未知',text='示例',route='other'))
        self.assertEqual(wb.cards(self.out)[1],['bad.json'])
        self.assertFalse(wb.render_cards(self.out,wb.current(self.out)))
        self.change('save',['card-tip']);self.assertIn('&lt;b&gt;',wb.render_cards(self.out,wb.current(self.out)))

    def test_malformed(self):
        records.save(self.out/'workbench.json','{')
        self.assertTrue(wb.config(self.out)[2]);self.change('reset')
        self.assertEqual((self.out/'workbench.invalid.txt').read_text(),'{')
        self.assertFalse(wb.config(self.out)[2])

    def test_restore_previous(self):
        self.change('save',['directory'])
        self.change('save',['capture'])
        self.change('save',['capture'])
        self.assertIn('撤销上次布局修改',wb.panel(self.out,'key',True))
        self.change('undo')
        self.assertEqual(wb.current(self.out),['directory'])
        with self.assertRaises(ValueError):self.change('undo')
        self.change('exam')
        self.change('undo')
        self.assertEqual(wb.current(self.out),['directory'])

    def test_restore_invalid(self):
        self.change('save',['progress'])
        records.save(self.out/'workbench.previous.json','{')
        with self.assertRaises(ValueError):self.change('undo')
        self.assertEqual(wb.current(self.out),['progress'])
