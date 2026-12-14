from pathlib import Path
from io import BytesIO
import hashlib
import json

IMAGES = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff'}


def frame(image, index):
    from PIL import Image, ImageOps
    image.seek(index)
    rgba = ImageOps.exif_transpose(image).convert('RGBA')
    white = Image.new('RGB', rgba.size, 'white')
    white.paste(rgba, mask=rgba.getchannel('A'))
    return white


def image_pdf(src, path):
    from PIL import Image
    import pymupdf as pdf
    with Image.open(src) as image, pdf.open() as doc:
        for i in range(getattr(image, 'n_frames', 1)):
            rgb = frame(image, i)
            stream = BytesIO()
            rgb.save(stream, 'PNG')
            page = doc.new_page(width=rgb.width * 72 / 300, height=rgb.height * 72 / 300)
            page.insert_image(page.rect, stream=stream.getvalue())
        doc.save(path)


def read_unit(raw, output, source, number):
    records = json.loads((output/'manifest.json').read_text('utf8'))
    item = next((r for r in records if r['source'] == source), None)
    if not item or 'error' in item:
        raise ValueError('请先成功导入该资料')
    from workspace import original
    src = original(raw,item)
    with src.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != item['sha256']:
            raise ValueError('原件已变更，请重新 ingest')
    folder = (output/item['folder']).resolve()
    if not folder.is_relative_to(output.resolve()):
        raise ValueError('索引路径无效')
    with (folder/'blocks.jsonl').open(encoding='utf8') as f:
        row = next((r for r in map(json.loads, f) if r['number']==number), None)
    if row is None:
        raise ValueError('页码或块编号不存在，编号从 1 开始')
    row.update(source=source, original=str(src), sha256=item['sha256'])
    if src.suffix.lower() in IMAGES | {'.pdf'}:
        preview = folder/f'original-{number}.png'
        if src.suffix.lower() in IMAGES:
            from PIL import Image
            with Image.open(src) as im:
                frame(im,number-1).save(preview)
        else:
            import pymupdf as pdf
            with pdf.open(src) as doc:
                doc[number-1].get_pixmap(dpi=150).save(str(preview))
        row['preview'] = str(preview)
    return row
