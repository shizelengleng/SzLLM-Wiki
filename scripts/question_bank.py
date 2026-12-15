"""Versioned paper indexes. Published questions keep their existing attempt keys."""
import hashlib, math, re
from html import escape as e
import records, study


def duplicate_originals(book):
    """Report same-page candidates without changing questions or attempt keys."""
    seen = {}
    for topic in book['topics']:
        for q in topic['questions']:
            if q['origin'] != '原题':
                continue
            stem = re.sub(r'\s+', ' ', q['stem']).strip()
            if set(q.get('options', [])) == {'正确', '错误'}:
                stem = re.sub(r'^[（(] *[）)] *| *[（(] *[）)]$', '', stem)
            key = (q.get('source',topic.get('source')), q.get('sha256',topic.get('sha256')),
                   q['page'], stem, tuple(q.get('options', [])))
            if key in seen:
                yield f'疑似重复原题 · {key[0]} 第 {key[2]} 页 · {seen[key]} / {q["id"]}'
            else:
                seen[key] = q['id']


def digest(*parts):
    return hashlib.sha256(study.encode(parts).encode()).hexdigest()[:20]


def check_page(manifest,source,sha,page):
    if type(page)!=int or not any(r['source']==source and r.get('sha256')==sha and 'error' not in r and 1<=page<=r['units'] for r in manifest):
        raise ValueError('请核对资料版本和页码 '+str(source))


def prepare(root,source):
    manifest=records.load(root/'manifest.json')
    row=next((r for r in manifest if r['source']==source and 'error' not in r),None)
    if not row:raise ValueError('试卷未导入')
    book=records.load(root/'course.json') if (root/'course.json').exists() else {'topics':[]}
    path=root/'drafts'/('paper-'+digest(source,row['sha256'])+'.json')
    if not path.exists():records.write(path,dict(kind='paper',source=source,sha256=row['sha256'],title=source,questions=[]))
    return dict(file=str(path),pages=row['units'],topics={t['id']:t['title'] for t in book['topics']},instruction='按 references/questions.md 逐页读原卷。依次填写 number、page、stem、options、topic。缺答案或归属时保留待核对题。用 commit 提交。')


def merge(book,d,manifest,default_topic=None):
    source,sha=d['source'],d['sha256']
    if not isinstance(d.get('title'),str) or not d['title'].strip():raise ValueError('请填写标题')
    questions=d['questions']
    if not isinstance(questions,list) or (not default_topic and not questions):raise ValueError('请填写 questions 数组')
    if not questions:return dict(added=0,pending=0)
    topics={t['id']:t for t in book['topics']}
    pid=digest(source,sha,default_topic or 'paper',d.get('paper_id',''))
    index=book.setdefault('papers',{}).setdefault(pid,dict(title=d['title'],source=source,sha256=sha,entries=[]))
    by_number={r['number']:r for r in index['entries']}
    seen=set();added=0
    for raw in questions:
        if not isinstance(raw,dict):raise ValueError('每题应为对象')
        stem=raw.get('stem','')
        if not isinstance(stem,str) or not stem.strip():raise ValueError('题干不能为空')
        if type(raw.get('number','')) not in (str,int):raise ValueError('题号应为文字或整数')
        number=str(raw.get('number','')).strip()
        if not number and default_topic:number='附题-'+digest(stem,raw.get('options',[]))[:8]
        if not number or number in seen:raise ValueError('题号缺失或重复，请使用完整题号')
        seen.add(number)
        page=raw.get('page',d.get('page'))
        check_page(manifest,source,sha,page)
        origin=raw.get('origin','AI生成' if default_topic else '原题')
        if origin not in ('原题','改编','AI生成'):raise ValueError('未知题源')
        opts=raw.get('options',[])
        if not isinstance(opts,list) or not all(isinstance(x,str) for x in opts):raise ValueError('选项应为文本数组')
        tid=default_topic or raw.get('topic','')
        if tid and tid not in topics:raise ValueError('知识点编号无效 '+str(tid))
        extra=raw.get('topics',[])
        if not isinstance(extra,list) or not all(x in topics for x in extra):raise ValueError('附加知识点无效')
        score=raw.get('score')
        if score is not None and (type(score) not in (float,int) or not math.isfinite(score) or score<0):raise ValueError('分值无效')
        row=dict(number=number,page=page,stem=stem,options=opts,score=score,topic=tid,topics=extra,origin=origin)
        prior=by_number.get(number)
        if prior and prior.get('question') and any(prior[k]!=row[k] for k in ('page','stem','options','origin')):
            raise ValueError('题号 '+number+' 已有不同内容，请核对原卷')
        reason=raw.get('pending','')
        if not isinstance(reason,str):raise ValueError('pending 请填写待核对原因')
        if not tid:reason=reason or '待关联知识点'
        if default_topic and 'origin' not in raw:raise ValueError('请标明题源')
        if not raw.get('answer') or not raw.get('basis'):reason=reason or '待核对答案与依据'
        if reason:
            row['pending']=reason
            row['draft']=raw
        else:
            basis=raw['basis'];ref=raw.get('basis_source',source)
            version=raw.get('basis_sha256',sha if ref==source else None)
            check_page(manifest,ref,version,basis)
            q={k:raw[k] for k in ('stem','answer','aliases','integer','parent','hint','explain','probe','angle','parts') if k in raw}
            q.update(id='q-'+digest(pid,number),origin=origin,page=page,options=opts,multi=bool(opts and len(q['answer'])>1),basis=basis,source=source,sha256=sha,basis_source=ref,basis_sha256=version,topics=extra)
            row['question']=q['id']
            if prior and prior.get('question'):
                old=next((x for x in topics[tid]['questions'] if x['id']==q['id']),None)
                if old!=q or prior!=row:raise ValueError('已发布题目发生变化，请核对题号 '+number)
            else:
                topics[tid]['questions'].append(q);added+=1
        if prior:
            if prior.get('question') and prior!=row:raise ValueError('已发布题目不能退回待核对')
            prior.update(row)
            if 'pending' not in row:
                prior.pop('pending',None)
                prior.pop('draft',None)
        else:index['entries'].append(row)
    return dict(added=added,pending=sum('pending' in r for r in index['entries']),paper=pid)


def listing(book,manifest,bank,selected='',pending=False):
    keys={q['id']:k for k,(_,q) in bank.items()}
    indexes=book.get('papers',{})
    out='<h1>'+('待核对题目' if pending else '试卷与附题')+'</h1>'
    out+='<nav class="topics"><a href="/study?papers=all">全部试卷与附题</a><a href="/study?papers=pending">待核对</a></nav>'
    # Put source papers before generated supplements, keeping chapter order.
    groups={}
    for pid,index in indexes.items():
        if selected and selected!=pid:continue
        entries=[r for r in index['entries'] if not pending or 'pending' in r]
        if not entries:continue
        supplement=all(row.get('origin')=='AI生成' for row in entries)
        groups.setdefault((supplement,index['source']),[]).append((index,entries))
    if groups:
        out+='<style>.paper-group{overflow-wrap:anywhere}.paper-group summary{cursor:pointer;padding:14px 4px;line-height:1.6;font-weight:600}.paper-group details+details{border-top:1px solid #87979c40}.paper-group summary small{font-weight:400;margin-left:1em}.paper-group summary:hover{text-decoration:underline}.paper-group article a{white-space:pre-wrap}</style>'
    for supplement,source in sorted(groups,key=lambda k:k[0]):
        papers=groups[supplement,source]
        total=sum(len(rows) for _,rows in papers)
        label='AI 附题' if supplement else '资料题集'
        out+=f'<section class="paper-group"><small>{label} · {len(papers)} 组 · {total} 题</small><h2>{e(source)}</h2>'
        for index,entries in papers:
            expanded=' open' if pending or selected or len(indexes)==1 else ''
            out+=f'<details{expanded}><summary>{e(index["title"])}<small>{len(entries)} 题</small></summary>'
            out+=_paper_rows(index,entries,manifest,keys)
            out+='</details>'
        out+='</section>'
    if not groups:out+='<section>'+('没有待核对的题目。' if pending else '还没有按试卷导入的记录。已有题目可在专项练习中查看。')+'</section>'
    return out


def _paper_rows(index,entries,manifest,keys):
    out=''
    i=next((i for i,r in enumerate(manifest) if r.get('source')==index['source'] and r.get('sha256')==index['sha256']),None)
    for row in entries:
        score='' if row['score'] is None else f' · {row["score"]} 分'
        link=f'<a href="/read/{i}?n={row["page"]}">原卷第 {row["page"]} 页 ↗</a>' if i is not None else '资料已变更'
        out+=f'<article><small>{e(row["number"])}{score}　{link}</small>'
        key=keys.get(row.get('question'))
        if key:out+=f'<a href="/study?q={key}">{e(row["stem"])} →</a>'
        else:out+='<p>'+e(row['stem'])+'</p><small>'+e('　'.join(row['options']))+'</small><b>'+e(row.get('pending','待核对'))+'</b>'
        out+='</article>'
    return out
