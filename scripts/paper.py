from html import escape as e
from pathlib import Path

PATHS={
'book':'M12 6C8 3 5 3 2 4v15c4-1 7 0 10 2 3-2 6-3 10-2V4c-3-1-6-1-10 2v15',
'pages':'M6 3h9l4 4v14H6z M14 3v5h5M9 12h7m-7 4h5',
'spark':'M10 3q0 9 8 9-8 0-8 9 0-9-8-9 8 0 8-9ZM19 2v6m-3-3h6',
'arrow':'M4 12h16m-6-6 6 6-6 6',
'retry':'M3 11a9 9 0 1 1 2 7M3 4v7h7',
'history':'M3 12a9 9 0 1 0 9-9 9 9 0 0 0-9 9M12 7v5l4 2',
'check':'m4 12 5 5L20 6',
'list':'M4 6h1m4 0h11M4 12h1m4 0h11M4 18h1m4 0h11',
'upload':'M4 15v5h16v-5M12 16V3m-5 5 5-5 5 5',
'settings':'M3 7h4m4 0h10M3 17h10m4 0h4M7 5h4v4H7zM13 15h4v4h-4z',
}

def icon(key):
    return f'<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{PATHS[key]}"/></svg>'


def layout(body,settings=False,importing=False,studying=False,wiki=False,journal=False):
    active=5 if journal else 4 if wiki else 3 if settings else 2 if importing else 0 if studying else 1
    nav=[('/study','book','复习'),('/','pages','资料'),('/import','upload','导入'),('/settings','settings','设置'),('/study?wiki=1','list','Wiki'),('/journal','history','答疑')]
    links=''.join(f'<a href="{path}" aria-current="{str(i==active).lower()}">{icon(key)}{title}</a>' for i in (0,4,1,5,2,3) for path,key,title in [nav[i]])
    css=Path(__file__).with_name('paper.css').read_text('utf-8-sig')
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" type="image/png" href="/icon32.png"><title>SzLLM-Wiki · {nav[active][2]}</title><style>{css}</style></head><body><header><a href="/study" class="logo"><img src="/icon128.png" alt="" width="36" height="36" style="border-radius:50%">SzLLM-Wiki</a><nav>{links}</nav></header><main>{body}</main></body></html>'''


def source(q):
    return {'原题':'original','改编':'adapted'}.get(q['origin'],'ai')


def label(q):
    if source(q)=='adapted':return '改编题'
    return '资料原题' if source(q)=='original' else ('AI 生成 · 变式' if q['origin']=='改编' or q.get('parent') else 'AI 生成')


def badge(q):
    return f'<span class="origin" data-kind="{source(q)}">{label(q)}</span>'


def reason(p):
    if p['result']=='wrong':return '答错了'
    if p['result']=='review':return '待讲评'
    if p['assisted']:return '用过提示'
    if p['confidence']!='sure':return '没把握'
    return '独立答对'



def dashboard(book,bank,latest,groups,history,focus=None,verification="",root=None):
    import adaptive,workbench
    enabled=workbench.current(root)
    if 'verify' not in enabled:verification=''
    due=groups['retry']
    ranked=adaptive.recommend(bank,history,bank,focus=focus)
    total=len(bank);done=len(latest);nextkey=next(iter(ranked or bank),None)
    action='继续练习' if done else '开始练习'
    link=f'/study?q={nextkey}'
    reason_text=''
    if not total:action='准备练习';link='/study?bank=ai'
    elif not ranked:
        action='自由练习'
        link+='&amp;mode=free'
        reason_text='暂无新题'
    elif nextkey in due:
        reason_text='上次'+adaptive.outcome(latest[nextkey]['payload'])+'，这次试着独立完成。'
    elif focus and bank[nextkey][0]['id'] in focus:
        action='独立试做'
        reason_text=f'复盘时留下了一个疑问，试试「{bank[nextkey][0]["title"]}」的新题。'
    elif done:
        reason_text=f'接下来练「{bank[nextkey][0]["title"]}」的新题。'
    advice=f'<small class="review-plan">{e(reason_text)}</small>' if reason_text else ''
    fixed=len(groups['fixed'])
    independent=len(groups['independent'])
    waiting=len(groups['pending'])
    mistakes=len(groups['wrong'])
    from desk_art import landscape
    html=f"""<div class="deskhead"><div class="desk-copy"><small><a href="/subject">学科主页</a>　/　复习工作台</small><h1>{e(book['title'])}</h1>
    <div class="actions"><a class="pill" href="{link}">{action}{icon('arrow')}</a><a class="pill secondary" href="/study?wiki=1">{icon('book')}读 Wiki</a></div>{advice}</div>
    {landscape(done,total)}
    <div class="progressbox" {"" if "progress" in enabled else "hidden"}><div>已练习 <b>{done} / {total}</b></div><small>独立答对 {independent} 题　·　已订正 {fixed} 题<br><a href="/study?mode=review&amp;tab=pending">待讲评 {waiting} 题</a>　·　<a href="/study?mode=review&amp;tab=wrong">已评错题 {mistakes} 题</a>　·　待重练 {len(due)} 题</small></div></div>
    <div class="layout-link"><a href="/settings#workbench">{workbench.PRESETS[workbench.config(root)[0]]} · 调整工作台</a></div>{verification}{workbench.render_cards(root,enabled)}"""
    directory=f'''<div class="course-index"><div class="rule"><h2>知识目录</h2><span><a href="/journal?profile=1">学习档案</a>　<a href="/study?history=1">{icon('history')} 作答记录</a></span></div>'''
    chapters=list(dict.fromkeys(t['chapter'] for t in book['topics'] if t.get('chapter')))
    directory+='''<div class="index-tools" hidden>
        <div class="index-query"><label><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg>
        <input type="search" aria-label="搜索知识点或章节" placeholder="搜索知识点或章节"></label>'''
    if chapters:
        directory+='<select aria-label="按章节筛选"><option value="">全部章节</option>'+''.join(f'<option>{e(c)}</option>' for c in chapters)+'</select>'
    directory+='</div><div class="index-filters" role="group" aria-label="练习状态">'
    for key,title in [('all','全部'),('new','未练习'),('started','练习中'),('done','已练完')]:
        directory+=f'<button type="button" data-filter="{key}" aria-pressed="{str(key=="all").lower()}">{title}</button>'
    directory+='''<output aria-live="polite"></output></div></div>
        <div class="index-empty" hidden>没有匹配的知识点。<button type="button">清除筛选</button></div>'''
    groups={}
    for k,(topic,_) in bank.items():
        groups.setdefault(topic['id'],[]).append(k)
    for i,t in enumerate(book['topics'],1):
        keys=groups.get(t['id'],[])
        count=sum(k in latest for k in keys)
        status='read' if not keys else 'new' if not count else 'done' if count==len(keys) else 'started'
        attrs=f'id="unit-{i}" data-progress="{status}" data-chapter="{e(t.get("chapter",""))}"'
        if not keys:
            directory+=f'<article class="chapter" {attrs}><i>{i:02d}</i><div><a href="/study?topic={t["id"]}">{e(t["title"])}</a></div><a class="mini" href="/study?topic={t["id"]}">阅读</a></article>'
            continue
        first=next((k for k in ranked if k in keys),keys[0])
        directory+=f'<article class="chapter" {attrs}><i>{i:02d}</i><div><a href="/study?topic={t["id"]}">{e(t["title"])}</a><small>已练 {count} / {len(keys)} 题</small></div><a class="mini" href="/study?q={first}&amp;scope={t["id"]}">练习 {icon("arrow")}</a></article>'
    directory+='</div>'
    side='<aside><h2>专项练习</h2>'
    for kind,key,title in [('original','pages','资料原题'),('adapted','book','改编题'),('ai','spark','AI 生成'),('review','retry','待重练')]:
        count=len(due) if kind=='review' else sum(source(q)==kind for _,q in bank.values())
        param='mode' if kind=='review' else 'bank'
        hint=f' aria-label="待重练，再练一次 · {count} 题"' if kind=="review" else ""
        side+=f'<a class="route" data-kind="{kind}"{hint} href="/study?{param}={kind}">{icon(key)}{title}<small>{count} 题</small>{icon("arrow")}</a>'
    pending=sum('pending' in r for index in book.get('papers',{}).values() for r in index['entries'])
    side+=f'<a class="route" href="/study?papers=all">{icon("list")}试卷与附题<small>待核对 {pending}</small>{icon("arrow")}</a>'
    blocks={'directory':directory,'practice':side+'</aside>'}
    visible=[k for k in enabled if k in blocks]
    layout=' single' if len(visible)<2 else ' reversed' if visible[0]=='practice' else ''
    return html+f'<div class="deskgrid{layout}">'+''.join(blocks[k] for k in visible)+'</div>'


def wiki_block(text):
    if text.startswith('### '):
        return '<h3>'+e(text[4:])+'</h3>'
    if text.startswith('## '):
        return '<h2>'+e(text[3:])+'</h2>'
    if text.startswith('```') and text.endswith('```'):
        return '<pre>'+e(text.partition('\n')[2][:-3].rstrip())+'</pre>'
    if text.startswith(('> ', '- ', '* ', '|', '# ')):
        return '<p>'+e(text)+'</p>'
    lines=text.splitlines()
    explicit=text.startswith('$$') and text.endswith('$$') and len(text)>4
    # Older Wiki pages use consecutive equality lines without delimiters.
    if explicit or (len(lines)>1 and all('=' in line and not any(c in line for c in '。！？；') for line in lines)):
        value=text[2:-2].strip() if explicit else text
        return '<div class="equations">'+e(value)+'</div>'
    return '<p class="paragraph">'+e(text)+'</p>'

