"""Local-only appearance preferences and data-driven home pages."""
from html import escape as esc
from pathlib import Path
from urllib.parse import urlencode
import math
import records
import views

ASSETS = Path(__file__).resolve().parents[1] / 'web' / 'themes'
NAMES = dict(classic='原典', cosmos='星夜', traverse='山行', edition='出版', tides='山海')
OPTIONS = {
    'home': ('总主页', NAMES),
    'subject': ('学科主页', NAMES),
    'reader': ('Wiki 纸张', dict(classic='原典', ivory='象牙纸', mist='青雾', night='夜读')),
    'size': ('正文字号', dict(auto='跟随原版', **{str(n):f'{n} px' for n in (16,18,20,22)})),
    'startup': ('启动页面', dict(study='复习工作台',home='总主页',subject='学科主页')),
    'motion': ('场景动效', dict(auto='跟随系统', off='静止'))
}
DEFAULT = {k:next(iter(v)) for k,(_,v) in OPTIONS.items()}


def paths(server):
    root = server.manifest.parent
    shared = server.raw.parents[2]/'settings' if server.workspace else root
    return shared/'appearance.json', root/'subject-appearance.json'


def read(path, keys):
    try:
        data = records.load(path)
        if isinstance(data,dict) and data.get('version') == 1:
            return {k:data[k] for k in keys if isinstance(data.get(k),str) and data[k] in OPTIONS[k][1]}
    except (ValueError,OSError):
        pass
    return {}


def startup(root):
    import workspace
    preferred=read(root/'settings'/'appearance.json',['startup']).get('startup')
    return preferred or ('home' if (root/'subjects').is_dir() and len(workspace.names(root))>1 else 'study')


def settings(server):
    shared,local = paths(server)
    return DEFAULT | read(shared,DEFAULT), read(local,['subject','reader'])


def saved_path(server):
    return paths(server)[0].with_name('appearance-presets.json')


def presets_for(server):
    path=saved_path(server)
    if not path.exists():
        return {}
    data=records.load(path)
    if not isinstance(data,dict) or not all(
        isinstance(name,str) and isinstance(values,dict) and
        all(isinstance(values.get(k),str) and values[k] in OPTIONS[k][1] for k in DEFAULT)
        for name,values in data.items()
    ):
        raise ValueError('个人预设文件格式异常，请检查 appearance-presets.json')
    return {name:{k:values[k] for k in DEFAULT} for name,values in data.items()}


def rename_preset(server,old,new):
    new=new.strip()
    if not 1<=len(new)<=40:
        raise ValueError('请输入 1 至 40 个字符的预设名')
    path=saved_path(server)
    with records.writing(path.parent):
        saved=presets_for(server)
        if old not in saved:
            raise ValueError('找不到原预设，请刷新页面后再试。')
        if new in saved:
            raise ValueError('已有同名预设，请换一个名称。')
        records.write(path,{new if key==old else key:value for key,value in saved.items()})


def save(server,get):
    shared,local = paths(server)
    course = get('scope')=='local'
    keys = ['subject','reader'] if course else DEFAULT
    data = {'version':1}
    if get('op')!='reset':
        for k in keys:
            value = get(k)
            if course and value=='inherit':
                continue
            if value not in OPTIONS[k][1]:
                raise ValueError('请选择有效的外观设置')
            data[k] = value
    if not course and get('op')=='store':
        name=(get('name') or '').strip()
        if not 1<=len(name)<=40:
            raise ValueError('请输入 1 至 40 个字符的预设名')
        with records.writing(shared.parent):
            presets=presets_for(server)
            if name in presets:
                raise ValueError('已有同名预设，请换一个名称')
            presets[name]={k:data[k] for k in DEFAULT}
            records.write(saved_path(server),presets)
        return
    records.write(local if course else shared,data)


def panel(server):
    shared,local = settings(server)
    try:
        saved=presets_for(server)
        choices=''.join(f'<option>{esc(name)}</option>' for name in saved)
        picker=f'<select id="saved" aria-label="载入个人预设"><option value="">载入个人预设</option>{choices}</select>'
    except (ValueError,OSError):
        saved={}
        picker='<small>无法读取 appearance-presets.json，原文件会保留。</small>'
    import json
    tools=f"""<details class="presets"><summary>我的预设 · {len(saved)}</summary>
    <div class="tools" data-saved="{esc(json.dumps(saved,ensure_ascii=False))}">{picker}
    <input name="name" maxlength="40" placeholder="新预设名称" aria-label="新预设名称">
    <button name="op" value="store">另存预设</button>
    <button type="button" id="renameTheme" hidden>重命名所选预设</button>
    <button type="button" id="exportTheme">导出当前选项</button>
    <button type="button" id="importTheme">导入 JSON</button>
    <input hidden type="file" id="themeFile" accept=".json,application/json"></div>
    <small role="status">载入和导入只填写上方选项，点击「保存并查看」后生效。</small></details>"""
    def form(scope, values, keys):
        fields=''
        for key in keys:
            label,choices=OPTIONS[key]
            if scope=='local':
                choices={'inherit':'跟随工作区'} | choices
            options=''.join(f'<option value="{k}" {"selected" if values.get(key,"inherit")==k else ""}>{v}</option>' for k,v in choices.items())
            fields+=f'<label>{label}<select name="{key}">{options}</select></label>'
        return f"""<form method="post" action="/appearance">
        <input type="hidden" name="token" value="{server.formkey}"><input type="hidden" name="scope" value="{scope}">
        <div class="choices">{fields}</div><div class="studio-actions"><button>保存并查看</button><button name="op" value="reset">恢复默认</button></div>{tools if scope=='shared' else ''}</form>"""
    presets=''.join(f'<button type="button" data-preset="{key}"><span class="sample {key}"></span>{label}</button>' for key,label in NAMES.items())
    return f"""<section id="appearance">
    <div class="studio-heading"><h2>外观与阅读</h2><small>工作区设置　 /　 实时试样</small></div>
    <div class="studio-stage" hidden>
      <div class="studio-cover"><div class="studio-print"></div>
        <div class="studio-title"><small></small><strong></strong></div>
      </div>
      <div class="studio-page"><small>Wiki　 /　 阅读样张</small><strong>月色与松林</strong>
        <p>山间的月亮升起来了。松针的影子落在书页上，风一吹，细细的笔画便跟着动起来。</p>
        <div class="studio-folio"></div>
      </div>
    </div>
    <div class="studio-target" hidden><span>主题应用到</span><button type="button" data-target="both">两个主页</button><button type="button" data-target="home">总主页</button><button type="button" data-target="subject">学科主页</button></div>
    <div class="swatches">{presets}</div>{form('shared',shared,DEFAULT)}
    <details {'open' if local else ''}><summary>本学科优先设置 · {esc(server.raw.parent.name)}</summary>
    {form('local',local,['subject','reader'])}</details>
    <a href="/home">总主页 ↗</a>　<a href="/subject">学科主页 ↗</a></section>"""


def course(server):
    path=server.manifest.parent/'course.json'
    fallback=server.raw.parent.name
    if not path.exists():
        return fallback,{},''
    try:
        book=records.load(path)
        title=book['title']
        if not isinstance(title,str) or not isinstance(book['topics'],list):
            raise ValueError
        chapters={}
        for topic in book['topics']:
            chapter=topic.get('chapter') or title
            if not all(isinstance(v,str) and v.strip() for v in (chapter,topic['id'],topic['title'])):
                raise ValueError
            chapters.setdefault(chapter,[]).append(topic)
        return title,chapters,''
    except (ValueError,OSError,AttributeError,TypeError,KeyError):
        return fallback,{},'课程目录暂时无法读取，请检查 course.json。'


def chart(theme,chapters,chapter,start,idx):
    visible=list(chapters)[start:start+9]
    owners={t['id']:name for name,topics in chapters.items() for t in topics}
    related=set()
    for name,topics in chapters.items():
        for t in topics:
            links=t.get('links',{})
            if not isinstance(links,dict):
                continue
            for key in links:
                target=owners.get(key)
                if target and target!=name and chapter in (name,target):
                    related.add(target if name==chapter else name)
    points=[]
    nodes=[]
    for j,name in enumerate(visible):
        i=start+j
        angle=math.tau*j/len(visible)-math.pi/2
        if theme=='traverse':
            x=16+34*(j%3 if j//3%2==0 else 2-j%3)
            y=82-33*(j//3)-6*math.sin(j*1.4)
        else:
            radius=0 if len(visible)==1 else 39
            x,y=50+radius*math.cos(angle),50+radius*math.sin(angle)
        points.append((x,y))
        sign='✦ ' if name in related else ''
        nodes.append(f'<a class="star" style="--cx:{x:.2f}%;--cy:{y:.2f}%;--height:{min(88,38+len(chapters[name])*6)}%" title="{esc(name)}" aria-current="{str(i==idx).lower()}" href="/subject?chapter={i+1}"><b>{i+1:02}</b><span>{sign}{esc(name)}</span></a>')
    art=''
    if theme=='traverse':
        path='M%.2f %.2f'%points[0]
        for (u,v),(x,y) in zip(points,points[1:]):
            path+=f' C{u+9:.2f} {v-12:.2f} {x-9:.2f} {y+12:.2f} {x:.2f} {y:.2f}'
        art=f'<path d="{path}" stroke-width="1.2" stroke-dasharray="1 1"/>'
    if theme=='tides':
        art=''.join(f'<circle cx="50" cy="50" r="{r}"/>' for r in (9,17,25,33,39))
        art+=''.join(f'<path d="M50 50 L{x:.2f} {y:.2f}"/>' for x,y in points)
    svg=f'<svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none" fill="none" stroke="currentColor" stroke-width=".25">{art}</svg>' if art else ''
    return svg+''.join(nodes),len(related)


def visit(server,topic):
    import time
    if not getattr(server,'course_id',None) or not isinstance(topic,str):
        raise ValueError('无效的学科或词条')
    with server.guard:
        if not any(t['id']==topic for group in course(server)[1].values() for t in group):
            raise ValueError('词条不存在')
        records.write(server.manifest.parent/'last-reading.json',dict(topic=topic,at=time.time_ns()))
    return dict(ok=True)


def save_overview(server,theme):
    if theme not in NAMES and theme!='inherit':
        raise ValueError('未知总览主题')
    folder=paths(server)[0].parent
    with records.writing(folder):
        records.write(folder/'overview.json',dict(version=1,home=theme))


def shelf(server):
    from types import SimpleNamespace
    import workspace
    root=server.raw.parents[2]
    rows=[]
    terms=set()
    recent=[]
    total=0
    for name in workspace.names(root):
        folder=workspace.subject(root,name)
        out=folder/'converted'
        base='/s/'+workspace.course_id(root,name)
        term=records.load(folder/'subject.json').get('semester')
        term=term.strip() if isinstance(term,str) else ''
        terms.add(term)
        title,groups,error=course(SimpleNamespace(raw=folder/'raw',manifest=out/'manifest.json'))
        try:
            last=records.load(out/'last-reading.json')
        except (OSError,ValueError):
            last=None
        links=[]
        for chapter,topics in groups.items():
            for t in topics:
                href=base+'/study?'+urlencode(dict(topic=t['id']))
                label=esc(t['title'])
                links.append(f'<a href="{href}"><span>{label}</span><small>{esc(chapter)}</small></a>')
                if isinstance(last,dict) and last.get('topic')==t['id'] and type(last.get('at')) is int:
                    recent.append((last['at'],term,f'<a href="{href}"><small>{esc(name)}</small>{label} →</a>'))
        total+=len(links)
        info='目录待检查' if error else f'{len(groups)} 章 · {len(links)} 词条' if links else '待导入'
        rows.append(f'<div data-term="{esc(term)}" data-name="{esc(name)} {esc(title)}"><a href="{base}/subject"><strong>{esc(name)}</strong><small>{esc(term)}　{info} ↗</small></a><div hidden>{"".join(links)}</div></div>')
    options=''.join(f'<option value="{esc(t)}">{esc(t or "未分组")}</option>' for t in sorted(terms))
    select=f'<select aria-label="学期"><option>全部学期</option>{options}</select>' if terms- {''} else ''
    resume=''.join(f'<div data-resume="{esc(t)}" hidden>{link}</div>' for _,t,link in sorted(recent,reverse=True))
    follow=settings(server)[0]['home']
    choice=read(paths(server)[0].with_name('overview.json'),['home']).get('home','inherit')
    theme=follow if choice=='inherit' else choice
    styles=''.join(f'<button type="button" data-skin="{key}" aria-pressed="{str(key==choice).lower()}">{name}</button>'
                   for key,name in dict(inherit='跟随主页',**NAMES).items())
    body=f'''<div class="shelf" data-look="{theme}" data-follow="{follow}">
    <div class="index-title"><h1>学科总览</h1><a href="/subjects">管理学科 ↗</a></div>
    <div class="looks" role="group" aria-label="总览主题" data-key="{server.formkey}">{styles}<span role="alert"></span></div>
    <div class="find"><svg width="20" height="20" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="2" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="M15 15l6 6"/></svg><input type="search" aria-label="跨学科搜索" placeholder="搜索学科、章节或词条">{select}</div>
    <div class="index-columns"><div class="volumes"><h2>{len(rows)} 门学科　·　{total} 词条</h2>{''.join(rows)}<div role="status"></div></div>
    <div class="reading-list"><h2>继续阅读</h2>{resume}</div></div></div>'''
    return views.layout(body).replace('aria-current="true"','aria-current="false"',1).replace('</title>',' · 学科总览</title>',1)


def page(server,subject,params):
    shared,local=settings(server)
    theme=(shared|local)['subject' if subject else 'home']
    if theme!='classic' and not (ASSETS/(theme+'.webp')).is_file():
        theme='classic'
    overview=not subject and getattr(server,'course_id',None)
    title,chapters,error=('',{},'') if overview else course(server)
    title=esc(title)
    count=sum(map(len,chapters.values()))
    if not subject:
        switch=''
        if server.workspace and not overview:
            from workspace import names
            choices=''.join(f'<option>{esc(n)}</option>' for n in names(server.raw.parents[2]) if n!=server.raw.parent.name)
            if choices:
                switch=f'<form method="post" action="/switch"><input type="hidden" name="token" value="{server.formkey}"><input type="hidden" name="from_home" value="1"><select name="subject" aria-label="其他学科">{choices}</select><button>切换学科</button></form>'
            switch+='<a href="/subjects">管理学科 ↗</a>'
        body=f'<div class="intro"><small>个人文库　 /　{count} 词条</small><h1><i>Sz</i>LLM-Wiki</h1><a class="open" href="/subject">{title}　→</a>{switch}</div>'
        if overview:
            body=f'<div class="intro"><small>个人文库</small><h1><i>Sz</i>LLM-Wiki</h1><a class="open" href="/subject">{esc(server.raw.parent.name)}　→</a></div>'
        if theme=='cosmos':
            body+='<div class="planet"><canvas tabindex="0" aria-label="拖动行星或使用左右方向键旋转"></canvas></div><button class="ark" aria-label="曲率飞船 · 重播航行"><img src="/themes/ark.svg" alt=""></button>'
    elif chapters:
        try:
            idx=max(0,min(int(params.get('chapter',['1'])[0])-1,len(chapters)-1))
        except ValueError:
            idx=0
        start=idx//9*9
        chapter=list(chapters)[idx]
        topics=chapters[chapter]
        def link(n,text):
            return f'<a href="/subject?chapter={n+1}">{text}</a>'
        pager=(link(start-1,'← 前一组') if start else '')+f'　{start+1} – {min(start+9,len(chapters))} / {len(chapters)}　'+(link(start+9,'后一组 →') if start+9<len(chapters) else '')
        nodes,relations=chart(theme,chapters,chapter,start,idx)
        if relations:
            pager+=f' · ✦ 跨章引用 {relations} 章'
        items=''.join('<a href="/study?'+urlencode(dict(topic=t['id']))+'">'+esc(t['title'])+'</a>' for t in topics)
        url='/study?'+urlencode(dict(topic=topics[0]['id'],view='chapter'))
        body=f"""<div class="intro"><small><a href="/home">← 总主页</a>　 /　{count} 词条</small><h1>{title}</h1>
        <h2>{idx+1:02}　{esc(chapter)}</h2><a class="open" href="{esc(url)}">阅读本章　→</a>
        <details><summary>本章 {len(topics)} 个词条</summary>{items}</details><a href="/study">进入复习 ↗</a></div>
        <div><div class="chart">{nodes}</div><div class="pager">{pager}</div></div>"""
    else:
        body=f'<div class="intro"><a href="/home">← 总主页</a><h1>{title}</h1><p>{error or "暂无词条。导入资料后，请让宿主 Agent 构建 Wiki。"}</p><a href="/import">导入资料 →</a>　<a href="/">资料库</a></div>'
    if theme!='classic':
        body+='<button class="pause" type="button">暂停动效</button>'
    kind='subject' if subject else 'home'
    return views.layout(f'<div class="scene {kind} {theme}">{body}<a class="tune" href="/settings#appearance">外观 ↗</a></div>').replace('aria-current="true"','aria-current="false"',1)


def decorate(server,body):
    shared,local=settings(server)
    prefs=shared|local
    attrs=' '.join(f'data-{key}="{prefs[key]}"' for key in ('motion','reader','size'))
    if not (ASSETS/'theme.css').is_file():
        return body
    css=(ASSETS/'theme.css').read_text('utf-8-sig')
    if '<section id="appearance">' in body:
        css+=(ASSETS/'studio.css').read_text('utf-8-sig')
    if '<div class="deskhead">' in body:
        attrs+=f' data-desk="{prefs["subject"]}"'
        css+=(ASSETS/'workbench.css').read_text('utf-8-sig')
    return (body.replace('</head>',f'<style>{css}</style><script defer src="/themes/ui.js"></script></head>',1)
            .replace('<html lang="zh-CN">',f'<html lang="zh-CN" {attrs}>',1)
            .replace('href="/study" class="logo"','href="/home" class="logo"',1))

