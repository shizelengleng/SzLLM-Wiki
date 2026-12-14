"""On-demand, local Office rendering. DOCX anchors remain paragraph numbers."""
import tempfile,hashlib,threading,shutil,subprocess,json
from pathlib import Path
from workspace import original
lock=threading.Lock()
FORMATS={'.doc','.docx','.ppt','.pptx'}


def pdf_path(raw,root,r):
    from exam import filee,run
    src=original(raw,r)
    if src.suffix.lower() not in FORMATS:raise ValueError('请核对文档格式')
    with src.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=r['sha256']:raise ValueError('文档已更新，请重新导入')
    dest=(root/r['folder']).resolve()
    if not dest.is_relative_to(root.resolve()):raise ValueError('目录无效')
    pdf=dest/'office-preview.pdf'
    with lock:
        if pdf.is_file():return pdf
        with tempfile.TemporaryDirectory(dir=dest) as tmp:
            if filee():run([filee(),'convert',src,'--to','pdf','-o',tmp,'--json'])
            elif shutil.which('soffice'):
                run(['soffice','-env:UserInstallation='+(Path(tmp)/'profile').as_uri(),'--headless','--convert-to','pdf','--outdir',tmp,src])
            else:raise ValueError('查看 Office 页面需要 Filee 或 LibreOffice')
            results=list(Path(tmp).glob('*.pdf'))
            if len(results)!=1:raise ValueError('无法生成排版预览')
            results[0].replace(pdf)
    return pdf


def locate(raw,root,r,n,physical=False):
    import pymupdf
    path=pdf_path(raw,root,r)
    with pymupdf.open(path) as doc:
        count=len(doc);message=''
        if not physical and r['source'].lower().endswith('.docx'):
            with (path.parent/'blocks.jsonl').open(encoding='utf8') as f:
                row=next((x for x in map(json.loads,f) if x['number']==n),None)
            if row is None:raise ValueError('段落不存在')
            needle=''.join(row['text'].split())[:50]
            hits=[p.number+1 for p in doc if needle and needle in ''.join(p.get_text().split())]
            message=f'第 {n} 个内容块 · '+('按文字定位，页码以排版预览为准' if len(hits)==1 else '无法唯一定位，请在文档中核对')
            n=hits[0] if len(hits)==1 else 1
        if not 1<=n<=count:raise ValueError('页码超出文档范围')
        return n,count,message


def image(raw,root,r,n):
    import pymupdf
    with pymupdf.open(pdf_path(raw,root,r)) as doc:
        if not 1<=n<=len(doc):raise ValueError('页码无效')
        return doc[n-1].get_pixmap(dpi=128).tobytes('png')
