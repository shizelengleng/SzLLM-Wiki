import sys, json, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from exam import ingest
import pymupdf as pdf
from docx import Document

class TestIngest(unittest.TestCase):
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
