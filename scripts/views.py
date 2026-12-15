from html import escape
from pathlib import Path
import json, shutil
from optional_env import GROUPS, BASE, available


from paper import layout
import office, subprocess


def settings(extra=''):
    body='<h1>文件处理环境</h1><p>浏览已导入的资料、读取 TXT 和 Markdown 只需 Python。选择需要的组件，确认后才会联网下载。</p>'
    body=extra+body
    for k,(name,_,spec) in GROUPS.items():
        action='<em>已安装</em>' if available(k) else f'<a class="pill" href="/confirm/{k}">选择安装</a>'
        body+=f'<article><div><b>{name}</b><small>{spec}</small></div>{action}</article>'
    body+='<p>导入 PDF 只需 PDF 组件。需要可编辑的 Word 副本时再安装 Word 组件。图片导入需要图片和 PDF 组件。PPTX 组件会同时安装所需依赖。</p><h2>系统工具</h2>'
    for name,exe,hint in [('扫描文字识别','tesseract','缺少时保留原页，交给视觉 Agent'),('旧版 DOC 和 PPT','filee','需要 Filee 和 LibreOffice 引擎')]:
        state='已检测到' if shutil.which(exe) or shutil.which(exe+'-cli') else '需单独安装'
        body+=f'<article><div><b>{name}</b><small>{hint}</small></div>{state}</article>'
    return layout(body,True)


def confirm(key,token):
    name,_,spec=GROUPS[key]
    return layout(f'''<h1>安装{name}组件</h1><section>将通过 pip 下载 {spec} 和所需依赖。只向软件源请求安装包，课程文件留在本机。<p>安装目录　{escape(str(BASE/key))}</p><form method="post" action="/install/{key}"><input type="hidden" name="token" value="{token}"><button>确认下载并安装</button>　<a href="/settings">取消</a></form><small>下载期间请保留此页面，最长等待 5 分钟。</small></section>''',True)


def home(records,root,query):
    from catalog import search
    from pages import IMAGES
    from paper import icon
    matches={}
    if query:
        for h in search(root,records,query):
            matches.setdefault(h['index'],[]).append(h)
    total=len(matches) if query else len(records)
    body=f'<div class="library"><div class="libhead"><h1>课程资料</h1><a class="mini" href="/import">{icon("upload")}导入资料</a></div>'
    body+=f'<form class="search"><input type="search" aria-label="搜索资料" name="q" value="{escape(query)}" placeholder="在资料中搜索知识点"><button>搜索</button></form>'
    summary=f'{total} 份资料中找到 {sum(map(len,matches.values()))} 处匹配　<a href="/">清除搜索</a>' if query else f'全部资料 · {total} 份'
    body+=f'<small>{summary}</small>'
    if not records:
        body+='<section>把课件放进 raw 文件夹，再选择「导入资料」。</section>'
    elif query and not matches:
        body+='<p>没有找到相关内容，试试更短的关键词。</p>'
    for i,r in enumerate(records):
        if query and i not in matches:continue
        name=escape(r['source'])
        ext=Path(r['source']).suffix.lower()
        kind='pdf' if ext=='.pdf' else 'slides' if ext in {'.ppt','.pptx'} else 'file'
        chip=f'<span class="filetype {kind}">{escape(ext[1:].upper() or "文件")}</span>'
        if 'error' in r or not r['units']:
            detail=escape(r.get('error','暂无内容'))+'　<a href="/settings">检查环境</a>'
        elif ext not in IMAGES|office.FORMATS|{'.pdf','.txt','.md','.markdown'}:
            detail='请在资料夹中打开原件'
            if query:detail+=f' · {len(matches[i])} 处匹配'
        else:
            from urllib.parse import quote
            suffix='&amp;q='+quote(query)+'#passage' if query and ext in {'.txt','.md','.markdown'} else ''
            name=f'<a href="/read/{i}?n={matches[i][0]["number"] if query else 1}{suffix}">{name}</a>'
            detail=f"{r['units']} 页" if ext=='.pdf' else '查看排版预览' if ext in office.FORMATS else '查看原件'
            if not query:
                from folio import resume
                detail += resume(root,r,i)
            if query:
                detail=''
                for h in matches[i]:
                    snippet=escape(h['snippet']) if ext in {'.md','.txt','.markdown'} else ''
                    detail+=f'<a class="hit" href="/read/{i}?n={h["number"]}{suffix}">第 {h["number"]} {unit(h["kind"])}</a>{snippet} '
        body+=f'<article>{chip}<div><b>{name}</b><small>{detail}</small></div></article>'
    return layout(body+'</div>')


def document_pair(root, items, index):
    """Resolve an explicitly registered PDF and its separate transcript."""
    from records import load
    try:
        pairs = load(root / 'document-pairs.json')
    except (OSError, ValueError):
        return ''
    if not isinstance(pairs, dict):
        return ''
    item = items[index]
    source = item['source']
    ext = Path(source).suffix.lower()
    for number, candidate in enumerate(items):
        target = candidate['source']
        target_ext = Path(target).suffix.lower()
        if not candidate.get('units') or candidate.get('error'):
            continue
        if ext == '.pdf' and pairs.get(source) == target and target_ext in TEXT_FORMATS:
            return f'<a href="/read/{number}">关联文本</a>'
        if ext in TEXT_FORMATS and target_ext == '.pdf' and pairs.get(target) == source:
            return f'<a href="/read/{number}">关联原件</a>'
    return ''


TEXT_FORMATS = {'.txt', '.md', '.markdown'}


def reader(root,records,i,n,raw=None,physical=False,params=None,token=""):
    if not 0<=i<len(records): raise ValueError
    r=records[i]
    params = params or {}
    text_mode = params.get('view') == ['text'] and Path(r['source']).suffix.lower() == '.pdf'
    count=r['units'];requested=n;extra='';note='';field=''
    from pages import IMAGES
    ext=Path(r['source']).suffix.lower()
    if ext in office.FORMATS:
        try:
            n,count,message=office.locate(raw or root.parent/'raw',root,r,n,physical)
        except (OSError,ImportError,ValueError,RuntimeError,subprocess.SubprocessError):
            return layout('<h1>原页暂不可用</h1><p>请检查原件、PDF 组件与 Filee 或 LibreOffice。<a href="/settings">查看设置</a></p>')
        extra='&amp;physical=1';field='<input type="hidden" name="physical" value="1">'
        note='<p>'+escape(message or 'Office 排版预览 · 字体和分页可能与原件有差异')+'</p>'
    if not 1<=n<=count:raise ValueError
    if text_mode:
        extra = '&amp;view=text'
        field = '<input type="hidden" name="view" value="text">'
    if not text_mode and ext in IMAGES|office.FORMATS|{'.pdf'}:
        preview=f'<img class="original" alt="原页暂不可用，请检查原件和环境设置" src="/preview/{i}?n={n}&amp;v={r["sha256"]}">'
    elif text_mode or ext in TEXT_FORMATS:
        path=(root/r['folder']/'blocks.jsonl').resolve()
        if not path.is_relative_to(root.resolve()):raise ValueError
        with path.open(encoding='utf8') as f:
            row=next(row for j,row in enumerate(map(json.loads,f),1) if j==n)
        import folio
        preview = folio.render(row['text'], n, params, text_mode=text_mode)
        if text_mode and not row['text'].strip():
            preview = '<p>本页暂无转换文本。</p>'
    else:
        return layout(f'<h1>{escape(r["source"])}</h1><p>此格式暂不支持原页预览。请在资料夹中打开原件。</p>')
    if token and ext in {'.txt','.md','.markdown','.pdf'}:
        preview = '''<details class="copyEditor"><summary>学习副本</summary><div><small>可修改当前文本单元，原件保持不变。</small>
        <textarea aria-label="副本正文" disabled></textarea><button type="button" disabled>保存副本</button> <span role="status"></span></div></details>''' + preview
    if token:
        preview += f'<script defer src="/position.js" data-key="{token}" data-unit="{n}" data-document="{escape(r["sha256"])}" data-physical="{int(ext in office.FORMATS)}" data-text-view="{int(text_mode)}"></script>'
    related=[]
    if (root/'course.json').is_file():
        import study
        try:
            book=study.load(root/'course.json')
            study.validate(book,records)
            for t in book['topics']:
                if ext=='.docx' and physical:continue
                anchor=requested if ext=='.docx' else n
                if (t['source']==r['source'] and anchor in t['pages']) or any(v['source']==r['source'] and anchor==v['page'] for ev in t.get('evidence',{}).values() for v in ev['refs']):
                    related.append(f'<a href="/study?topic={t["id"]}">{escape(t["title"])}</a>')
        except (OSError,ValueError,KeyError):pass
    back='<div class="backlinks">关联知识点　'+'　'.join(related)+'</div>' if related else ''
    prev=f'<a href="?n={n-1}{extra}">← 上一页</a>' if n>1 else ''
    nxt=f'<a href="?n={n+1}{extra}">下一页 →</a>' if n<count else ''

    links = [document_pair(root, records, i)]
    if ext == '.pdf':
        links.append(f'<a href="?n={n}">查看原页</a>' if text_mode else
                     f'<a href="?n={n}&amp;view=text">本页转换文本</a>')
    toolbar = '<nav class="pager" aria-label="资料视图">' + ''.join(filter(None, links)) + '</nav>'
    return layout(f'''<h1>{escape(r['source'])}</h1>{note}{toolbar}<nav class="pager">{prev}<form>{field}<input aria-label="页码" type="number" min="1" max="{count}" name="n" value="{n}"> / {count}　<button>跳转</button></form>{nxt}</nav>{back}{preview}''')


def unit(kind):
    return {'page':'页','slide':'张幻灯片','block':'个段落或表格','file':'个文件'}[kind]


def import_page(raw,token,status):
    from functools import partial
    page=partial(layout,importing=True)
    from catalog import plan
    groups=plan(raw)
    body=f'<h1>导入资料</h1><p>当前资料夹　{escape(str(raw))}</p>'
    from workspace import roots
    for prefix,folder in roots(raw):
        if prefix:body+=f'<p>引用　{escape(prefix)}　{escape(str(folder))}</p>'
    if status:
        body+=f'<section>{escape(status)}　<a href="/">查看资料</a></section>'
    if not groups:
        return page(body+'<section>请把资料放进上面的文件夹，然后<a href="/import">重新检查</a>。</section>')
    body+='<table class="formats"><thead><tr><th>文件格式</th><th>数量</th><th>导入状态</th></tr></thead><tbody>'
    for group in groups:
        action='可导入'
        if not group['supported']:
            action='暂不支持，将跳过'
        elif group['missing']:
            action='　'.join(f'<a href="/confirm/{k}">安装{GROUPS[k][0]}</a>' if k in GROUPS else '需单独安装 Filee 和 LibreOffice' for k in group['missing'])
        state='ready' if group['supported'] and not group['missing'] else 'pending'
        ext=escape(group['ext'].upper().lstrip('.') or '无扩展名')
        body+=f'<tr><th scope="row">{ext}</th><td>{group["count"]} 份</td><td><span class="{state}">{action}</span></td></tr>'
    body+='</tbody></table>'
    if not shutil.which('tesseract'):
        body+='<p>未检测到 OCR 引擎，扫描件会保留原图。</p>'
    body+='<p>相同内容优先使用缓存。缺少组件时可稍后重试，系统不会自动下载。</p>'
    if status.startswith('正在'):
        return page('<meta http-equiv="refresh" content="2">'+body)
    return page(body+f'<form method="post" action="/ingest"><input type="hidden" name="token" value="{token}"><button>导入可用资料</button></form>')
