"""Local chapter review ledger. Only a host supplies judgments."""
import argparse
import hashlib
import json
from pathlib import Path

if __name__ == '__main__':
    import integrity
    integrity.guard()

import alignment
import editorial
import records

VERDICTS = ('直接支持','部分支持','错节','正文缺条件','答案待修','资料不足')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def tasks(root, chapter):
    book = records.load(root/'course.json')
    topics = book['topics']
    data = alignment.state(root)
    ready = alignment.status(data)['ready']
    blueprint = data['rounds']['wiki']['proposal']['blueprint'] if ready else []
    plan = [item for item in blueprint if item['chapter']==chapter]
    pages = [dict(t,chapter=chapter) for t in topics if (t.get('chapter') or book.get('title'))==chapter]
    if not pages:
        raise ValueError('未找到该章，请使用完整章节名')
    result = {}
    for t in pages:
        base = digest([data['version'],plan,{k:v for k,v in t.items() if k!='questions'}])
        anchors = {}
        for item in plan:
            if t['title'] in item.get('titles',[item['concept']]) and editorial.matches(t,item,t['title']):
                for a in item.get('anchors',[]):
                    if a['title']==t['title']:
                        for qid in a.get('questions',[]):
                            anchors.setdefault(qid,set()).add(a['section'])
        for q in t.get('questions',[]):
            key = digest([chapter,t['id'],q['id']])
            if key in result:
                raise ValueError('同页题号重复')
            result[key] = (t,dict(topic=t['id'],question=q['id'],revision=digest([base,q]),
                                  expected=sorted(anchors.get(q['id'],[]))))
    return result, editorial.review(pages,plan) if ready else None


def run(root, chapter, rows=None, offset=0, limit=10, include_done=False):
    if offset<0 or not 1<=limit<=50:
        raise ValueError('offset 非负，limit 范围 1 到 50')
    if rows is not None and offset:
        raise ValueError('提交后从首批继续，禁止同时使用 offset')
    path = root/'chapter-reviews.json'
    if rows is not None:
        if not isinstance(rows,list) or not 1<=len(rows)<=50:
            raise ValueError('一次提交 1 至 50 条')
        with records.writing(root):
            queue,_ = tasks(root,chapter)
            history = records.load(path) if path.exists() else {}
            seen = set()
            for row in rows:
                key = digest([chapter,row['topic'],row['question']])
                if key not in queue or key in seen:
                    raise ValueError('任务不存在或重复')
                seen.add(key)
                t,task = queue[key]
                versions = history.setdefault(key,[])
                if task['revision']!=row['revision'] or len(versions)!=row['version']:
                    raise ValueError('内容或审稿记录已变化，请重新读取')
                checks = row['checks']
                if not isinstance(checks,list) or not checks:
                    raise ValueError('请逐小节提供审稿依据')
                names = set()
                for check in checks:
                    name = check['section']
                    if name in names or check['verdict'] not in VERDICTS:
                        raise ValueError('重复分点或未知结论')
                    names.add(name)
                    editorial.pair(t,name,row['question'])
                    if any(not isinstance(check.get(k),str) or not check[k].strip() for k in ('basis','action')):
                        raise ValueError('须填写依据与处理意见')
                if not names.issuperset(task['expected']):
                    raise ValueError('遗漏已登记分点')
                versions.append(dict(chapter=chapter,**task,checks=checks))
            records.write(path,history)
    queue,structure = tasks(root,chapter)
    history = records.load(path) if path.exists() else {}
    counts = dict(pending=0,stale=0,revise=0,supported=0)
    items = []
    bindings = []
    for key,(t,task) in queue.items():
        versions = history.get(key,[])
        state = 'pending'
        if versions:
            last = versions[-1]
            state = 'stale' if last['revision']!=task['revision'] else (
                'supported' if last['checks'] and all(c['verdict']=='直接支持' for c in last['checks']) else 'revise')
        if state=='supported':
            bindings.append(dict(topic=t['id'],question=task['question'],
                                 sections=[c['section'] for c in last['checks']]))
        counts[state]+=1
        if include_done or state in ('pending','stale'):
            items.append(dict(**task,state=state,version=len(versions),
                              previous=versions[-1]['checks'] if versions else []))
    return dict(chapter=chapter,counts=counts,bindings=bindings,structure=structure,total=len(queue),
                items=items[offset:offset+limit],remaining=max(0,len(items)-offset-limit),
                scope='仅统计题目审稿；不证明无题小节或全章内容完整')



def prose_queue(root, chapter=None, independent=False):
    book = records.load(root/'course.json')
    data = alignment.state(root)
    policy = alignment.review_policy(data)
    if independent and policy == 'self':
        raise ValueError('当前未确认子 Agent 复审')
    wiki = data['rounds'].get('wiki', {}) if alignment.status(data)['ready'] else {}
    sample = wiki.get('proposal', {}).get('sample')
    path = root/'chapter-reviews.json'
    history = records.load(path) if path.exists() else {}
    terms_path=root/'course-checks.json'
    terms=records.load(terms_path).get('terms',{}) if terms_path.exists() else {}
    items = {}
    selected = {}
    sample_title=wiki.get('proposal',{}).get('sample_title')
    if independent and policy == 'spot':
        for page in book['topics']:
            name = page.get('chapter') or book.get('title')
            rank = (bool(page.get('focus')), '原页' in page.get('body',''), -len(page.get('body','')))
            if name not in selected or rank > selected[name][0]:
                selected[name] = (rank,page['id'])
    for t in book['topics']:
        name = t.get('chapter') or book.get('title')
        if chapter is not None and chapter != name:
            continue
        if selected and t['id'] != selected[name][1] and t['title']!=sample_title:
            continue
        key = digest(['independent' if independent else 'prose', name, t['id'], 'v1'])
        if key in items:
            raise ValueError('同章知识页编号重复')
        content = {k:v for k,v in t.items() if k!='questions'}
        revision = digest([data['version'], wiki.get('revision'), sample, content]+([terms] if terms else []))
        versions = history.get(key, [])
        last = versions[-1] if versions else None
        state = 'pending' if not last else (
            'stale' if revision != last['revision'] else last['verdict'])
        items[key] = dict(chapter=name, topic=t['id'], title=t['title'],
                          revision=revision, version=len(versions), state=state,
                          cues=[w for w in ('原页','本页','课件指出') if w in t.get('body','')],
                          previous=None if independent else last)
    return sample, items


def prose(root, chapter, rows=None, offset=0, limit=10, include_done=False, independent=False):
    if offset < 0 or not 1 <= limit <= 50:
        raise ValueError('offset 非负，limit 范围 1 到 50')
    if rows is not None:
        if offset or not isinstance(rows,list) or not 1 <= len(rows) <= 50:
            raise ValueError('从偏移 0 提交 1 至 50 页')
        with records.writing(root):
            _, queue = prose_queue(root, chapter, independent)
            path = root/'chapter-reviews.json'
            history = records.load(path) if path.exists() else {}
            for row in rows:
                key = digest(['independent' if independent else 'prose', chapter, row['topic'], 'v1'])
                task = queue.pop(key, None)
                if not task or any(task[k] != row[k] for k in ('revision','version')):
                    raise ValueError('知识页重复、缺失或版本已变化，请重新读取')
                fields = ('comparison','basis','scaffold','action')
                if independent:
                    fields += ('reviewer','finding')
                if row['verdict'] not in ('supported','revise') or any(
                        not isinstance(row.get(k),str) or not row[k].strip() for k in fields):
                    raise ValueError('需填写样章对照、依据、教学支架、处理意见及结论')
                history.setdefault(key,[]).append(dict(
                    chapter=chapter, topic=task['topic'], revision=task['revision'],
                    verdict=row['verdict'], **{k:row[k] for k in fields}))
            records.write(path,history)
    sample, queue = prose_queue(root, chapter, independent)
    if not queue:
        raise ValueError('未找到该章，请使用完整章节名')
    counts = dict(pending=0,stale=0,revise=0,supported=0)
    items = []
    for task in queue.values():
        counts[task['state']] += 1
        if include_done or task['state'] != 'supported':
            items.append(task)
    return dict(chapter=chapter,independent=independent,sample=sample,counts=counts,
                compare=['与样章对照定义和前置知识','逐步复算例题，检查关键案例是否丢失','核对术语和原页，记录删改依据'],
                items=items[offset:offset+limit],remaining=max(0,len(items)-offset-limit))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--chapter',required=True)
    parser.add_argument('--submit',type=Path)
    parser.add_argument('--offset',type=int,default=0)
    parser.add_argument('--limit',type=int,default=10)
    parser.add_argument('--all',action='store_true')
    parser.add_argument('--prose',action='store_true')
    parser.add_argument('--independent',action='store_true')
    args = parser.parse_args()
    try:
        rows = records.load(args.submit) if args.submit else None
        if args.submit and rows is None:
            raise ValueError('请提交数组')
        from functools import partial
        if args.independent and not args.prose:
            parser.error('--independent 仅用于 --prose')
        review = partial(prose, independent=args.independent) if args.prose else run
        print(json.dumps(review(args.out,args.chapter,rows,args.offset,args.limit,args.all),ensure_ascii=False))
    except (ValueError,OSError,TypeError,KeyError,AttributeError) as exc:
        parser.error(str(exc))
