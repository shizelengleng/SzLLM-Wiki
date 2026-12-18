"""Declarative course layouts. A module is data, never executable code."""
from html import escape as e
import re
import records

NAMES={'directory':'知识目录','practice':'专项练习','verify':'值得再练','progress':'练习进度','capture':'贴图答疑','slot1':'随页练习一','figures':'分步图解','terms':'名词预览','slot2':'随页练习二'}
PRESETS={'daily':'日常学习','focus':'沉浸阅读','exam':'考前复习'}
DEFAULTS={'daily':list(NAMES)[:-1],'focus':['directory','capture','figures','terms'],'exam':['practice','directory','verify','progress','capture','figures','terms','slot1','slot2']}
ROUTES={'wiki':'/study?wiki=1','journal':'/journal','history':'/study?history=1','review':'/study?mode=review','papers':'/study?papers=all','sources':'/'}


def config(root, filename='workbench.json'):
    if root is None:return 'daily',{},''
    path=root/filename
    if not path.exists():return 'daily',{},''
    try:
        data=records.load(path)
        active=data['active'];layouts=data['layouts']
        if active not in PRESETS or not isinstance(layouts,dict):raise ValueError
        for name,keys in layouts.items():
            if name not in PRESETS or not isinstance(keys,list) or not all(isinstance(k,str) for k in keys) or len(set(keys))!=len(keys):raise ValueError
        return active,layouts,''
    except (KeyError,TypeError,ValueError,OSError):
        return 'daily',{},'布局文件无法读取，暂用日常学习。请检查 workbench.json，或重置布局。'


def current(root):
    active,layouts,_=config(root)
    return layouts.get(active,DEFAULTS[active])


def cards(root):
    valid={};errors=[]
    if root is None:return valid,errors
    for path in sorted((root/'modules').glob('*.json')):
        try:
            if not re.fullmatch('[a-z][a-z0-9-]{0,39}',path.stem) or path.stat().st_size>32000:raise ValueError
            item=records.load(path)
            if not isinstance(item,dict) or not isinstance(item.get('title'),str) or not 1<=len(item['title'].strip())<=48:raise ValueError
            if not isinstance(item.get('text'),str) or len(item['text'])>2000:raise ValueError
            if item.get('route','wiki') not in ROUTES:raise ValueError
            valid['card-'+path.stem]=item
        except (ValueError,TypeError,OSError):errors.append(path.name)
    return valid,errors


def panel(root,token,managed):
    active,layouts,warning=config(root)
    enabled=layouts.get(active,DEFAULTS[active])
    custom,errors=cards(root)
    names=NAMES|{k:v['title'] for k,v in custom.items()}
    hidden=f'<input type="hidden" name="token" value="{token}"><input type="hidden" name="active" value="{active}">'
    out='<section id="workbench"><small>SzLLM-Wiki 1.1 RC</small><h2>我的工作台</h2><p>切换布局立即生效。勾选组件后请先保存，再切换。隐藏组件会保留学习记录。</p>'
    if warning:out+=f'<p>{e(warning)}</p>'
    if errors:out+='<small>未加载的卡片：'+e('、'.join(errors))+'</small>'
    out+=f'<form method="post" action="/layout">{hidden}<div class="layout-tabs">'
    for key,title in PRESETS.items():
        out+=f'<button class="{"" if key==active else "secondary"}" aria-pressed="{str(active==key).lower()}" name="op" value="{key}">{title}</button>'
    out+='</div>'
    groups=[('首页',('directory','practice','verify','progress')),
            ('阅读与答疑',('capture','figures','terms','slot1','slot2')),
            ('自定义卡片',tuple(custom))]
    for caption,keys in groups:
        if not keys:continue
        out+=f'<fieldset class="module-group"><legend>{caption}</legend><div class="module-list">'
        for key in keys:
            checked='checked' if key in enabled else ''
            out+=f'<label><input type="checkbox" name="module" value="{key}" {checked}>{e(names[key])}</label>'
        out+='</div></fieldset>'
    out+='<label>首页顺序 <select name="first">'
    for key in ('directory','practice'):
        selected='selected' if next((x for x in enabled if x in ('directory','practice')),'directory')==key else ''
        out+=f'<option value="{key}" {selected}>{NAMES[key]}在前</option>'
    out+='</select></label><div class="layout-tabs"><button name="op" value="save">保存布局</button><button class="secondary" name="op" value="reset">重置当前布局</button>'
    if (root/'workbench.previous.json').is_file():
        out+='<button class="secondary" name="op" value="undo">撤销上次布局修改</button>'
    if managed:out+='<button class="secondary" name="op" value="default">保存并用作新学科默认</button>'
    return out+'</div></form><a href="/study">回到复习首页 →</a></section>'


def update(root,fields,workspace=None):
    op=fields.get('op',[''])[0]
    with records.writing(root):
        active,layouts,warning=config(root)
        before=dict(active=active,layouts=layouts.copy())
        backup=root/'workbench.previous.json'
        if warning and op not in ('reset','undo'):raise ValueError(warning)
        if fields.get('active')!=[active]:raise ValueError('布局已切换，请刷新设置')
        if op=='undo':
            if not backup.is_file():raise ValueError('没有可恢复的布局')
            active,layouts,error=config(root,backup.name)
            if error:raise ValueError('上次布局无法读取，当前布局未改动')
            if warning:records.save(root/'workbench.invalid.txt',(root/'workbench.json').read_text('utf8',errors='replace'))
        elif op in PRESETS:active=op
        elif op=='reset':
            if warning:records.save(root/'workbench.invalid.txt',(root/'workbench.json').read_text('utf8',errors='replace'))
            layouts.pop(active,None)
        elif op in ('save','default'):
            if op=='default' and workspace is None:raise ValueError('请先创建多学科工作区')
            allowed=set(NAMES)|set(cards(root)[0])
            selected=fields.get('module',[])
            if not set(selected)<=allowed:raise ValueError('组件列表已变化，请刷新设置')
            first=fields.get('first',['directory'])[0]
            if first not in ('directory','practice'):raise ValueError('未知布局顺序')
            layouts[active]=sorted(dict.fromkeys(selected),key=lambda k:k!=first)
        else:raise ValueError('未知布局操作')
        after=dict(active=active,layouts=layouts)
        if op!='undo' and not warning and before!=after:records.write(backup,before)
        records.write(root/'workbench.json',after)
        if op=='undo':backup.unlink()
        if op=='default':
            shared={k:[m for m in v if m in NAMES] for k,v in layouts.items()}
            records.write(workspace/'workbench.default.json',dict(active=active,layouts=shared))


def render_cards(root,enabled):
    custom,_=cards(root)
    out=''
    for key in enabled:
        if key not in custom:continue
        item=custom[key]
        out+=f'<article><h2>{e(item["title"])}</h2><p>{e(item["text"])}</p><a href="{ROUTES[item.get("route","wiki")]}">打开 →</a></article>'
    return '<div class="personal-cards">'+out+'</div>' if out else ''
