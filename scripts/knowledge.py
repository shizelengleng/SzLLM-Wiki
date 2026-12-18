"""Evidence, editable Markdown and personal notes. No model calls."""
import hashlib, re, time, secrets, json
from pathlib import Path
from html import escape as e, unescape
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
    if 'preview' in t:
        card=t['preview']
        if not isinstance(card,dict) or any(not isinstance(card.get(k),str) or not card[k].strip()
                                            for k in ('definition','condition','example')):
            raise ValueError('术语卡缺少定义、条件或示例 '+t['id'])
        names=card.get('aliases',[])
        if not isinstance(names,list) or any(not isinstance(w,str) or w.strip()!=w or not 2<=len(w)<=40 for w in names):
            raise ValueError('术语别名无效 '+t['id'])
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


def loop_colors(html):
    """Keep loop variables and their trace columns visually linked."""
    def paint(match):
        start,code,end=match.groups()
        if not re.search(r'\bfor\s*\(int\s+i\b',code):
            return match[0]
        def token(m):
            word=m[0]
            if word not in ('i','j','count','for','int'):
                return word
            kind='keyword' if word in ('for','int') else word
            return f'<span class="loop-{kind}">{word}</span>'
        code=re.sub(r"""//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b(?:i|j|count|for|int)\b""",token,code,flags=re.S)
        return start+code+end
    html=re.sub(r'(<pre><code class="language-c">)([^<]*)(</code></pre>)',paint,html)
    return re.sub(r'<table>(?=\s*<thead>\s*<tr>\s*<th>外层 i</th>\s*<th>内层 j 的取值</th>\s*<th>本轮次数</th>\s*<th>累计次数</th>)',
                  '<table class="loop-trace">',html)


def outline(html):
    entries = []
    counts = {}
    def section(match):
        level, content = match.groups()
        title = unescape(re.sub('<[^>]+>', '', content)).strip()
        if not title:
            return match[0]
        slug = re.sub(r'[^\w]+', '-', title).strip('-') or 'section'
        key = 'sec-' + slug
        counts[key] = counts.get(key, 0) + 1
        anchor = key if counts[key] == 1 else f'{key}--{counts[key]}'
        entries.append(f'<a class="toc-level-{level}" href="#{anchor}">{e(title)}</a>')
        return f'<h{level} id="{anchor}" tabindex="-1">{content}</h{level}>'
    body = re.sub(r'<h([23])>(.*?)</h\1>', section, html, flags=re.S)
    toc = ''
    if len(entries) >= 2:
        toc = (f'<details class="lesson-toc"><summary>本页目录 · {len(entries)} 节</summary>'
               '<nav aria-label="本页目录">' + ''.join(entries) + '</nav></details>')
    # Only a compact opening glossary gets aligned labels.
    if re.match(r'^<ul>\s*(?:<li><strong>[^<>]{1,4}</strong>[^\n]*?</li>\s*){2,6}</ul>',body):
        body=body.replace('<ul>', '<ul class="term-lines">',1)
    body=re.sub(r'<p class="paragraph"><em>(例　[^<>]{1,32})</em></p>',
                r'<p class="paragraph example-lead"><em>\1</em></p>',body)
    body=re.sub(r'<p class="paragraph">(?=《[^<>\n]{1,60}》\s*§)', '<p class="paragraph lesson-source">', body)
    return toc + '<div id="content">' + body + '</div>'


def broken_sections(topics):
    from urllib.parse import unquote
    pages = {t['id']: outline(render(t['body'], {})) for t in topics}
    anchors = {key: set(re.findall(r'id="(sec-[^"]+)"', html)) for key,html in pages.items()}
    for key,html in pages.items():
        for dest,slug in re.findall(r'href="/study\?topic=([a-z0-9-]+)#(sec-[^"]+)"', html):
            if unquote(slug) not in anchors.get(dest, set()):
                yield f'{key} · 小节不存在 {dest}#{unquote(slug)}'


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
            target, _, fragment = url.partition('#')
            if re.fullmatch(r'(?:topics/)?[a-z][a-z0-9-]*\.md',target) and (not fragment or re.fullmatch(r'sec-[\w%-]+',fragment)):
                suffix = '#' + fragment if fragment else ''
                return f'<a href="/study?topic={Path(target).stem}{suffix}">{text}</a>'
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


def chapter_markdown(root, book, topic_id):
    selected = next((t for t in book['topics'] if t['id'] == topic_id), None)
    if selected is None:
        raise ValueError('章节不存在')
    chapter = selected.get('chapter') or book['title']
    lines = [f'# {chapter}']
    for topic in book['topics']:
        if (topic.get('chapter') or book['title']) != chapter:
            continue
        lines.extend([f'## {topic["title"]}', CITE.sub(lambda m: f'〔{m[1]}〕', read(root, topic))])
        for key, row in topic.get('evidence', {}).items():
            refs = '、'.join(f'{ref["source"]} · {ref["page"]}' for ref in row['refs'])
            lines.append(f'- 〔{key}〕{refs}')
    return '\n\n'.join(lines) + '\n'


# Legacy cards have only rule/cue/check. Match explicit wording and keep
# ambiguous summaries in the general layout.
CARD_LABELS = {'formula': '公式', 'process': '过程', 'compare': '辨析', 'boundary': '边界'}
FORMULA = re.compile(r'(?<![<>=])=(?!=)|\\(?:frac|sum|bmod)\b|[∑×÷]|模\s*\d|(?:\bmod\b|%)|(?:等于|为)\s*\d+\s*倍')
PROCEDURE = re.compile(r'[，,；;。]\s*(?=(?:然后|接着|最后|再|后弹))')
COMPARISON = re.compile(r'(?:\b[A-Z]{2,}\b.+[，；]\s*\b[A-Z]{2,}\b|描述.+[，；].+决定|'
                        r'给.+[，；].+决定|[，；]\s*(?:而|相比之下)|.+[，；].+是.+[，；].+是)')


def card_rule(rule, kind=None):
    steps = PROCEDURE.split(rule)
    if not isinstance(kind, str) or kind not in CARD_LABELS:
        if FORMULA.search(rule):
            kind = 'formula'
        elif re.search(r'时.{0,32}(?:失败|才)|只约束|才符合|删除位置.+插入位置', rule):
            kind = 'boundary'
        elif len(steps) > 1:
            kind = 'process'
        elif COMPARISON.search(rule):
            kind = 'compare'
        else:
            kind = 'general'

    label = CARD_LABELS.get(kind)
    heading = f'<span class="recap-label">{label}</span>' if label else ''
    if kind == 'formula' and '$' in rule:
        content = render(rule, {})
    elif kind == 'process':
        content = '<ol>' + ''.join(f'<li>{e(step)}</li>' for step in steps) + '</ol>'
    elif kind == 'compare':
        parts = re.split(r'[，；。]\s*(?=.)', rule)
        content = '<ul>' + ''.join(f'<li>{e(part)}</li>' for part in parts) + '</ul>'
    else:
        content = f'<p>{e(rule)}</p>'
    return f'<div class="recap-rule recap-{kind}">{heading}{content}</div>'


def quick_view(root, book, anchor):
    chapters = {}
    for topic in book['topics']:
        chapters.setdefault(topic.get('chapter') or book['title'], []).append(topic)

    out = ['<h1>考前速查</h1>']
    out.append('<details class="recap-jump"><summary>按章节跳转</summary><nav class="topics" aria-label="速查章节">')
    for chapter, members in chapters.items():
        first = members[0]
        out.append(f'<a href="#quick-{first["id"]}">{e(chapter)}</a>')
    out.append('</nav></details>')

    for chapter, members in chapters.items():
        out.append(f'<h2 id="quick-{members[0]["id"]}" tabindex="-1">{e(chapter)}</h2><div class="recaps">')
        for topic in members:
            text = read(root, topic)
            published = text == topic['body'].strip()
            card = topic.get('card', {}) if published else {}
            paragraph = next((line for line in text.split('\n\n') if not line.startswith('#')), text)
            summary = (topic.get('summary') if published else '') or paragraph[:150]
            rule = CITE.sub('', card.get('rule') or summary)
            topic_id = topic['id']
            out.append(f'<article class="recap" id="recap-{topic_id}"><h3>{anchor(topic)}</h3>')
            out.append(card_rule(rule, card.get('kind')))
            if card:
                out.append(f'<details><summary>{e(card["cue"])}</summary><p>{e(card["check"])}</p></details>')
            title = e(topic['title'])
            out.append(f'<a class="recap-practice" href="/study?bank=ai&amp;scope={topic_id}" '
                       f'aria-label="练习 · {title}">练习 <span aria-hidden="true">↗</span></a></article>')
        out.append('</div>')
    return ''.join(out)


def graph_view(book, current, anchor, local):
    topics = book['topics']
    key = current['id']
    lookup = {topic['id']: topic for topic in topics}
    paths = [path for path in book.get('paths', []) if not local or key in path['nodes']]
    out = ['<h1>知识图谱</h1>',
           '<nav class="topics graph-scope" aria-label="图谱范围">',
           f'<a aria-current="{str(not local).lower()}" href="/study?topic={key}&amp;view=graph">全课程</a>',
           f'<a aria-current="{str(local).lower()}" href="/study?topic={key}&amp;view=graph&amp;range=local">与本节有关</a>',
           '<a href="#graph-relations">跳到知识点关系 ↓</a></nav>']
    if local:
        out.append(f'<p class="graph-current">当前知识点 {anchor(current)}　<a href="/study?mode=review&amp;scope={key}">本节重练</a></p>')
    if paths:
        out.append('<h2>学习路径</h2>')
    for path in paths:
        start, *rest = path['nodes']
        out.append(f'<article class="pathway"><h3>{e(path["title"])}</h3><ol class="flow" role="list">')
        out.append(f'<li>{anchor(lookup[start])}</li>')
        for relation, target in zip(path['steps'], rest):
            out.append(f'<li><span class="flow-relation"><span aria-hidden="true"></span>{e(relation)}</span>'
                       f'{anchor(lookup[target])}</li>')
        out.append(f'</ol><p>{e(path["example"])}</p></article>')

    out.append('<h2 id="graph-relations" tabindex="-1">知识点关系</h2>')
    rows = []
    for topic in topics:
        edges = [(relation, lookup[target]) for target, relation in topic.get('links', {}).items()
                 if not local or topic == current or target == key]
        if not edges:
            continue
        rows.append(f'<li class="maprow"><h3>{anchor(topic)}</h3><ul>')
        for relation, target in edges:
            preview=''
            if local:
                neighbor=target if topic==current else topic
                if neighbor.get('summary'):
                    preview=(f'<details class="relation-preview"><summary>回顾{e(neighbor["title"])}</summary>'
                             f'<p>{e(neighbor.get("preview",{}).get("definition",neighbor["summary"]))}</p></details>')
            rows.append(f'<li><span class="map-relation">{e(relation)} <span aria-hidden="true">→</span></span>'
                        f'{anchor(target)}{preview}</li>')
        rows.append('</ul></li>')
    if rows:
        out.extend(['<ul class="map-list">', *rows, '</ul>'])
    else:
        out.append('<p>当前范围暂无知识点关系。</p>')
    return ''.join(out)


def chapter_html(html,topics,manifest=()):
    # Keep the sidebar and chapter navigation outside the preview scope.
    before,sep,body=html.partition('<section class="chapter-section"')
    if not sep:return html
    return before+term_previews(sep+body,topics,manifest)


def term_sources(topic,index):
    refs=[ref for row in topic.get('evidence',{}).values() for ref in row['refs']]
    label='词条依据' if refs else '相关资料'
    if not refs:
        refs=[dict(source=topic.get('source',''),sha256=topic.get('sha256'),page=n)
              for n in topic.get('pages',[])]
    groups={}
    for ref in refs:
        groups.setdefault((ref['source'],ref.get('sha256')),{})[ref['page']]=None
    if not groups:return e(topic.get('source',''))
    out=[f'<b>{label}</b>']
    for (name,digest),pages in groups.items():
        entry=index.get((name,digest)) if digest else None
        unit='块' if name.lower().endswith('.docx') else '页'
        label_name=re.sub(r'(?i)(?:[.](?:pdf|docx|txt|pptx?))+$','',name)
        label_name=re.sub(r'_[(].*?[)]_[(].*[)]$','',label_name)
        out.append(f'<div class="term-ref"><span title="{e(name)}">{e(label_name or name)}</span>')
        for n in pages:
            if type(n) is not int or n<1:continue
            text=f'第 {n} {unit}'
            if entry and n<=entry[1]:
                out.append(f'<a href="/read/{entry[0]}?n={n}" target="_blank" rel="noopener">{text} ↗</a> ')
            else:out.append(text+' ')
        out.append('</div>')
    return ''.join(out)


def term_details(topic,catalog):
    card=topic.get('preview')
    if not card:return ''
    links=[]
    for key in topic.get('links',{}):
        if key in catalog:
            links.append(f'<a href="/study?topic={e(key)}">{e(catalog[key]["title"])}</a>')
    more=(f'<details class="term-more"><summary>关联阅读 · {len(links)}</summary>'
          +''.join(links)+'</details>') if links else ''
    return (f'<div class="term-detail">'+''.join(f'<div>{e(line)}</div>' for line in card["condition"].splitlines())+
            f'<div class="term-example"><b>例</b>{e(card["example"])}</div>{more}</div>')


def term_previews(html,topics,manifest=(),current=None):
    index={(m['source'],m.get('sha256')):(i,m.get('units',0)) for i,m in enumerate(manifest)}
    templates={}
    catalog={t['id']:t for t in topics}
    seen=set()
    def preview(match):
        topic=catalog.get(match[2])
        if match[0].endswith("打开知识点与资料依据</a>"):return match[0]
        if not topic or match[1] in seen or not (topic.get('summary') or topic.get('preview')):return match[0]
        seen.add(match[1])
        summary=topic.get('preview',{}).get('definition',topic.get('summary',''))
        if match[2] not in templates:
            templates[match[2]]=f'<template id="sources-{match[2]}">{term_details(topic,catalog)}<footer>{term_sources(topic,index)}</footer></template>'
        return (match[0]+f'<button class="term-peek" type="button" aria-haspopup="dialog" '
                f'aria-label="预览{e(topic["title"])}" data-name="{e(topic["title"])}" '
                f'data-summary="{e(summary)}" data-sources="sources-{match[2]}">'
                '<svg aria-hidden="true" width="15" height="15" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="2" y="3" width="16" height="14" rx="3"/><path d="M7 3v14m3-9h5m-5 4h3"/></svg></button>')
    html=re.sub(r'<a href="(/study\?topic=([a-z0-9-]+)(?:#[^"]*)?)">[^<]+</a>',preview,html)
    if current and current.get('preview'):
        key=current['id']
        href=f'/study?topic={key}'
        if href not in seen:
            opener=preview((f'<a hidden href="{href}"></a>',href,key))
            html=opener.replace('class="term-peek"', 'class="term-peek term-self"').replace('</button>','词条速览</button>')+html
    if not seen:return html
    return html+''.join(templates.values())+'''<dialog class="term-sheet" aria-labelledby="term-title">
    <form method="dialog"><button aria-label="关闭预览">×</button></form>
    <small>知识点速览</small><a id="term-title"></a><p></p><div class="term-body"></div>
    <a class="term-open">阅读对应小节 →</a></dialog>
    <script src="/term-preview.js"></script>'''


def wiki(root,book,t,manifest,order,latest,token,get):
    topics=book['topics'];idx=topics.index(t)
    def anchor(x,label=None):return f'<a href="/study?topic={x["id"]}" aria-current="{str(x==t).lower()}">{e(label or x["title"])}</a>'
    query=get('find').strip();view=get('view')
    overview = not query and view in ('quick', 'graph')
    layout = 'reading wiki-overview' if overview else 'reading'
    out = f'<div class="{layout}"><aside aria-label="知识点目录">'
    if overview:
        out += '<details class="wiki-directory"><summary>搜索与知识点目录</summary><div>'
    out += f"""<form class="search"><input type="hidden" name="wiki" value="1"><input type="search" name="find" aria-label="搜索 Wiki" placeholder="搜索 Wiki" value="{e(query)}"><button>查找</button></form>"""
    last=None
    for x in topics:
        chapter=x.get('chapter') or book['title']
        if last!=chapter:out+=f'<small>{e(chapter)}</small>';last=chapter
        out+=anchor(x)
    if overview:
        out += '</div></details>'
    out += '</aside><div class="prose"><nav class="topics" aria-label="Wiki 视图">'
    for key,label in [('','知识点'),('chapter','整章阅读'),('graph','知识图谱'),('quick','考前速查')]:
        out+=f'<a aria-current="{str(key==view and not query).lower()}" href="/study?topic={t["id"]}&amp;view={key}">{label}</a>'
    out+=f'<a href="/journal?topic={t["id"]}">相关答疑</a></nav>'
    import workbench, reading
    enabled = 'terms' in workbench.current(root)
    terms = reading.glossary(root,topics)
    if query:
        return out+reading.results(topics,lambda x:read(root,x),query),True
    if view == 'chapter':
        chapter = t.get('chapter') or book['title']
        members = [x for x in topics if (x.get('chapter') or book['title']) == chapter]
        out += f'<h1>{e(chapter)}</h1><nav class="topics" aria-label="本章目录">'
        out += ''.join(f'<a href="#section-{x["id"]}">{e(x["title"])}</a>' for x in members)
        out += '</nav>'
        out += f'<a href="/chapter.md?topic={t["id"]}">下载本章 Markdown</a>'
        for x in members:
            key = x['id']
            out += f'<section class="chapter-section" id="section-{key}"><h2>{e(x["title"])}</h2>'
            source_links = {ref: f'<a class="cite" href="/study?topic={key}#ref-{ref}"><sup>{i}</sup></a>'
                            for i, ref in enumerate(x.get('evidence', {}), 1)}
            out += reading.link_terms(render(read(root,x),source_links),terms,key)
            out += anchor(x,'打开知识点与资料依据')
            if any(q['origin'] == '原题' for q in x['questions']):
                out += f' · <a href="/study?bank=original&amp;scope={key}">本节原题</a>'
            out += '</section>'
        return (chapter_html(out,topics,manifest) if enabled else out),True
    if view == 'quick':
        return out + quick_view(root, book, anchor), True
    if view == 'graph':
        return out + graph_view(book, t, anchor, get('range') == 'local'), True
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
    lesson=outline(loop_colors(render(text,marks)))
    if lesson.startswith('<details class="lesson-toc">'):
        nav=lesson[lesson.index('<nav '):lesson.index('</nav>')+6]
        rail='<div class="lesson-rail"><b>本页目录</b>'+nav+'</div>'
        out=out.replace('</aside><div class="prose">','</aside>'+rail+'<div class="prose">',1)
    lesson=reading.link_terms(lesson,terms,t["id"])
    out+=term_previews(lesson,topics,manifest,t) if enabled else lesson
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
