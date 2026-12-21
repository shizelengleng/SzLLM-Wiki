from pathlib import Path
import sys, tempfile, unittest, json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from source_changes import Monitor

class SourceMonitorTest(unittest.TestCase):
    def test_isolation_cache_recovery_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            courses=[(n,Path(tmp).resolve()/n) for n in ('a','b')]
            for _,p in courses:
                (p/'raw').mkdir(parents=True)
                (p/'converted').mkdir()
                (p/'converted/manifest.json').write_text('[]')
            watch=Monitor(lambda:courses,.1)
            file=courses[0][1]/'raw/a.txt'
            file.write_text('text')
            watch.poll()
            self.assertIn('1',watch.label(*courses[0]))
            self.assertEqual('',watch.label(*courses[1]))
            cached=watch.cache[courses[0]]['a.txt']
            watch.poll()
            self.assertIs(cached,watch.cache[courses[0]]['a.txt'])
            manifest=courses[0][1]/'converted/manifest.json'
            manifest.write_text('{')
            watch.poll()
            self.assertIn('暂',watch.label(*courses[0]))
            manifest.write_text(json.dumps([dict(source='a.txt',sha256=cached[1])]))
            watch.poll()
            self.assertEqual('',watch.label(*courses[0]))
            file.unlink()
            watch.poll()
            self.assertIn('1',watch.label(*courses[0]))
            watch.start()
            watch.close()
            self.assertFalse(watch.worker.is_alive())
