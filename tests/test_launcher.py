import sys
import tempfile
import unittest
import subprocess
from unittest.mock import patch
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import launcher


class LauncherTest(unittest.TestCase):
    def test_first_launch(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(launcher,'shortcut') as create:
            root=Path(folder)
            pref=root/'launcher.json'
            launcher.remember(pref,root,False)
            create.assert_not_called()
            create.side_effect=OSError('unavailable')
            launcher.remember(pref,root,True)
            self.assertEqual(launcher.records.load(pref)['root'],str(root))
            create.side_effect=None
            launcher.remember(pref,root,True)
            launcher.remember(pref,root/'other',True)
            self.assertEqual(create.call_count,2)
            self.assertEqual(launcher.records.load(pref)['root'],str(root/'other'))

    @unittest.skipUnless(sys.platform=='win32','Windows shell')
    def test_link(self):
        with tempfile.TemporaryDirectory(prefix='桌面 ') as folder:
            path=Path(folder)/'SzLLM-Wiki.lnk'
            launcher.shortcut(folder)
            self.assertTrue(path.is_file())
            launcher.shortcut(folder)
            path.unlink()
            path.write_bytes(b'other')
            with self.assertRaises(ValueError):launcher.shortcut(folder)
            self.assertEqual(path.read_bytes(),b'other')

    def test_stop_without_active_course(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(launcher.hub,'control',return_value={'url':None}) as stop:
            root=Path(folder)
            with patch.object(sys,'argv',['launcher.py','stop','--root',folder]):
                launcher.main()
            stop.assert_called_once_with(root,'stop')

    def test_local_lifecycle(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/'中文 工作区'
            with self.assertRaises(ValueError):launcher.select(root)
            self.assertFalse(root.exists())
            launcher.select(root,'数据结构')
            self.assertIsNone(launcher.control(root,'status'))
            children=[]
            start=subprocess.Popen
            def track(*args,**kwargs):
                children.append(start(*args,**kwargs))
                return children[-1]
            try:
                with patch.object(launcher.desk.subprocess,'Popen',side_effect=track):
                    url=launcher.control(root,'serve')
                self.assertTrue(url.startswith('http://127.0.0.1:'))
                self.assertEqual(launcher.control(root,'serve'),url)
                self.assertEqual(launcher.control(root,'status'),url)
                with urlopen(url,timeout=5) as reply:
                    self.assertEqual(reply.status,200)
            finally:
                self.assertIsNone(launcher.control(root,'stop'))
                for child in children:
                    self.assertEqual(child.wait(timeout=5),0)
            self.assertIsNone(launcher.control(root,'status'))
