from pathlib import Path
import json, re, sys, tempfile, time, unittest
from urllib.request import build_opener, Request, ProxyHandler
from urllib.error import HTTPError
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import hub, workspace


class HubTest(unittest.TestCase):
    def test_old_course_id_survives_rename(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            workspace.run(root,'init')
            workspace.run(root,'create','旧名')
            path = root/'subjects/旧名'
            (path/'subject.json').write_text('{"name":"旧名","extra":1}', 'utf8')
            before = hub.prefix(root,'旧名')
            hub.routes(root,persist=True)
            self.assertEqual(workspace.load(path/'subject.json')['extra'],1)
            new = path.with_name('新名')
            path.rename(new)
            self.assertEqual(hub.prefix(root,'新名'),before)
            workspace.run(root,'create','旧名')
            self.assertNotEqual(hub.prefix(root,'旧名'),before)
            (path/'subject.json').write_bytes((new/'subject.json').read_bytes())
            with self.assertRaisesRegex(ValueError,'重复'):
                hub.routes(root)

    def test_two_tabs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            workspace.run(root, 'init')
            for name in ('甲','乙'):
                workspace.run(root,'create',name)
            client = build_opener(ProxyHandler({}))
            def read(url, data=None):
                with client.open(Request(url, data, headers={'Origin':origin}), timeout=5) as response:
                    return response.read().decode()
            try:
                a,b = [hub.control(root,'serve',name) for name in ('甲','乙')]
                self.assertEqual(a['url'], b['url'])
                self.assertEqual(workspace.run(root,'serve','甲')['url'], a['study_url'])
                origin = a['url'].rstrip('/')
                x,y = [item['study_url'].rsplit('/',1)[0] for item in (a,b)]
                def command(name, action):
                    course = root/'subjects'/name
                    return hub.desk.control(course/'converted',action,0,course/'raw',True)
                self.assertEqual(command('甲','status'),x+'/')
                with self.assertRaisesRegex(SystemExit,'共用工作台'):
                    command('甲','stop')
                self.assertEqual(command('乙','status'),y+'/')
                meta = root/'subjects/乙/subject.json'
                saved = meta.read_bytes()
                meta.write_bytes((root/'subjects/甲/subject.json').read_bytes())
                with self.assertRaisesRegex(SystemExit,'409'):
                    command('甲','status')
                meta.write_bytes(saved)
                self.assertEqual(command('甲','status'),x+'/')
                page = read(x+'/subjects')
                settings = read(x+'/settings')
                self.assertNotIn(hub.prefix(root,'甲')+'/workspace',settings)
                self.assertIn('统一工作台只管理当前工作区',settings)
                self.assertIn(hub.prefix(root,'甲')+'/switch',page)
                token = re.search('name="token" value="([a-f0-9]+)"',page)[1]
                self.assertEqual(hub.desk.appearance.startup(root),'home')
                self.assertIn('action="'+x[len(origin):]+'/appearance"',settings)
                self.assertNotIn("fetch('/appearance'",read(x+'/themes/ui.js'))
                prefs = dict(hub.desk.appearance.DEFAULT,token=token,scope='shared',op='apply')
                prefs.update(home='cosmos',reader='mist')
                self.assertEqual(read(x+'/appearance',urlencode(prefs).encode()),'ok')
                self.assertIn('data-reader="mist"',read(y+'/settings'))
                local = dict(token=token,scope='local',op='apply',subject='inherit',reader='night')
                self.assertEqual(read(x+'/appearance',urlencode(local).encode()),'ok')
                self.assertIn('data-reader="night"',read(x+'/settings'))
                self.assertIn('data-reader="mist"',read(y+'/settings'))
                prefs.update(home='classic')
                self.assertEqual(read(x+'/appearance',urlencode(prefs).encode()),'ok')
                cover=read(x+'/home')
                self.assertIn(x[len(origin):]+'/overview',cover)
                self.assertIn('<nav><a class="overview-link"',cover)
                self.assertIn('class="quick-course"',cover)
                self.assertNotIn('class="open" href="'+hub.prefix(root,'甲')+'/overview"',cover)
                self.assertEqual(read(x+'/appearance',urlencode(dict(token=token,op='overview',theme='cosmos')).encode()),'ok')
                self.assertIn('data-look="cosmos"',read(y+'/overview'))
                self.assertIn('class="scene home classic"',read(x+'/home'))
                self.assertNotIn('class="shelf"',cover)
                with client.open(Request(x+'/overview',method='HEAD'),timeout=5) as response:
                    self.assertEqual(response.status,200)
                home = read(x+'/semester',urlencode(dict(token=token,semester='大二上')).encode())
                self.assertNotIn('class="scene ',home)
                self.assertIn('data-term="大二上"',home)
                self.assertIn('href="'+hub.prefix(root,'乙')+'/subject"',home)
                self.assertIn('url('+hub.prefix(root,'甲')+'/themes/cosmos.webp)',home)
                self.assertNotIn('semester',workspace.load(root/'subjects/乙/subject.json'))
                form = urlencode(dict(token=token,subject='乙')).encode()
                with self.assertRaises(HTTPError) as err:
                    read(y+'/switch',form)
                self.assertEqual(err.exception.code,403)
                err.exception.close()
                self.assertIn(hub.prefix(root,'乙')+'/subjects',read(x+'/switch',form))
                self.assertIn(hub.prefix(root,'甲')+'/subjects',read(x+'/study'))
                self.assertIn('data-course-id="'+workspace.course_id(root,'甲')+'"',read(x+'/study'))
                other=read(y+'/study')
                menu=re.search(r'<details class="quick-course">.*?</details>',other,re.S).group()
                self.assertIn('href="'+hub.prefix(root,'甲')+'/study"',menu)
                self.assertNotIn(workspace.course_id(root,'甲'),other.replace(menu,''))
                self.assertIn('data-course-id="'+workspace.course_id(root,'乙')+'"',other)
                self.assertIn(hub.prefix(root,'甲')+'/position',read(x+'/position.js'))
                doc = 'a'*64
                for name in ('甲','乙'):
                    out = root/'subjects'/name/'converted'
                    (out/'manifest.json').write_text(json.dumps([dict(sha256=doc, units=1)]),'utf8')
                payload = json.dumps(dict(document=doc, unit=1, part=1, scroll=70)).encode()
                req = Request(x+'/position', payload, headers={'Origin':origin,'X-Study-Key':token})
                with client.open(req, timeout=5) as response:
                    self.assertTrue(json.load(response)['saved'])
                self.assertTrue((root/'subjects/甲/converted/positions'/(doc+'.json')).exists())
                self.assertFalse((root/'subjects/乙/converted/positions').exists())
                self.assertFalse(list(root.glob('subjects/*/converted/.desk.json')))
                original = root/'subjects/甲/subject.json'
                workspace.run(root,'create','替换')
                original.replace(root/'subjects/替换/subject.json')
                with self.assertRaises(HTTPError) as moved:
                    read(x+'/study')
                self.assertEqual(moved.exception.code,409)
                moved.exception.close()
            finally:
                hub.control(root,'stop')
                for _ in range(60):
                    try:
                        (root/'.hub/desk.log').rename(root/'.hub/test.log')
                        break
                    except PermissionError:
                        time.sleep(.05)
