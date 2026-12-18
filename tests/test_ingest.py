import sys, json, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from exam import ingest
import pymupdf as pdf
from docx import Document

class TestIngest(unittest.TestCase):
    def test_parallel_subjects(self):
        import exam, workspace
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            workspace.run(root,'init')
            courses = []
            for name in ('甲','乙'):
                workspace.run(root,'create',name)
                course = root/'subjects'/name
                (course/'raw'/'讲义.txt').write_text(name,'utf8')
                courses.append((course/'raw',course/'converted'))
            barrier = Barrier(2,timeout=10)
            original = exam.extract
            def convert(src,dest,*args):
                with self.assertRaisesRegex(ValueError,'导入锁'):
                    ingest(src.parent,src.parent.parent/'converted')
                barrier.wait()
                return original(src,dest,*args)
            with patch.object(exam,'extract',convert), ThreadPoolExecutor(2) as pool:
                results = list(pool.map(lambda pair: ingest(*pair),courses))
            for (raw,out),rows in zip(courses,results):
                self.assertNotIn('error',rows[0])
                block = json.loads((out/rows[0]['folder']/'blocks.jsonl').read_text('utf8'))
                self.assertEqual(block['text'],raw.parent.name)
                self.assertTrue(ingest(raw,out)[0]['cached'])
            def change(src,*args):
                rows = original(src,*args)
                src.write_text('新版','utf8')
                return rows
            with patch.object(exam,'extract',change):
                self.assertIn('资料发生变化',ingest(*courses[0],force=True)[0]['error'])
            self.assertTrue(ingest(*courses[1])[0]['cached'])
            self.assertNotIn('error',ingest(*courses[0])[0])

    def test_failed_reconversion_preserves_previous_files(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            raw,out=Path(tmp)/'raw',Path(tmp)/'converted'
            raw.mkdir()
            (raw/'a.txt').write_text('保留','utf8')
            item,=ingest(raw,out,force=True)
            folder=out/item['folder']
            original={p.name:p.read_bytes() for p in folder.iterdir()}
            manifest=(out/'manifest.json').read_bytes()
            def interrupt(src,dest,*args):
                (dest/'blocks.jsonl').write_bytes(b'')
                raise InterruptedError('中断')
            with patch('exam.extract',interrupt):
                self.assertTrue(ingest(raw,out,force=True)[0]['retained'])
            self.assertEqual((out/'manifest.json').read_bytes(),manifest)
            self.assertEqual({p.name:p.read_bytes() for p in folder.iterdir()},original)
            self.assertEqual(read_unit(raw,out,'a.txt',1)['text'],'保留')

    def test_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            raw=root/'raw'
            raw.mkdir()
            source=raw/'test.docx'
            doc=Document()
            doc.add_paragraph('数 据 俳环  2026')
            doc.save(source)
            before=source.read_bytes()
            out=root/'out'
            item,=ingest(raw,out)
            row=json.loads((out/item['folder']/'blocks.jsonl').read_text('utf8'))
            self.assertEqual(row['text'],'数 据 俳环  2026')
            self.assertEqual(source.read_bytes(),before)
            self.assertTrue(ingest(raw,out)[0]['cached'])
            with self.assertRaises(ValueError):
                ingest(raw,raw/'out')
from pages import read_unit
from PIL import Image
import shutil

class TestPages(unittest.TestCase):
    @unittest.skipUnless(shutil.which('tesseract'), 'requires OCR')
    def test_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw=Path(tmp)/'raw'
            raw.mkdir()
            out=raw.parent/'converted'
            src=raw/'课堂笔记.tiff'
            Image.new('RGB',(700,500),'white').save(src,save_all=True,append_images=[Image.new('RGB',(700,500),'orange')])
            item,=ingest(raw,out,'eng')
            self.assertEqual(item['ocr'],[1,2])
            row=read_unit(raw,out,src.name,2)
            with Image.open(row['preview']) as image:
                self.assertEqual(image.getpixel((0,0)),(255,165,0))
            with pdf.open(out/item['folder']/'searchable.pdf') as doc:
                self.assertEqual(doc[1].get_text(),row['text'])
            with self.assertRaises(ValueError):
                read_unit(raw,out,src.name,3)
            src.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'变更'):
                read_unit(raw,out,src.name,1)

    def test_visual_without_engine(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            raw=Path(tmp)/'raw'
            raw.mkdir()
            out=raw.parent/'converted'
            for ext in ('png','jpeg','bmp','webp'):
                Image.new('RGB',(128,72),'white').save(raw/('note.'+ext))
            with patch('exam.shutil.which',return_value=None):
                records=ingest(raw,out)
                self.assertEqual(len(records),4)
                for item in records:
                    self.assertEqual(item['visual'],[1])
                    self.assertNotIn('editable.docx',item['files'])
                    self.assertTrue(Path(read_unit(raw,out,item['source'],1)['preview']).exists())
