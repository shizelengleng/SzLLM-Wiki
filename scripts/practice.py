from html import escape as e
from urllib.parse import parse_qs
import secrets
import study, views
from records import effective_payload

import knowledge, adaptive, journal, workbench
from paper import dashboard,icon,badge,reason,source


def field(name,value):
    return f'<input type="hidden" name="{name}" value="{e(value)}">'


def result_label(p):
    return {'correct':'答对了','wrong':'再想一想','review':'待讲评'}[p['result']]


def written_response(q):
    """Choose the editor only. Keep question identity and grading unchanged."""
    if q.get('options') or q.get('parts') or q.get('integer'):
        return False
    return (len(q['answer'][0]) >= 40 or '\n' in q['answer'][0]
            or q['stem'].startswith(('名词解释','判断并说明理由','简述','试述','论述','证明')))


LEVELS=('尚未接触','待评估','初步理解','正在巩固','独立掌握','能够迁移')


def self_assess(root,topic,level,previous):
    import records
    with records.writing(root):
        if topic not in {t['id'] for t in study.load(root/'course.json')['topics']} or (level and level not in LEVELS):
            raise ValueError('请重新选择知识点与状态')
        path=root/'personal'/'self-assessment.json'
        values=records.load(path) if path.exists() else {}
        if values.get(topic,'')!=previous:
            raise ValueError('自评已更新，请刷新后核对')
        if level:values[topic]=level
        else:values.pop(topic,None)
        records.write(path,values)


def progress(root,book,bank,history,token):
    path=root/'personal'/'self-assessment.json'
    values=study.load(path) if path.exists() else {}
    profiles=adaptive.profiles(bank,history)
    rows=['<h1>学习状态</h1><p>按最近八道不同题目的已评作答估计。自评仅作个人记录，不改变成绩或出题顺序。</p>']
    for t in book['topics']:
        tid=t['id']
        p=profiles.get(tid,{})
        ev=p.get('evidence',{})
        own=values.get(tid,'')
        level=p.get('level','尚未接触')
        options=''.join(f'<option{" selected" if own==v else ""}>{v}</option>' for v in LEVELS)
        rows.append(f"""<section id="state-{e(tid)}"><details><summary>{e(t['title'])}　·　{e('自评：'+own if own else level)}</summary>
        <p>作答估计：{level}　·　已评 {p.get('distinct',0)} 题，独立答对 {p.get('independent',0)} 题，待评 {ev.get('pending',0)} 题。</p>
        <p>使用提示 {ev.get('assisted',0)} 题　·　答对但没把握 {ev.get('unsure_correct',0)} 题　·　间隔复测独立答对 {int(ev.get('delayed_independent',0))} 题</p>
        <form method="post" action="/self-assess">{field('token',token)}{field('topic',tid)}{field('previous',own)}
        <label>我的判断 <select name="level"><option value="">跟随作答估计</option>{options}</select></label>
        <button>保存自评</button>　<a href="/study?topic={e(tid)}">回看 Wiki</a></form></details></section>""")
    return ''.join(rows)


def practice(root,params,token):
    get=lambda k:params.get(k,[''])[0]
    if not (root/'course.json').exists():
        return views.layout('<h1>准备复习</h1><section>请先导入资料，再告诉 Agent 想复习的章节。知识页和练习发布后会显示在这里。</section>')
    book=study.load(root/'course.json')
    records=study.load(root/'manifest.json')
    if get('papers') or not book['topics']:
        import question_bank
        bank={k:(t,q) for k,t,q in study.items(book)}
        return views.layout('<div class="practice">'+question_bank.listing(book,records,bank,pending=get('papers')=='pending')+'</div>',studying=True)
    study.validate(book,records)
    bank={key:(t,q) for key,t,q in study.items(book)}
    history=[r for r in study.history(root) if r['question'] in bank]
    chat=[r for r in history if "parent" in r["payload"]]
    history=[r for r in history if "parent" not in r["payload"]]
    history=[dict(r,payload=effective_payload(r)) for r in history]
    latest={r['question']:r for r in history}
    groups,wrong=adaptive.review_groups(latest,history)
    due=groups['retry']
    category=get('bank') if get('bank') in ('original','adapted','ai') else ''
    scope=next((t['id'] for t in book['topics'] if t['id']==get('scope')), '')
    free=get('mode')=='free'
    review=get('mode')=='review'
    order=[k for k in (due if review else bank) if (not category or source(bank[k][1])==category) and (not scope or bank[k][0]['id']==scope or scope in bank[k][1].get('topics',[]))]
    suffix=('&amp;mode=review' if review else '&amp;mode=free' if free else '')+('&amp;bank='+category if category else '')+('&amp;scope='+scope if scope else '')
    body=f'''<div class="practice"><div class="learn"><a href="/study">{icon('list')}知识目录</a><a href="/study?mode=review">{icon('retry')}再练一次 · {len(due)}</a><a href="/study?history=1">{icon('history')}作答记录</a></div>'''
    def assessment(topic):
        pool=[k for k,(x,q) in bank.items() if x['id']==topic and q['origin']=='AI生成']
        base=[k for k in pool if study.is_base_question(bank[k][1])]
        done=sum(k in latest for k in base)
        target=study.BASE_TARGET
        waiting=any(r['topic']==topic and r.get('count')==3 and r['status']=='pending' for r in study.requests_for_agent(root))
        fresh=[k for k in pool if k not in latest and bank[k][1].get('level')=='自适应']
        link=f'/study?bank=ai&amp;scope={topic}'
        if waiting:action=f'<a href="{link}">等待宿主 Agent 出题 · 刷新进度</a>'
        elif fresh:action=f'<a class="mini" href="/study?q={fresh[0]}&amp;scope={topic}&amp;bank=ai">继续测评 · 剩 {len(fresh)} 题</a>'
        elif done>=target:
            state=adaptive.profiles(bank,history).get(topic,{})
            action=(f'<small>下一组 · {e(state.get("strategy","探索"))}练习，由宿主 Agent 出题</small>'
                    +'<form method="post" action="/generate">'+field('token',token)+field('id',secrets.token_hex(16))+field('topic',topic)+field('level','自适应')+'<button>申请自适应测评 · 3 题</button></form>')
        elif done<len(base):
            key=next(k for k in base if k not in latest)
            action=f'<a href="/study?q={key}&amp;scope={topic}&amp;bank=ai">继续练习 · 还差 {target-done} 题开启测评</a>'
        elif not base and not next(t for t in book['topics'] if t['id']==topic).get('focus',True):
            return ''
        else:action=f'<small>还缺 {target-done} 道基础题，可请宿主 Agent 补充。</small>'
        progress=' data-waiting' if waiting else ''
        return f'<div class="assessment" id="assessment-{topic}"{progress}><div class="base-status"><b>基础练习</b><span>已做 {done} / {len(base)} 题</span><progress aria-label="本节基础练习完成进度" value="{done}" max="{max(1,len(base))}"></progress></div>{action}</div>'
    def filters():
        return field('mode','review' if review else 'free' if free else '')+field('bank',category)+field('scope',scope)
    def page(content,wiki=False):
        start='<div class="practice">' if wiki or content.startswith('<div class="deskhead">') else body
        return views.layout(start+content+'</div><script src="/study.js" defer></script>',studying=True,wiki=wiki)
    def ref(t,n,source_name=None):
        i=next(i for i,r in enumerate(records) if r['source']==(source_name or t['source']))
        return f'<a href="/read/{i}?n={n}" target="_blank" rel="noopener">第 {n} 页 ↗</a>'
    if get('progress')=='1':return page(progress(root,book,bank,history,token))
    if get('history'):
        rows=''
        for r in reversed(history):
            p=r['payload']
            rows+=f'<article class="attempt"><div><b>{e(p["question"]["stem"])}</b><small>{badge(p["question"])} · {reason(p)} · {"已讲评" if r["feedback"] else "等待 Agent"}</small></div><a href="/study?result={r["id"]}">查看讲评</a></article>'
        return page('<h1>作答记录</h1><a href="/study?progress=1">查看学习状态与自评</a>'+(rows or '还没有提交过答案。'))
    if get('result'):
        r=next(x for x in history if x['id']==get('result'))
        k=r['question'];t,q=bank[k];p=r['payload']
        out=f'<section data-completed="{r["id"]}"><small>{e(t["title"])}</small><h2>{e(q["stem"])}</h2><small>你的答案</small><p class="response-text">{e("、".join(p["answer"]))}</p>'
        if p['note']:out+='<p>'+e(p['note'])+'</p>'
        waiting='' if r['feedback'] else ' data-waiting'
        out+=f'<div aria-live="polite" id="msg-{r["id"]}"{waiting}>'
        if p['result']=='wrong':
            out+=f'<a class="verdict" data-result="wrong" href="/study?q={k}{suffix}">{icon("retry")} {result_label(p)}</a>'
        else:
            out+=f'<b class="verdict" data-result="{p["result"]}">{result_label(p)}</b>'

        if r['feedback']:
            if 'verdict' in r:
                out+='<small>整题已由宿主 Agent 复核。下方小问保留提交时的自动判分。</small>' if p.get('steps') else '<small>本题已由宿主 Agent 复核。</small>'
            out+=f'<div class="call"><small>{e(r["provider"])} 讲评</small><p>{e(r["feedback"])}</p></div>'
        else:
            out+=f'<p>{e(q["probe"] if p["result"]=="correct" else q["hint"])}</p><small>作答已保存。等待 Agent 讲评，稍后可从作答记录查看。<a href="/study?result={r["id"]}{suffix}">刷新讲评</a></small>'
        if p.get('steps'):
            out += '<ol>'
            for step in p['steps']:
                out += f'<li><strong>{e(step["prompt"])}</strong> · {result_label(step)}</li>'
            out += '</ol>'
            out += '<details><summary>逐问参考答案</summary><ol>'
            for step in p['steps']:
                out += f'<li><strong>{e(step["prompt"])}</strong><p>{e(step["standard"])}</p></li>'
            out += '</ol></details>'
        answer_kind=next((row.get('answer_kind','待核实') for paper in book.get('papers',{}).values()
                          for row in paper['entries'] if row.get('question')==q['id']),'待核实')
        out+=f'</div><details><summary>核对答案与依据</summary><p class="response-text">{e("、".join(q["answer"]))}</p><small>答案来源 {e(answer_kind)} · 答案依据　{ref(t,q["basis"],q.get("basis_source"))}</small><p>{e(q["explain"])}</p></details></section>'
        out+='<section><h2>接着聊这一步</h2>'
        for msg in chat:
            if msg['payload']['parent']==r['id']:
                waiting='' if msg['feedback'] else ' data-waiting'
                out+=f"<div id='msg-{msg['id']}' aria-live='polite'{waiting}><p>你　{e(msg['payload']['request'])}</p><p class='call'>{e(msg['feedback'] or '已排队，等待 Agent 回答')}</p></div>"
        out+='<form method="post" action="/followup">'+field('parent',r['id'])+field('id',secrets.token_hex(16))+field('token',token)+filters()
        out+='<textarea rows="2" name="note" maxlength="1000" placeholder="写下你的推理，或说说哪一步没看懂。"></textarea><button>发给 Agent</button><button class="secondary" name="request" value="请换一个例子">换个例子</button><button class="secondary" name="request" value="请用更简单的话解释">说简单点</button></form><small>追问不计分。收到回复后会自动显示。</small></section>'
        variants=[k2 for k2,(t2,q2) in bank.items() if q2.get('parent')==q['id']]
        if variants:
            variant=next((x for x in variants if x not in latest),variants[0])
            out+=f'<article><div><b>{icon("spark")} 举一反三</b><small>用 AI 变式再试一次，原题记录会保留。</small></div><a class="mini" href="/study?q={variant}&amp;bank=ai">练同类题</a></article>'
        nextkeys=adaptive.recommend(bank,history,order,k,focus=journal.focus(root,bank,history))
        if q.get('level')=='自适应':
            nextkeys=[x for x in bank if x not in latest and bank[x][1].get('request_id')==q['request_id']] or nextkeys
        if free and k in order and q.get("level")!="自适应":nextkeys=order[order.index(k)+1:]
        out+=f'<div class="learn"><a href="/study?q={k}{suffix}">再做这题</a><a href="/study?topic={t["id"]}">回看知识点</a>'
        if nextkeys:out+=f'<a class="pill" href="/study?q={nextkeys[0]}{suffix}">下一题 →</a>'
        else:out+='<a class="pill" href="/study">查看进度</a>'
        return page(out+'</div>'+assessment(t['id']))
    if get('q'):
        k=get('q');t,q=bank[k];opts=q.get('options',[])
        kind='多选' if q.get('multi') else ('单选' if opts else '填空')
        if written_response(q):kind='书面作答'
        if q.get('parts'):
            kind=f'综合题 · {len(q["parts"])} 小问'
        typ='checkbox' if q.get('multi') else 'radio'
        pos=sum(x in latest for x in order) if not review else len(order)
        label='已练' if not review else '待重练'
        out=f'<section class="exam" data-kind="{source(q)}"><div class="question-meta"><span>{e(t["title"])}</span><span>{label} {pos} / {len(order)}</span></div><progress value="{pos}" max="{len(order)}"></progress><small>{kind} · {badge(q)}　{"出处" if source(q)=="original" else "知识依据"}{ref(t,q["page"],q.get("source"))}</small><h2>{e(q["stem"])}</h2><form method="post" action="/answer">'
        out+=field('token',token)+field('id',secrets.token_hex(16))+field('key',k)+filters()
        for index,opt in enumerate(opts):
            out+=f'<label><input type="{typ}" name="answer" value="{e(opt)}"><span class="letter">{chr(65+index)}</span><span>{e(opt)}</span></label>'
        if q.get('parts'):
            for index, part in enumerate(q['parts'], 1):
                out += (f'<p><label for="part-{index}">{e(part["prompt"])}</label><br>'
                        f'<textarea id="part-{index}" name="answer" rows="3" '
                        'required maxlength="1500"></textarea></p>')
        elif written_response(q):
            out+=('<textarea class="written-response" name="answer" aria-label="你的答案" '
                  'rows="7" required maxlength="4000" aria-describedby="writing-tip" '
                  'placeholder="写下答案，可以分行列出推导过程。"></textarea>'
                  '<small id="writing-tip">最多 4000 字 · 提交后可展开参考答案，逐步核对。</small>')
        elif not opts:out+='<input type="text" name="answer" placeholder="填写答案" required maxlength="300">'
        out+=f'''<input type="hidden" name="assisted" value="0"><details id="hint"><summary>给我一点提示</summary><p>{e(q['hint'])}</p></details>
        <details><summary>补充我的思路，或告诉 Agent 卡在哪里</summary><textarea name="note" rows="3" maxlength="1000" placeholder="不记得术语也可以，按自己的理解写。"></textarea></details>
        <div class="send"><label class="unsure"><input type="checkbox" name="uncertain" value="1">这题没把握</label><button name="confidence" value="sure">提交答案 {icon("arrow")}</button></div></form></section>'''
        following=order[order.index(k)+1:] if k in order else []
        if following:out+=f'<a href="/study?q={following[0]}{suffix}">先跳过这题 →</a>'
        return page(out)
    wiki=bool(get('topic') or get('wiki'))
    if wiki:
        t=next(t for t in book['topics'] if t['id']==get('topic')) if get('topic') else book['topics'][0]
        order=[k for k in bank if bank[k][0]==t or t['id'] in bank[k][1].get('topics',[])]
        out,standalone=knowledge.wiki(root,book,t,records,order,latest,token,get)
        if standalone:return page(out+'</div></div>',wiki=True)
        out+=assessment(t['id'])
        active=workbench.config(root)[0]
        choices=[k for k in order if k not in latest]+[k for k in order if k in latest]
        for i,slot in enumerate(('slot1','slot2')):
            if slot not in workbench.current(root):continue
            key=choices[i%len(choices)] if choices else ''
            out+=f'<details class="study-slot" data-slot="{slot}" data-layout="{active}" data-question="{key}"><summary>{workbench.NAMES[slot]} <small></small></summary><button class="secondary" type="button">固定本题</button> <button class="secondary" type="button">放弃草稿</button><div class="slot-content"></div></details>'
        suffix='&amp;scope='+t['id']
    elif review:
        titles={'retry':'待重练','wrong':'已评错题','pending':'待讲评','fixed':'已订正'}
        tab=get('tab') if get('tab') in titles else 'retry'
        corrected=tab=='fixed'
        pool=groups[tab]
        if tab!='retry':
            order=[k for k in pool if not scope or bank[k][0]['id']==scope or scope in bank[k][1].get('topics',[])]
            suffix='&amp;scope='+scope if scope else ''
        out='<h1>作答回顾</h1><div class="reviewtabs">'
        for name,title in titles.items():
            out+=f'<a aria-current="{str(tab==name).lower()}" href="/study?mode=review&amp;tab={name}">{title} {len(groups[name])}</a>'
        out+='</div>'
        if tab=='retry':out+='<p>待重练包括已评错题，以及用过提示或没把握的答对题。</p>'
        related={tid for key in pool for tid in [bank[key][0]['id'],*bank[key][1].get('topics',[])]}
        if pool:
            options=''.join(f'<option value="{t["id"]}"{" selected" if scope==t["id"] else ""}>{e(t["title"])}</option>'
                            for t in book['topics'] if t['id'] in related or t['id']==scope)
            out+=('<form class="review-filter" action="/study">'+field('mode','review')
                  +field('tab',tab)+
                  '<select name="scope" aria-label="按知识点筛选"><option value="">全部知识点</option>'
                  +options+f'</select><button>筛选</button><small>{len(order)} 题</small></form>')
        for key in order:
            topic,q=bank[key];row=latest[key];payload=row['payload']
            last_wrong=wrong.get(key) if corrected or payload["result"]=="wrong" else None
            detail='上次错答　'+e('、'.join(last_wrong['payload']['answer'])) if last_wrong else '上次作答　'+e('、'.join(payload['answer']))
            if corrected: detail+='<span class="rectified">订正后　'+e('、'.join(payload['answer']))+'</span>'
            tid=topic['id']
            out+=f'''<article class="correction"><div><small>{e(topic['title'])} · {badge(q)}　{reason(payload)}</small><h2>{e(q['stem'])}</h2>
            <details class="review-detail"{" open" if corrected else ""}><summary>{"对照两次答案" if corrected else "查看上次作答"}</summary><p class="response-text">{detail}</p></details>
            <nav class="review-links"><a href="/study?result={row['id']}">查看讲评</a><a href="/study?topic={tid}">回看 Wiki</a><a href="/study?topic={tid}&amp;view=graph&amp;range=local#graph-relations">相关概念</a>{ref(topic,q['page'],q.get('source'))}</nav></div><a class="mini" href="/study?q={key}{suffix}">再练一次</a></article>'''
        if not order and pool:
            out+='<p>这个知识点下没有符合条件的题目。选择全部知识点即可查看本组题目。</p>'
        elif not order:
            out+=f'<section class="calm">暂无{titles[tab]}的题目。<p><a href="/study">返回知识目录 →</a></p></section>'
        return page(out)
    elif category:
        title={'original':'资料原题','adapted':'改编题','ai':'AI 生成'}[category]
        out=f'<h1>{title}</h1><p style="text-align:center">共 {len(order)} 题　·　已练 {sum(k in latest for k in order)} 题</p>'
        out+='<nav class="topics" aria-label="筛选知识点">'
        for key,name in [('', '全部')]+[(t['id'],t['title']) for t in book['topics']]:
            out+=f'<a aria-current="{str(key==scope).lower()}" href="/study?bank={category}&amp;scope={key}">{e(name)}</a>'
        out+='</nav>'
        if category=='ai':
            if scope:out+=assessment(scope)
            else:out+='<small>选定知识点后，完成三道不同的 AI 基础题即可申请三题测评。</small>'
            options=''.join(f'<option value="{t["id"]}"{" selected" if scope==t["id"] else ""}>{e(t["title"])}</option>' for t in book['topics'])
            out+='<section><form method="post" action="/generate">'+field('token',token)+field('id',secrets.token_hex(16))
            out+=f'<select aria-label="知识点" name="topic">{options}</select> <select aria-label="练习方向" name="level"><option>基础</option><option>变式</option><option>提高</option><option>验证</option></select> <button>{icon("spark")} 请 Agent 出一题</button></form><small>请求保存在本课程，Agent 处理并核对后发布。刷新此页查看进度。</small>'
            for req in study.requests_for_agent(root):
                if scope and req['topic']!=scope:continue
                item=next((key for key,(topic,q) in bank.items() if q.get('request_id')==req['id']),None)
                status=f'<a href="/study?q={item}&amp;bank=ai">已发布，开始练习 →</a>' if item else '等待 Agent' if req['status']=='pending' else '题目已更新'
                out+=f'<small>{e(req["title"])} · {e(req["level"])}　{status}</small>'
            out+='</section>'
    else:
        focus=journal.focus(root,bank,history)
        panel=verification_panel(root,book,bank,history,focus,token)
        return page(dashboard(book,bank,latest,groups,history,focus,panel,root))
    for k in order:
        t,q=bank[k]
        state=reason(latest[k]['payload']) if k in latest else '未练习'
        out+=f'<article class="item"><div><small>{badge(q)}　{e(t["title"])}</small><a href="/study?q={k}{suffix}">{e(q["stem"])}</a></div><span class="tag" data-result="{latest[k]["payload"]["result"] if k in latest else "new"}">{state}</span></article>'
    if wiki:return page(out+'</div></div>',wiki=True)
    return page(out if order else out+('<section>当前没有需要重练的题。</section>' if review else '<section>这一组还没有题目。可请 Agent 根据课程资料补充。</section>'))





def verification_panel(root,book,bank,history,focus,token):
    if not focus:return ''
    names={t['id']:t['title'] for t in book['topics']}
    waiting={r['topic'] for r in study.requests_for_agent(root) if r['level']=='验证' and r['status']=='pending'}
    states=adaptive.profiles(bank,history)
    attempted={r['question'] for r in history}
    labels={'turn':'答疑','note':'批注','pin':'截图','attempt':'作答'}
    cards=[]
    for topic,item in sorted(focus.items(),key=lambda pair:-pair[1]['time']):
        if topic not in names:continue
        event=item['event'].split('-')
        href='/study?topic='+topic
        if item['kind'] in ('pin','turn'):
            href='/journal?id='+event[1]+('#turn-'+event[2] if len(event)>2 else '')
        elif item['kind']=='attempt':href='/study?result='+event[1]
        else:href+='#notes'
        state=states.get(topic,{})
        count=state.get('independent',0)
        text=f'近期独立答对 {count} 题' if state else '暂无独立作答记录'
        card=f'<article class="verify-card"><div><small><a href="{href}">回看{labels[item["kind"]]} ↗</a>　·　{e(text)}</small><h2>{e(names[topic])}</h2><p>{e(item["direction"])}</p></div>'
        available=[k for k,(t,q) in bank.items() if t['id']==topic and k not in attempted]
        ready=next((k for k in available if bank[k][1].get('verification_event')==item['event']+'@'+item['revision']),None)
        if not ready:
            ready=next((k for k,(t,q) in bank.items() if t['id']==topic and q.get('verification_event')==item['event']+'@'+item['revision']),None)
        actions=''
        if ready or available:actions+=f'<a class="mini" href="/study?q={ready or available[0]}&amp;scope={topic}">{"做验证题" if ready else "先练一道新题"}</a>'
        if topic in waiting:actions+='<a href="/study?bank=ai">等待 Agent 出题</a>'
        elif not ready:
            actions+='<form method="post" action="/generate">'+field('token',token)+field('id',secrets.token_hex(16))+field('topic',topic)+field('level','验证')+'<button>请 Agent 出验证题</button></form>'
        cards.append(card+'<div class="verify-actions">'+actions+'</div></article>')
    if not cards:return ''
    tail=f'<details><summary>其余 {len(cards)-2} 个知识点</summary>'+''.join(cards[2:])+'</details>' if len(cards)>2 else ''
    return '<div class="verification"><h2>值得再练</h2>'+''.join(cards[:2])+tail+'</div>'
