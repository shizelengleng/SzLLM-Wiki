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
