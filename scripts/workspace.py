"""File-backed SzLLM-Wiki workspace. No persistent process required for management."""
import argparse, os, json, re, shutil, sys, secrets, hashlib
from pathlib import Path
from html import escape
if __name__ == '__main__':
    import integrity
    integrity.guard()

from records import load, write, writing


def check(name):
    if (not name or name != name.strip(' .') or len(name)>80 or
            re.search(r'[<>:"/\\|?*\x00-\x1f]',name) or (os.path.isreserved(name) if hasattr(os.path,'isreserved') else Path(name).is_reserved())):
        raise ValueError('名称无效，请使用简短的学科名或资料夹别名')
    return name


def subject(root,name):
    path=root/'subjects'/check(name)
    for folder in (path,path/'raw',path/'converted'):
        if folder.resolve()!=folder:raise ValueError('学科目录不能重定向到其他位置')
    return path


def course_id(root, name, *, persist=False):
    path = subject(root, name) / 'subject.json'
    if path.is_symlink() or not path.is_file():
        raise ValueError('学科配置缺失或已重定向')
    data = load(path)
    if not isinstance(data, dict):
        raise ValueError('学科配置无效')
    if 'id' not in data:
        # Preserve links from the first hub preview for existing courses.
        data['id'] = hashlib.sha256(name.encode()).hexdigest()[:24]
        if persist:
            write(path, data)
    if not isinstance(data['id'], str) or not re.fullmatch('[0-9a-f]{24}', data['id']):
        raise ValueError('学科编号无效')
    return data['id']


def config(root):
    state=load(root/'workspace.json')
    if state.get('format')!='studywiki-1':raise ValueError('无法识别主目录')
    return state


def names(root):
    return sorted(p.name for p in (root/'subjects').iterdir() if (p/'subject.json').is_file() and p.resolve()==p)


def roots(raw):
    raw=raw.resolve()
    yield '',raw
    if raw.name!='raw' or not (raw.parent/'subject.json').is_file() or raw.parent.parent.name!='subjects':return
    root=raw.parents[2]
    config(root)
    for alias,value in load(raw.parent/'sources.json').items():
        path=Path(value).resolve()
        if not path.is_dir() or root.is_relative_to(path) or path.is_relative_to(root):
            raise ValueError(f'请检查外部资料夹 {alias} 的位置或连接')
        yield '@'+check(alias)+'/',path


def original(raw,item):
    prefix=item.get('prefix','')
    for label,folder in roots(raw):
        if label==prefix and item['source'].startswith(prefix):
            src=(folder/item['source'][len(prefix):]).resolve()
            if src.is_relative_to(folder):return src
    raise ValueError('资料来源已变化，请重新导入')


def run(root,action,name='',source=None,alias=''):
    root=Path(root).resolve()
    if action!='init' and not (root/'workspace.json').is_file():raise ValueError('请先初始化主目录')
    with writing(root):
        if action=='init' and not (root/'workspace.json').exists():
            for key in ('subjects','shared'):
                if (root/key).resolve()!=root/key:raise ValueError('目录已重定向')
                (root/key).mkdir(exist_ok=True)
            write(root/'workspace.json',dict(format='studywiki-1',active=''))
        state=config(root)
        if action in ('list','init'):return dict(root=str(root),subjects=names(root),active=state['active'])
        name=name or state['active']
        path=subject(root,name)
        raw=path/'raw'
        out=path/'converted'
        if action=='create' and not path.exists():
            path.mkdir()
            raw.mkdir()
            out.mkdir()
            if (root/'workbench.default.json').is_file():
                shutil.copyfile(root/'workbench.default.json',out/'workbench.json')
            write(path/'sources.json',{})
            write(path/'subject.json',dict(name=name,id=secrets.token_hex(12)))
        if name not in names(root) or not raw.is_dir():raise ValueError('学科不存在或目录不完整')
        if action in ('copy','link'):
            if not source:raise ValueError('缺少 --source')
            src=Path(source).resolve(strict=True)
            if src.is_relative_to(root) or root.is_relative_to(src):raise ValueError('请选择主目录以外的资料')
            alias=check(alias or src.name)
            if action=='link':
                if not src.is_dir():raise ValueError('引用需要文件夹')
                links=load(path/'sources.json')
                if alias in links and links[alias]!=str(src):raise ValueError('别名已使用')
                if (raw/('@'+alias)).exists():raise ValueError('与本地目录重名')
                links[alias]=str(src)
                write(path/'sources.json',links)
            else:
                target=raw/alias
                if target.exists() or target.is_symlink():raise ValueError('同名资料已存在，未覆盖')
                if src.is_dir():
                    if any(p.is_symlink() or not p.resolve().is_relative_to(src) for p in src.rglob('*')):raise ValueError('目录含外部链接')
                    shutil.copytree(src,target)
                else:
                    with src.open('rb') as f,target.open('xb') as dest:shutil.copyfileobj(f,dest)
        if action in ('create','switch','serve'):
            state['active']=name
            write(root/'workspace.json',state)
        result=dict(subject=name,raw=str(raw),out=str(out),links=load(path/'sources.json'))
    if action=='serve':
        import hub
        result['url']=hub.control(root,'serve',name)['study_url']
    return result


def manager(raw,token):
    from paper import layout
    root=raw.parents[2]
    config(root)
    body='<div class="library"><h1>我的学科</h1><small>主目录　'+escape(str(root))+'</small>'
    for name in names(root):
        path=subject(root,name)
        active=path==raw.parent
        if active:
            semester=load(path/'subject.json').get('semester','')
            value=escape(semester) if isinstance(semester,str) else ''
            body+=f'<details><summary>{escape(name)} · {value or "设置学期"}</summary><form class="search" method="post" action="/semester"><input type="hidden" name="token" value="{token}"><input name="semester" value="{value}" maxlength="32" placeholder="如 大二上，留空取消分组" aria-label="当前学科学期"><button>保存学期</button></form></details>'
        state='当前学科' if active else '进入学科'
        body+=f'<article><div><b>{escape(name)}</b><small>{len(load(path/"sources.json"))} 个外部资料夹</small></div><form method="post" action="/switch"><input type="hidden" name="token" value="{token}"><input type="hidden" name="subject" value="{escape(name)}"><button class="mini">{state}</button></form></article>'
    return layout(body+f'<form class="search" method="post" action="/create"><input type="hidden" name="token" value="{token}"><input type="text" name="subject" required maxlength="80" placeholder="输入学科名" aria-label="学科名"><button>新建学科</button></form></div>')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['init','list','create','current','switch','copy','link','serve'])
    parser.add_argument('--root',required=True)
    for key in ('name','source','alias'):parser.add_argument('--'+key,default='')
    try:print(json.dumps(run(**vars(parser.parse_args())),ensure_ascii=False))
    except (ValueError,OSError,KeyError) as exc:
        print(json.dumps(dict(error=str(exc)),ensure_ascii=False));sys.exit(1)



def preferences(raw,token,managed,*,hub=False):
    hidden=f'<input type="hidden" name="token" value="{token}">'
    body='<section class="paths"><h2>存储与资料来源</h2>'
    hint='<p>统一工作台只管理当前工作区。<a href="/subjects">新建或切换学科</a>；更换主目录请从启动器重新选择。</p></section>'
    if managed:
        body+=f'<small>当前主目录　{escape(str(raw.parents[2]))}</small><h3>{escape(raw.parent.name)} 的资料夹</h3>'
        for alias,value in load(raw.parent/'sources.json').items():
            body+=f'<form action="/unlink" method="post">{hidden}<input type="hidden" name="alias" value="{escape(alias)}">{escape(alias)} · {escape(value)} <button class="mini">解除引用</button></form>'
        body+=f'''<form action="/link" method="post">{hidden}<input name="source" type="text" required placeholder="外部资料夹绝对路径" aria-label="外部资料夹"><input name="alias" type="text" placeholder="别名（可选）" aria-label="别名"><button>添加引用</button></form><small>仅更新来源清单。重新导入后生效，原件保留在原位置。</small>'''
    if hub:
        return body + hint
    body+=f'''<details><summary>打开或创建工作区</summary><form action="/workspace" method="post">{hidden}<input name="root" type="text" required placeholder="主目录绝对路径" aria-label="主目录"><input name="subject" type="text" placeholder="新学科名（已有工作区可留空）" aria-label="新学科名"><small>打开已有工作区的上次学科，或在新位置创建学科。原工作区不移动。</small><button>打开工作区</button></form></details></section>'''
    return body


def configure(raw,managed,op,get):
    if op=='/workspace':
        target=Path(get('root').strip())
        if not target.is_absolute():raise ValueError('请填写绝对路径')
        target=target.resolve()
        if target.is_relative_to(raw.resolve()):raise ValueError('请选择资料夹以外的位置')
        name=get('subject').strip()
        if name:check(name)
        elif not (target/'workspace.json').exists():raise ValueError('首次使用请填写学科名')
        run(target,'init')
        if name:run(target,'create',name)
        return run(target,'serve',name)['url']
    if not managed:raise ValueError('请先打开工作区')
    root=raw.parents[2];alias=get('alias').strip()
    if op=='/semester':
        term=get('semester').strip()
        if len(term)>32 or any(not c.isprintable() for c in term):
            raise ValueError('学期名称请使用不超过 32 个可打印字符')
        with writing(root):
            path=subject(root,raw.parent.name)/'subject.json'
            course_id(root,raw.parent.name)
            meta=load(path)
            if term:meta['semester']=term
            else:meta.pop('semester',None)
            write(path,meta)
        return '/overview'
    if op=='/link':
        src=Path(get('source').strip())
        if not src.is_absolute():raise ValueError('请填写完整资料夹路径')
        run(root,'link',raw.parent.name,src,alias)
    elif op=='/unlink':
        with writing(root):
            path=raw.parent/'sources.json';links=load(path);links.pop(check(alias));write(path,links)
    return '/import'
