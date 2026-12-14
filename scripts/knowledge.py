"""Evidence, editable Markdown and personal notes. No model calls."""
import hashlib, re, time, secrets, json
from pathlib import Path
from html import escape as e
from urllib.parse import urlencode
import records as db

KINDS=('原文','归纳','推导','示例','待核对')
CITE=re.compile(r'\[@([a-z][a-z0-9-]{0,31})\]')


def validate(t,sources,ids):
    refs=t.get('evidence',{})
    if not isinstance(refs,dict):raise ValueError('evidence 应为对象')
    keys=set(CITE.findall(t['body']))
    if '[@' in CITE.sub('',t['body']):raise ValueError('证据标识格式无效')
    if keys!=set(refs):raise ValueError('正文标注与证据编号不符 '+t['id'])
    for k,r in refs.items():
        if not isinstance(r,dict) or r.get('kind') not in KINDS:raise ValueError('证据类型无效 '+k)
        if not isinstance(r.get('refs'),list) or not r['refs']:raise ValueError('缺少依据 '+k)
        for v in r['refs']:
            if not isinstance(v,dict) or type(v.get('page')) is not int or not 1<=v['page']<=sources.get((v.get('source'),v.get('sha256')),0):raise ValueError('资料版本或定位无效 '+k)
        if r['kind']=='原文' and (not r.get('quote','').strip() or r['quote']+'[@'+k+']' not in t['body']):raise ValueError('引文须紧邻标注并逐字一致 '+k)
        if r['kind']=='推导' and not r.get('premise','').strip():raise ValueError('请说明推导前提 '+k)
    for key in ('chapter','summary'):
        if not isinstance(t.get(key,''),str):raise ValueError(key+' 应为文本')
    if not isinstance(t.get('links',{}),dict):raise ValueError('links 应为对象')
    for other,relation in t.get('links',{}).items():
        if other not in ids or other==t['id'] or not isinstance(relation,str) or not relation.strip():raise ValueError('知识关联无效 '+other)


def check_quotes(root,t,manifest):
    for key,r in t.get('evidence',{}).items():
        if r['kind']!='原文':continue
        if len(r['refs'])!=1:raise ValueError('一条引文对应一个位置')
        ref=r['refs'][0]
        record=next(m for m in manifest if m['source']==ref['source'] and m.get('sha256')==ref['sha256'])
        path=(root/record['folder']/'blocks.jsonl').resolve()
        if not path.is_relative_to(root.resolve()):raise ValueError('资料目录无效')
        with path.open(encoding='utf8') as f:
            row=next((x for x in map(json.loads,f) if x['number']==ref['page']),{})
        if r['quote'] not in row.get('text','') or (row.get('method')!='native' and not r.get('verified')):
            raise ValueError('引文与索引不一致或扫描页未复核，请对照原页或改为归纳 '+key)


def topicfile(root,t):
    path=root/'wiki'/'topics'/(t['id']+'.md')
    if not path.resolve().is_relative_to(root.resolve()):raise ValueError('知识页路径无效')
    return path


def document(t,body):
    refs=''.join(f"\n\n[@{k}] {v['kind']} · "+'、'.join(f"{r['source']} · {r['page']}" for r in v['refs']) for k,v in t.get('evidence',{}).items())
    return f"# {t['title']}\n\n{body}\n\n来源　{t['source']} · {t['pages']}{refs}\n\n[返回目录](../index.md)\n"


def read(root,t):
    path=topicfile(root,t)
    if not path.exists():return t['body'].strip()
    text=path.read_text('utf-8-sig').removeprefix('# '+t['title']+'\n\n')
    if text.rstrip().endswith('[返回目录](../index.md)'):text=text.rsplit('\n\n来源　',1)[0]
    return text.strip()


def digest(text):return hashlib.sha256(text.encode()).hexdigest()


def state(root,t):
    path=root/'notes'/(t['id']+'.json')
    return path,db.load(path) if path.exists() else dict(notes=[],locks=[])


def archive(root,t,text):
    db.save(root/'history'/t['id']/(str(time.time_ns())+'.md'),text)


def publish(root,t,old,check_only=False):
    path=topicfile(root,t)
    new=document(t,t['body'])
    if path.exists():
        current=read(root,old or t)
        if path.read_text('utf-8-sig')==new:return
        _,data=state(root,t)
        if not old or current!=old['body'].strip() or data['locks']:
            if not old or document(old,old['body'])!=new:
                db.save(root/'drafts'/('proposal-'+t['id']+'.md'),new)
                raise ValueError('手改或锁定内容已保留，建议稿见 drafts/proposal-'+t['id']+'.md')
            return
        if not check_only:archive(root,t,current)
    if not check_only:db.save(path,new)


def pending_notes(root):
    if not (root/'course.json').exists():return
    for t in db.load(root/'course.json')['topics']:
        _,data=state(root,t)
        for job in data.get('discussions',[]):
            if not job.get('answer'):yield t,job


def answer_note(root,token,text):
    with db.writing(root):
        for t,job in pending_notes(root):
            if job['id']!=token:continue
            path,data=state(root,t)
            current=next(j for j in data['discussions'] if j['id']==token)
            current['answer']=text
            db.write(path,data)
            return
        raise ValueError('批注任务已取消或已完成')


def discussion(data,target):
    html=''
    for j in reversed(data.get('discussions',[])):
        if j['target']!=target:continue
        label='Agent 回复' if target else '复习总结'
        body=e(j.get('answer') or '已排队，等待宿主 Agent 处理')
        waiting='' if j.get('answer') else ' data-waiting'
        question=e(j['items'][0]['note'] or '解释选文') if target else str(len(j['items']))+' 条批注'
        html+=f'<div class="note-answer" id="discussion-{j["id"]}"{waiting}><strong>{label}</strong><small>{question}</small>{body}</div>'
    return html


def mutate(root,get):
    with db.writing(root):
        t=next((x for x in db.load(root/'course.json')['topics'] if x['id']==get('topic')),None)
        if not t or not re.fullmatch('[a-z][a-z0-9-]{0,47}',t['id']):raise ValueError('知识点不存在')
        path,data=state(root,t)
        text=read(root,t)
        if get('revision')!=digest(text):raise ValueError('正文已经变化，返回保留草稿，再核对新版本。')
        op=get('op');quote=get('quote').strip();note=get('note').strip()
        if op in ('edit','restore'):
            value=get('body').strip().replace('\r\n','\n')
            if op=='restore':
                key=get('version')
                if not re.fullmatch('[0-9]{16,22}',key):raise ValueError('版本不存在')
                value=(root/'history'/t['id']/(key+'.md')).read_text('utf8')
            if not value or any(x not in value for x in data['locks']):raise ValueError('请保留锁定文字，或先解除锁定')
            if value!=text:
                archive(root,t,text)
                db.save(topicfile(root,t),document(t,value))
        elif op=='lock':
            if not quote or quote not in text:raise ValueError('请从 Markdown 正文选择要保护的原句')
            if quote not in data['locks']:data['locks'].append(quote)
        elif op=='unlock':data['locks'].remove(quote)
        elif op=='note':
            if not note and not quote:raise ValueError('请选择文字或填写笔记')
            data['notes'].append(dict(id=secrets.token_hex(8),created=time.time(),quote=quote,note=note,style=get('style'),revision=digest(text)))
        elif op in ('ask','summarize'):
            target=get('id') if op=='ask' else ''
            items=[dict(n) for n in data['notes'] if op=='summarize' or n['id']==target]
            if not items:raise ValueError('请先保存批注')
            if target:items[0]['note']=note
            jobs=data.setdefault('discussions',[])
            if not any(j['target']==target and j['items']==items and not j.get('answer') for j in jobs):
                jobs.append(dict(id=secrets.token_hex(16),target=target,items=items,revision=digest(text)))
        elif op=='remove':
            data['discussions']=[j for j in data.get('discussions',[]) if j['target']!=get('id') and (j.get('answer') or not any(i['id']==get('id') for i in j['items']))]
            data['notes']=[n for n in data['notes'] if n['id']!=get('id')]
        elif op=='update':
            for n in data['notes']:
                if n['id']==get('id'):n['note']=note
        else:raise ValueError('未知操作')
        db.write(path,data)
        return '/study?topic='+t['id']+'#'+('notes' if op not in ('edit','restore') else 'content')


def render(text,links):
    from paper import wiki_block
    try:import mistune
    except ImportError:
        plain=''.join(wiki_block(x) for x in text.split('\n\n'))
        return '<small>基础阅读模式 · <a href="/settings">启用 Markdown 排版</a></small>'+CITE.sub(lambda m:links.get(m[1],m[0]),plain)
    class Renderer(mistune.HTMLRenderer):
        def paragraph(self,text):
            lines=text.split('\n')
            if len(lines)>1 and all('=' in x and not re.search('[。！？；]',x) for x in lines):return '<div class="equations">'+text+'</div>'
            return '<p class="paragraph">'+text+'</p>'
        def image(self,text,url,title=None):return text
        def link(self,text,url,title=None):
            if re.fullmatch(r'(?:topics/)?[a-z][a-z0-9-]*\.md',url):return f'<a href="/study?topic={Path(url).stem}">{text}</a>'
            if url.startswith(('https://','http://','#')):return super().link(text,url,title)
            return text
    md=mistune.create_markdown(renderer=Renderer(escape=True),plugins=['table','math','strikethrough','task_lists','footnotes'])
    def math(renderer,value):
        try:
            from latex2mathml.converter import convert
            if len(value)>3000 or re.search(r'\\(href|url|style|class|html|includegraphics|color|unicode)|[<>]',value):raise ValueError
            return convert(value)
        except Exception:return '<code>'+e(value)+'</code>'
    md.renderer.register('inline_math',math)
    md.renderer.register('block_math',lambda r,v:'<div class="equations">'+math(r,v)+'</div>')
    html=md(re.sub(r'(?m)^\$\$([^\n]+)\$\$$',r'$$\n\1\n$$',text))
    return ''.join(CITE.sub(lambda m:links.get(m[1],m[0]),part) if not part.startswith('<') else part for part in re.split('(<[^>]*>)',html))


def tools(root,t,text,token):
    _,data=state(root,t)
    hidden=f'<input type="hidden" name="topic" value="{t["id"]}"><input type="hidden" name="revision" value="{digest(text)}"><input type="hidden" name="token" value="{token}">'
    form='<form action="/annotate" method="post">'+hidden
    out=f'''<details id="notes"><summary>我的笔记 · {len(data['notes'])}　划线与批注</summary>{form}
    <textarea name="quote" placeholder="选中正文后自动带入，也可以直接粘贴" aria-label="选中文字"></textarea>
    <textarea name="note" placeholder="写下你的理解" aria-label="笔记"></textarea>
    <select name="style" aria-label="标记方式"><option>高亮</option><option>下划线</option></select>
    <button name="op" value="note">保存标记</button><button class="secondary" name="op" value="lock">锁定选文</button></form>'''
    if data['notes']:
        out+=form+'<button class="ask-note" name="op" value="summarize">整理本页已保存的批注</button></form>'
    out+=discussion(data,'')
    for n in data['notes']:
        out+=form+f'<input type="hidden" name="id" value="{n["id"]}"><blockquote data-style="{e(n["style"])}">{e(n["quote"])}</blockquote><textarea aria-label="编辑笔记" name="note">{e(n["note"])}</textarea><button name="op" value="update">更新</button><button class="secondary" name="op" value="remove">移除标记</button><button class="ask-note" name="op" value="ask">询问 Agent</button>{discussion(data,n["id"])}</form>'
    for quote in data['locks']:
        out+=form+f'<input type="hidden" name="quote" value="{e(quote)}">{e(quote)}<button name="op" value="unlock">解除锁定</button></form>'
    out+=f'</details><details id="edit"><summary>Markdown 正文与历史版本</summary>{form}<textarea rows="12" name="body" aria-label="Markdown 正文">{e(text)}</textarea><button name="op" value="edit">保存正文</button></form>'
    proposal=root/'drafts'/('proposal-'+t['id']+'.md')
    if proposal.exists():out+='<details><summary>Agent 建议稿 · 未合并</summary><pre>'+e(proposal.read_text('utf8'))+'</pre></details>'
    for old in sorted((root/'history'/t['id']).glob('*.md'),reverse=True):
        if not re.fullmatch('[0-9]{16,22}',old.stem):continue
        date=time.strftime('%Y-%m-%d %H:%M:%S',time.localtime(int(old.stem)/1e9))
        out+=f'<details><summary>{date}　修改前</summary><pre>{e(old.read_text("utf8"))}</pre>{form}<input type="hidden" name="version" value="{old.stem}"><button name="op" value="restore">恢复此版正文</button></form></details>'
    return out+'</details>'


def wiki(root,book,t,manifest,order,latest,token,get):
    topics=book['topics'];idx=topics.index(t);lookup={x['id']:x for x in topics}
    def anchor(x,label=None):return f'<a href="/study?topic={x["id"]}" aria-current="{str(x==t).lower()}">{e(label or x["title"])}</a>'
    query=get('find').strip();view=get('view')
    out=f'''<div class="reading"><aside><form class="search"><input type="hidden" name="wiki" value="1"><input type="search" name="find" aria-label="搜索 Wiki" placeholder="搜索 Wiki" value="{e(query)}"><button>查找</button></form>'''
    last=None
    for x in topics:
        chapter=x.get('chapter') or book['title']
        if last!=chapter:out+=f'<small>{e(chapter)}</small>';last=chapter
        out+=anchor(x)
    out+='</aside><div class="prose"><nav class="topics">'
    for key,label in [('','章节阅读'),('graph','知识图谱'),('quick','考前速查')]:
        out+=f'<a aria-current="{str(key==view and not query).lower()}" href="/study?topic={t["id"]}&amp;view={key}">{label}</a>'
    out+=f'<a href="/journal?topic={t["id"]}">相关答疑</a></nav>'
    if query:
        hits=[]
        for x in topics:
            body=read(root,x);pos=body.lower().find(query.lower())
            if pos>=0 or query.lower() in x['title'].lower():
                hits.append('<article><div>'+anchor(x)+'<small>'+e(body[max(0,pos-28):max(0,pos)+90])+'</small></div></article>')
        return out+f'<h2>找到 {len(hits)} 个知识点</h2>'+''.join(hits),True
    if view=='quick':
        last=None
        out+='<h1>考前速查</h1>'
        for n,x in enumerate(topics):
            chapter=x.get('chapter') or book['title']
            if chapter!=last:
                if last is not None:out+='</div>'
                out+='<h2 class="unit">'+e(chapter)+'</h2><div class="recaps">';last=chapter
            text=read(root,x)
            card=x.get('card',{}) if text==x['body'].strip() else {}
            line=card.get('rule') or CITE.sub('',next((v for v in text.split('\n\n') if not v.startswith('#')),text)[:150])
            out+=f'<div class="recap"><small>{n+1:02d}　{anchor(x)}</small><strong>{e(line)}</strong>'
            if card:out+=f'<details><summary>{e(card["cue"])}</summary><p>{e(card["check"])}</p></details>'
            out+=f'<a href="/study?bank=ai&amp;scope={x["id"]}">练习 ↗</a></div>'
        return out+'</div>',True
    if view=='graph':
        local=get('range')=='local'
        out+='<h1>知识图谱</h1>'
        out+=f'<nav class="topics"><a aria-current="{str(not local).lower()}" href="/study?topic={t["id"]}&amp;view=graph">全课程</a><a aria-current="{str(local).lower()}" href="/study?topic={t["id"]}&amp;view=graph&amp;range=local">与本节有关</a></nav>'
        for path in book.get('paths',[]):
            if local and t['id'] not in path['nodes']:continue
            out+='<div class="pathway"><strong>'+e(path['title'])+'</strong><div class="flow">'
            for i,key in enumerate(path['nodes']):
                if i:out+='<small>'+e(path['steps'][i-1])+' →</small>'
                out+=anchor(lookup[key])
            out+='</div><p>'+e(path['example'])+'</p></div>'
        out+='<h2>知识点索引</h2>'
        for x in topics:
            edges=[(r,lookup[k]) for k,r in x.get('links',{}).items() if not local or x==t or k==t['id']]
            if edges:out+='<div class="maprow">'+anchor(x)+'<div>'+''.join('<div><small>'+e(r)+' → </small>'+anchor(y)+'</div>' for r,y in edges)+'</div></div>'
        return out,True
    text=read(root,t);personal=text!=t['body'].strip()
    marks={};evidence='';index={m['source']:i for i,m in enumerate(manifest)}
    for j,(key,row) in enumerate(t.get('evidence',{}).items(),1):
        label=('原稿依据' if personal else row['kind'])+f' {j}'
        marks[key]=f'<a class="cite" title="{label}" aria-label="{label}" href="#ref-{key}"><sup>{j}</sup></a>'
        evidence+=f'<div id="ref-{key}"><b>{label}</b> '+e(row.get('premise',''))
        for v in row['refs']:
            n=v['page'];unit='块' if v['source'].lower().endswith('.docx') else '页'
            evidence+=f'<small>{e(v["source"])}　<a href="/read/{index[v["source"]]}?n={n}">第 {n} {unit} ↗</a></small>'
        evidence+='</div>'
    out+=f'<h1>{e(t["title"])}</h1>'
    if personal:out+='<small>个人修订版 · 原稿依据仅供对照，修订内容未经复核。</small>'
    out+='<div id="content">'+render(text,marks)+'</div>'
    import workbench, figures
    if 'figures' in workbench.current(root):out+=figures.panel(root,t['id'])
    if personal and evidence:evidence='<small>下列出处对应发布稿，个人修改须重新核对。</small>'+evidence
    if not evidence:
        evidence='<small>资料整理 · 未逐句标注</small>'+e(t['source'])+'　'+'　'.join(f'<a href="/read/{index[t["source"]]}?n={n}">第 {n} 页 ↗</a>' for n in t['pages'])
    out+='<div class="refs">'+evidence+'</div>'+tools(root,t,text,token)
    out+='<nav class="neighbors">'+(anchor(topics[idx-1],'← 上一节') if idx else '')+(anchor(topics[idx+1],'下一节 →') if idx+1<len(topics) else '')+'</nav>'
    if order:
        first=next((k for k in order if k not in latest),order[0])
        out+=f'<div class="rule"><h2>关联练习 · {len(order)}</h2><a class="mini" href="/study?q={first}&amp;scope={t["id"]}">开始练习 →</a></div>'
    else:out+=f'<a href="/study?bank=ai&amp;scope={t["id"]}">暂未收录练习 · 请 Agent 出题</a>'
    return out,False
