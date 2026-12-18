import argparse,json
from pathlib import Path
if __name__=='__main__':
    import integrity
    integrity.guard()
import alignment,records
import re
import wiki_plan


def outline(t):
    fence = ''
    for n,line in enumerate(t['body'].splitlines()):
        line = line.strip()
        if fence:
            if not line.strip(fence[0]) and len(line)>=len(fence):
                fence = ''
            continue
        marker = re.match(r'~~~+|`{3,}',line)
        if marker:
            fence = marker[0]
        elif line.startswith(('## ','### ')):
            yield n,len(line.split(' ',1)[0]),line.split(' ',1)[1].strip()


def headings(t):
    return (name for _,_,name in outline(t))


def blind(topic, question, revision=None):
    import hashlib
    matches = [q for q in topic['questions'] if q['id'] == question]
    if len(matches) != 1:
        raise ValueError('题号缺失或重复')
    q = matches[0]
    key = json.dumps([topic['id'],q],sort_keys=True)
    current = hashlib.sha256(key.encode()).hexdigest()
    result = dict(stem=q['stem'], options=q.get('options',[]),
                  multi=q.get('multi',False), parts=[p['prompt'] for p in q.get('parts',[])],
                  revision=current)
    if revision is not None:
        if current != revision:
            raise ValueError('题目版本已变化，请重新盲解')
        result['reference'] = {k:q[k] for k in ('answer','explain','basis','parts') if k in q}
    return result


def pair(t, section, question, reveal=False):
    import hashlib
    marks = list(outline(t))
    hits = [(i,n) for i,(n,_,name) in enumerate(marks) if name==section]
    qs = [q for q in t['questions'] if q['id']==question]
    if len(hits)!=1 or len(qs)!=1:
        raise ValueError('小节或本页题号缺失、重名')
    index,start = hits[0]
    end = next((n for n,_,_ in marks[index+1:]),None)
    text = '\n'.join(t['body'].splitlines()[start+1:end]).strip()
    q = qs[0]
    if not text:
        raise ValueError('小节没有独立正文，请选择具体分点')
    key = json.dumps([t['id'],section,text,q,t.get('evidence'),t.get('sha256')],sort_keys=True)
    result = dict(topic=t['id'],section=section,body=text,question=question,
                  stem=q['stem'],options=q.get('options',[]),
                  parts=[p['prompt'] for p in q.get('parts',[])],
                  revision=hashlib.sha256(key.encode()).hexdigest(),semantic_status='待宿主核对')
    if reveal:
        result['reference'] = {k:q[k] for k in ('answer','explain','basis','origin','parts') if k in q}
    return result


def matches(t,item,title):
    if t['title'].strip()!=title.strip() or t.get('chapter','').strip()!=item['chapter'].strip():
        return False
    refs = {(t['source'],p) for p in t['pages']}
    for evidence in t.get('evidence',{}).values():
        refs.update((r['source'],r['page']) for r in evidence.get('refs',[]))
    return any((r['source'],r['page']) in refs for r in item['refs'])


def review(topics,items,bindings=()):
    gaps, mapped, covered = [], set(), set()
    for item in items:
        for title in item.get('titles',[item['concept']]):
            label = item['chapter']+' / '+item['concept']+' / '+title
            pages = [t for t in topics if matches(t,item,title)]
            if len(pages)!=1:
                gaps.append(label+' · '+('落点不唯一' if pages else '章节、页名或来源不匹配'))
                continue
            t = pages[0]
            covered.add(t['id'])
            for a in item.get('anchors',[]):
                if a['title']!=title:
                    continue
                if list(headings(t)).count(a['section'])!=1:
                    gaps.append(label+' · 小节缺失或重名：'+a['section'])
                    continue
                for qid in a.get('questions',[]):
                    if not any(q['id']==qid for q in t.get('questions',[])):
                        gaps.append(label+' · 本页题号不存在：'+qid)
                    else:
                        mapped.add((t['id'],qid))
    # Keep the confirmed blueprint immutable. Current reviews supply a second index.
    pages = {t['id']:t for t in topics}
    linked = set(mapped)
    for row in bindings:
        key = row['topic'],row['question']
        if key[0] not in covered or not row['sections']:
            continue
        try:
            for section in row['sections']:
                pair(pages[key[0]],section,key[1])
        except ValueError:
            continue
        linked.add(key)
    missing = [dict(topic=t['id'],question=q['id']) for t in topics
               for q in t.get('questions',[]) if (t['id'],q['id']) not in linked]
    return dict(review_only=len(linked-mapped),unresolved=len(missing),missing_preview=missing[:10],
                gaps=gaps, unplanned=[t['id'] for t in topics if t['id'] not in covered],
                mapped_questions=len(mapped), unmapped_questions=sum(len(t.get('questions',[])) for t in topics)-len(mapped))


def report(root,topic=None):
    topics = records.load(root/'course.json')['topics']
    data = alignment.state(root)
    stage = alignment.status(data)['stage']
    result = dict(stage=stage,pages=len(topics),sections=sum(len(list(headings(t))) for t in topics),
                  inventory=wiki_plan.report(root) if (root/'wiki-plan.json').exists() else None,
                  blueprint=None,scope='仅检查定位，正文与解题依据需另行核对')
    if stage=='ready':
        items = data['rounds']['wiki']['proposal']['blueprint']
        alignment.validate_blueprint(root,items)
        import chapter_review
        chapters = {t.get('chapter') for t in topics if t.get('chapter')}
        bindings = [row for name in sorted(chapters)
                    for row in chapter_review.run(root,name,limit=1)['bindings']]
        result['blueprint'] = review(topics,items,bindings)
        if topic:
            result['review_bindings'] = [row for row in bindings if row['topic']==topic]
    if topic:
        t = next((t for t in topics if t['id']==topic),None)
        if not t:
            raise ValueError('知识页编号不存在')
        result['detail'] = dict(title=t['title'],chapter=t.get('chapter'),sections=list(headings(t)),
                                questions=[q['id'] for q in t.get('questions',[])])
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--topic')
    parser.add_argument('--section')
    parser.add_argument('--question')
    parser.add_argument('--reveal',action='store_true')
    parser.add_argument('--blind',action='store_true')
    parser.add_argument('--revision')
    args = parser.parse_args()
    try:
        if args.revision is not None and not args.blind:
            parser.error('--revision 仅用于盲解')
        if args.blind:
            if not args.topic or not args.question or args.section or args.reveal != (args.revision is not None):
                parser.error('盲解指定 --topic 和 --question，揭示时另加 --reveal 和 --revision')
            topics = records.load(args.out/'course.json')['topics']
            target = [t for t in topics if t['id']==args.topic]
            if len(target)!=1:
                parser.error('知识页缺失或重名')
            result = blind(target[0],args.question,args.revision)
        elif args.section or args.question or args.reveal:
            if not (args.topic and args.section and args.question):
                parser.error('请同时指定 --topic、--section 和 --question')
            topics = records.load(args.out/'course.json')['topics']
            target = [t for t in topics if t['id']==args.topic]
            if len(target)!=1:
                parser.error('知识页缺失或重名')
            result = pair(target[0],args.section,args.question,args.reveal)
        else:
            result = report(args.out,args.topic)
        print(json.dumps(result,ensure_ascii=False))
    except (OSError,ValueError,KeyError,TypeError) as exc:
        parser.error(str(exc))
