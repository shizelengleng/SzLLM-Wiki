if __name__ == '__main__':
    import integrity
    integrity.guard()

import optional_env, catalog
from pages import IMAGES, image_pdf, read_unit
import argparse, hashlib, json, shutil, subprocess, tempfile, re
from pathlib import Path
def filee():
    exe = shutil.which('filee-cli') or shutil.which('filee')
    if exe and exe.lower().endswith('.cmd'):
        exe = Path(exe).parent.parent / 'filee-cli.exe'
        return str(exe) if exe.exists() else None
    return exe


def run(args):
    result = subprocess.run(args, capture_output=True, timeout=180)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).decode('utf8','replace')[-600:])
    return result.stdout


def preflight(raw, output):
    import sys, importlib, os
    from workspace import roots
    raw, output = raw.resolve(), output.resolve()
    result = dict(executable=sys.executable, python=sys.version.split()[0],
                  raw=str(raw), out=str(output), status='blocked')
    if sys.version_info < (3, 11):
        return dict(result, code='PYTHON_VERSION', next_action='选择 Python 3.11+ 后重新检查')
    try:
        for _, folder in roots(raw):
            if not folder.is_dir() or not os.access(folder, os.R_OK):
                raise ValueError(f'资料夹不可读：{folder}')
            if output.is_relative_to(folder) or folder.is_relative_to(output):
                raise ValueError('输出目录与资料夹不能相互包含')
        parent = output
        while not parent.exists():
            parent = parent.parent
        if not parent.is_dir() or not os.access(parent, os.W_OK):
            raise ValueError('请选择可写的输出目录')
        files = catalog.plan(raw)
        if not files:
            raise ValueError('未找到资料，请确认路径及外部引用')
    except (ValueError, OSError, KeyError, TypeError, ImportError) as exc:
        return dict(result, code='CHECK_INPUT', next_action=str(exc))
    broken = {}
    for key in sorted({k for row in files for k in catalog.FORMATS.get(row['ext'], ())}):
        try:
            if key == 'filee':
                if not filee():
                    raise ImportError('Filee')
            else:
                importlib.import_module(optional_env.GROUPS[key][1])
        except Exception as exc:
            broken[key] = type(exc).__name__
    for row in files:
        row['missing'] = [k for k in catalog.FORMATS.get(row['ext'], ()) if k in broken]
    usable = sum(row['count'] for row in files if row['supported'] and not row['missing'])
    state = 'blocked' if not usable else 'partial' if usable < sum(r['count'] for r in files) else 'ready'
    return dict(result, status=state, files=files, broken=broken, usable=usable,
                next_action='可以导入' if state == 'ready' else '检查格式与组件，仅处理可用资料；不要自动安装')


def doctor():
    from importlib.metadata import version, PackageNotFoundError
    import sys
    packages = {}
    for name in ('PyMuPDF','python-docx','python-pptx','Pillow'):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    engine = shutil.which('tesseract')
    info = dict(executable=sys.executable, python=sys.version.split()[0], packages=packages, filee=filee(), tesseract=engine, languages=[])
    if engine:
        try:
            info['languages']=run([engine,'--list-langs']).decode('utf8','replace').splitlines()[1:]
        except (OSError,RuntimeError,subprocess.TimeoutExpired) as exc:
            info['engine_error']=str(exc)
    print(json.dumps(info))


def convert_pdf(src, dest, lang, force):
    import pymupdf as pdf
    with pdf.open(src) as doc, pdf.open() as out:
        if doc.needs_pass:
            raise ValueError('PDF 加密，请提供可读取的副本')
        modes = []
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)/'page'
            for p in doc:
                text = p.get_text().strip()
                image = any(pdf.Rect(i['bbox']).get_area() > p.rect.get_area()*.35 for i in p.get_image_info())
                scan = force or (not text and (image or p.get_images() or p.get_drawings())) or (image and len(text)<12)
                if scan:
                    try:
                        if not shutil.which('tesseract'):
                            raise FileNotFoundError('tesseract')
                        pix = p.get_pixmap(dpi=300, alpha=False)
                        pix.save(str(base)+'.png')
                        run(['tesseract',str(base)+'.png',str(base),'-l',lang,'pdf'])
                        with pdf.open(str(base)+'.pdf') as layer:
                            out.insert_pdf(layer)
                        modes.append('ocr')
                    except (FileNotFoundError, RuntimeError, subprocess.TimeoutExpired):
                        out.insert_pdf(doc,from_page=p.number,to_page=p.number)
                        modes.append('visual')
                else:
                    out.insert_pdf(doc, from_page=p.number, to_page=p.number)
                    modes.append('native')
        target = dest/('pages.pdf' if 'visual' in modes else 'searchable.pdf')
        out.save(target, deflate=True)
    word = None
    if optional_env.available('word'):
        from docx import Document
        word = Document()
    rows = []
    with pdf.open(target) as doc:
        for n, page in enumerate(doc):
            text = page.get_text()
            rows.append(('page', n+1, modes[n], text))
            if word is None:
                continue
            if n:
                word.add_page_break()
            for line in text.splitlines():
                if line.strip():
                    word.add_paragraph(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', line)).paragraph_format.space_after = 0
    if word is not None and any(row[3].strip() for row in rows):
        word.save(dest/'editable.docx')
    return rows


def extract(src, dest, lang, force):
    ext = src.suffix.lower()
    if ext in IMAGES:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'frames.pdf'
            image_pdf(src, path)
            return convert_pdf(path, dest, lang, True)
    if ext in ('.doc','.ppt'):
        if not filee():
            raise ValueError('旧格式需要 Filee 和 LibreOffice')
        with tempfile.TemporaryDirectory() as tmp:
            run([filee(),'convert',src,'--to','pdf','-o',tmp,'--json'])
            files = list(Path(tmp).glob('*.pdf'))
            if len(files)!=1:
                raise ValueError('Filee 未输出唯一 PDF，请检查本地引擎')
            return convert_pdf(files[0],dest,lang,force)
    if ext == '.pdf':
        return convert_pdf(src,dest,lang,force)
    if ext == '.docx':
        from docx import Document
        from docx.table import Table
        rows = []
        for n,b in enumerate(Document(src).iter_inner_content(),1):
            text = '\n'.join('\t'.join(c.text for c in r.cells) for r in b.rows) if isinstance(b,Table) else b.text

            rows.append(('block',n,'native',text))
        return rows
    if ext == '.pptx':
        from pptx import Presentation
        rows = []
        for n,s in enumerate(Presentation(src).slides,1):
            parts = []
            for shape in s.shapes:
                if shape.has_text_frame:
                    parts.append(shape.text)
                if shape.has_table:
                    parts.extend('\t'.join(c.text for c in r.cells) for r in shape.table.rows)
            if s.has_notes_slide and s.notes_slide.notes_text_frame:
                parts.append(s.notes_slide.notes_text_frame.text)
            rows.append(('slide',n,'native','\n'.join(parts)))
        return rows
    if ext in ('.md','.txt'):
        try:
            text = src.read_text('utf-8-sig')
        except UnicodeDecodeError:
            text = src.read_text('gb18030')
        return [('file',1,'native',text)]
    raise ValueError('不支持此格式')


def shared_cache(raw, output):
    if (raw.parent/'subject.json').is_file() and raw.parent.parent.name=='subjects' and output==raw.parent/'converted':
        from workspace import config
        root=raw.parents[2]
        config(root)
        return root/'shared'/'cache'


def copy_conversion(src,dst):
    # Publish only completed conversion outputs. Never include learning records or original-page previews.
    if dst.exists():return
    try:
        dst.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
            stage=Path(tmp)/'data'
            stage.mkdir()
            for name in ('meta.json','blocks.jsonl','content.md','pages.pdf','searchable.pdf','editable.docx'):
                if (src/name).is_file():shutil.copyfile(src/name,stage/name)
            stage.rename(dst)
    except OSError:
        pass  # Sharing is optional. Normal local conversion still works.


def ingest(raw, output, lang='chi_sim+eng', force=False, skip=None):
    raw, output = raw.resolve(), output.resolve()
    if not raw.is_dir() or output.is_relative_to(raw):
        raise ValueError('请指定有效的 raw 目录，输出必须在 raw 外')
    output.mkdir(parents=True,exist_ok=True)
    from desk import acquire_instance
    try:
        guard = acquire_instance(output, '.ingest.lock')
    except OSError as exc:
        raise ValueError('无法取得学科导入锁，请检查是否正在导入及目录权限。') from exc
    with guard:
        return _ingest(raw,output,lang,force,skip)


def _convert_stage(src,dest,lang,force,digest,key):
    meta=dest/'meta.json'
    rows=extract(src,dest,lang,force)
    with src.open('rb') as check:
        if hashlib.file_digest(check,'sha256').hexdigest()!=digest:
            raise ValueError('转换期间资料发生变化，请保存后重新导入')
    with (dest/'blocks.jsonl').open('w',encoding='utf8') as f:
        for kind,n,mode,text in rows:
            print(json.dumps(dict(kind=kind,number=n,method=mode,text=text),ensure_ascii=False),file=f)
    (dest/'content.md').write_text('\n\n'.join(f'## {k} {n} · {m}\n\n{t}' for k,n,m,t in rows),'utf8')
    info=dict(folder=key,units=len(rows),visual=[n for _,n,m,_ in rows if m=='visual'],ocr=[n for _,n,m,_ in rows if m=='ocr'],empty=[n for _,n,_,t in rows if not t.strip()],files=sorted(['blocks.jsonl','content.md'] +
        (['pages.pdf' if any(r[2]=='visual' for r in rows) else 'searchable.pdf'] +
        (['editable.docx'] if optional_env.available('word') and any(r[3].strip() for r in rows) else []) if rows and rows[0][0]=='page' else [])))
    meta.write_text(json.dumps(info),'utf8')
    return info


def _ingest(raw,output,lang,force,skip):
    cache=shared_cache(raw,output)
    manifest = output/'manifest.json'
    previous = {}
    if manifest.exists():
        previous = {row['source']:row for row in json.loads(manifest.read_text('utf-8-sig'))
                    if 'error' not in row and row.get('folder')}
    results=[]
    for src,name,prefix in catalog.entries(raw):
        item={'source':name}
        if prefix:item['prefix']=prefix
        results.append(item)
        try:
            with src.open('rb') as f:
                digest=hashlib.file_digest(f,'sha256').hexdigest()
            item['sha256']=digest
            key=hashlib.sha256(f'v3:{digest}:{src.suffix.lower()}:{lang}:{force}'.encode()).hexdigest()[:20]
            dest=output/key
            old=previous.get(name,{})
            if old.get('conversion_key')==key and re.fullmatch('[0-9a-f]{20}',old['folder']):
                dest=output/old['folder']
            item['conversion_key']=key
            meta=dest/'meta.json'
            if cache and not force and dest.name==key and not dest.exists() and (cache/key/'meta.json').is_file():
                copy_conversion(cache/key,dest)
            if meta.exists() and not force:
                info=json.loads(meta.read_text('utf8'))
                if not info.get('visual') and not ('pages.pdf' in info['files'] or ('searchable.pdf' in info['files'] and 'editable.docx' not in info['files'] and optional_env.available('word') and len(info['empty'])<info['units'])) and all((dest/name).is_file() for name in info['files']):
                    item.update(info, cached=True)
                    continue
            if skip and src.suffix.lower() in skip:
                item.update(error=skip[src.suffix.lower()],skipped=True)
                continue
            with tempfile.TemporaryDirectory(dir=output) as tmp:
                stage=Path(tmp)/'converted'
                stage.mkdir()
                if dest.exists():
                    key=hashlib.sha256((key+tmp).encode()).hexdigest()[:20]
                    dest=output/key
                info=_convert_stage(src,stage,lang,force,digest,key)
                stage.rename(dest)
            if cache and not force and not info["visual"]:copy_conversion(dest,cache/key)
            item.update(info,cached=False)
        except Exception as exc:
            item['error']=str(exc) or type(exc).__name__
    import records as store
    with store.writing(output):
        manifest = output / 'manifest.json'
        course = output / 'course.json'
        if course.exists() and manifest.exists():
            import study
            book = store.load(course)
            previous_manifest = store.load(manifest)
            try:
                study.validate(book, previous_manifest)
            except ValueError:
                # Repeated imports must not displace the last readable index.
                pass
            else:
                store.write(output / 'history/manifest.published.json', previous_manifest)
        published=[]
        for item in results:
            old=previous.get(item['source'])
            if ('error' in item and old and old.get('sha256')==item.get('sha256')
                    and (output/old['folder']/'blocks.jsonl').is_file()):
                published.append(old)
                item['retained']=True
            else:
                published.append(item)
        store.write(manifest, published)
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['preflight','doctor','ingest','read','serve','status','stop','plan','search'])
    parser.add_argument('--raw',type=Path,default=Path('raw'))
    parser.add_argument('--out',type=Path)
    parser.add_argument('--lang',default='chi_sim+eng')
    parser.add_argument('--force-ocr',action='store_true')
    parser.add_argument('--port',type=int,default=50828)
    parser.add_argument('--query')
    parser.add_argument('--source')
    parser.add_argument('--number',type=int,default=1)
    args=parser.parse_args()
    output=(args.out or args.raw.resolve().parent/'converted').resolve()
    if args.action == 'preflight':
        report = preflight(args.raw, output)
        print(json.dumps(report, ensure_ascii=False))
        raise SystemExit(2 if report['status'] == 'blocked' else 0)
    if output.is_relative_to(args.raw.resolve()):
        parser.error('输出必须在 raw 外')
    if args.action=='doctor':
        doctor()
        raise SystemExit

if __name__=='__main__':
    if args.action=='read':
        if not args.source:
            parser.error('请提供 --source')
        try:
            print(json.dumps(read_unit(args.raw,output,args.source,args.number),ensure_ascii=False))
        except (OSError,ValueError) as exc:
            parser.error(str(exc))
        raise SystemExit
    if args.action in ('serve','status','stop'):
        from desk import control
        control(output,args.action,args.port,args.raw.resolve())
        raise SystemExit
    if args.action=='plan':
        print(json.dumps(catalog.plan(args.raw),ensure_ascii=False))
        raise SystemExit
    if args.action=='search':
        if not args.query: parser.error('--query required')
        records=json.loads((output/'manifest.json').read_text('utf8'))
        for hit in catalog.search(output,records,args.query):
            print(json.dumps(hit,ensure_ascii=False))
        raise SystemExit
    data=ingest(args.raw,output,args.lang,args.force_ocr)
    print(json.dumps(data,ensure_ascii=False,indent=2))
    raise SystemExit(int(not data or any('error' in d for d in data)))
