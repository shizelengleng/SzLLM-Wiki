"""Record one reviewed proposal at a time, independently from draft leases."""
import argparse
import hashlib
import json
from pathlib import Path

if __name__ == '__main__':
    import integrity
    integrity.guard()

import records
from wiki_plan import OPTIONS

FIELDS = {
    'scope': ['goal', 'sources', 'exclude', 'exam', 'mode'],
    'wiki': ['granularity', 'scope', 'depth', 'outline', 'focus', 'sample', 'citation'],
    'practice': ['types', 'difficulty', 'quantity', 'example', 'answer', 'rubric']
}


def state(root):
    path = root/'alignment.json'
    data = records.load(path) if path.exists() else {}
    sources = sorted((r['source'], r.get('sha256') or '', r.get('units') or 0, 'error' in r)
                     for r in records.load(root/'manifest.json'))
    version = hashlib.sha256(json.dumps(sources).encode()).hexdigest()
    if data.get('version') != version:
        history = data.get('history', [])
        if data.get('rounds'):
            history.append(dict(version=data['version'], rounds=data['rounds']))
        data = dict(version=version, history=history, rounds={})
    return data


def validate_roles(root, roles):
    names = {r['source'] for r in records.load(root/'manifest.json') if 'error' not in r}
    if not isinstance(roles,dict):
        raise ValueError('source_roles 应按资料文件名分组')
    for name, uses in roles.items():
        if (name not in names or not isinstance(uses,list) or not uses
                or any(not isinstance(u,str) or not u.strip() for u in uses)
                or len(set(uses))!=len(uses)):
            raise ValueError('资料用途需对应已导入文件且逐项填写，不能重复')


def validate_blueprint(root, items):
    if not isinstance(items, list) or not items:
        raise ValueError('请先展示课程知识蓝图 blueprint')
    sources = {r['source']:r['units'] for r in records.load(root/'manifest.json') if 'error' not in r}
    seen = set()
    for item in items:
        if not isinstance(item, dict) or any(not isinstance(item.get(k), str) or not item[k].strip()
                                             for k in ('chapter','concept','reason')):
            raise ValueError('蓝图需提供章节、概念和分级理由')
        key = (item['chapter'].strip(), item['concept'].strip())
        if key in seen:
            raise ValueError('同章重复概念，请合并来源：'+key[1])
        seen.add(key)
        titles = item.get('titles',[key[1]])
        if not isinstance(titles,list) or not titles or any(not isinstance(t,str) or not t.strip() for t in titles):
            raise ValueError('请列出计划发布的知识页标题')
        anchors = item.get('anchors',[])
        if not isinstance(anchors,list):
            raise ValueError('anchors 应为数组')
        for a in anchors:
            if (not isinstance(a,dict) or a.get('title') not in titles
                    or not isinstance(a.get('section'),str) or not a['section'].strip()
                    or not isinstance(a.get('questions',[]),list)
                    or any(not isinstance(q,str) or not q.strip() for q in a.get('questions',[]))):
                raise ValueError('请核对小节名称、所属页和题号')
        if item.get('priority') not in ('重点','普通','拓展'):
            raise ValueError('概念分级应为重点、普通或拓展')
        if not isinstance(item.get('refs'), list) or not item['refs']:
            raise ValueError('请标注蓝图依据页')
        for ref in item['refs']:
            if (not isinstance(ref,dict) or type(ref.get('page')) is not int
                    or not 1 <= ref['page'] <= sources.get(ref.get('source'),0)):
                raise ValueError('蓝图来源或页码无效：'+key[1])


READ = {
    'scope': ['alignment'],
    'wiki': ['alignment','curriculum','editorial'],
    'practice': ['alignment','questions'],
    'ready': ['build'],
}


def review_policy(data):
    scope = data['rounds'].get('scope', {})
    if scope.get('reply') == '确认本轮':
        return scope['proposal'].get('review_mode', 'self')
    return 'self'


def status(data):
    result = _status(data)
    result['review_mode'] = review_policy(data)
    if result['stage'] == 'scope':
        result['proposed_review_mode'] = (result.get('proposal') or {}).get(
            'review_mode', 'self' if result.get('revision') else 'spot')
    stage = result['stage']
    waiting = bool(result.get('revision'))
    result['awaiting_student'] = waiting
    result['next_action'] = ('wait_student' if waiting else
                             'resume_build' if result['ready'] else 'prepare_proposal')
    result['read_next'] = [] if waiting else ['references/'+name+'.md' for name in READ[stage]]
    return result


def sample_status(data, book):
    wiki=data['rounds'].get('wiki',{})
    if wiki.get('reply')!='确认本轮':
        return dict(state='unconfirmed')
    proposal=wiki['proposal']
    title=proposal.get('sample_title')
    if not title:
        return dict(state='unlinked')
    pages=[t for t in book['topics'] if t['title'].strip()==title]
    if len(pages)!=1:
        return dict(title=title,state='ambiguous' if pages else 'missing')
    def normalize(text):
        return '\n'.join(line.rstrip() for line in text.strip().splitlines())
    same=normalize(proposal['sample'])==normalize(pages[0].get('body',''))
    return dict(title=title,topic=pages[0]['id'],state='matched' if same else 'changed')


def handoff(root):
    """Derive a compact, read-only work list from the current course files."""
    data = state(root)
    result = status(data)
    manifest = records.load(root/'manifest.json')
    book = records.load(root/'course.json') if (root/'course.json').exists() else {'topics': []}
    result.update(version=data['version'], previous_versions=len(data.get('history', [])),
                  sources=len(manifest), import_errors=[r['source'] for r in manifest if 'error' in r],
                  published_pages=len(book['topics']), inventory_present=(root/'wiki-plan.json').is_file(),
                  confirmed={key: {k:v for k,v in row['proposal'].items() if k!='blueprint'}
                             for key,row in data['rounds'].items() if row.get('reply')=='确认本轮'})
    roles=result['confirmed'].get('scope',{}).get('source_roles',{})
    result['unassigned_sources']=[r['source'] for r in manifest if 'error' not in r and r['source'] not in roles]
    if not result['ready']:
        return result
    from collections import Counter
    from question_bank import type_report
    plan = data['rounds']['wiki']['proposal']['blueprint']
    validate_blueprint(root,plan)
    planned = {}
    for item in plan:
        for title in item.get('titles',[item['concept']]):
            planned.setdefault(title.strip(),set()).add(item['chapter'])
    found = Counter(t['title'].strip() for t in book['topics'])
    missing = [t for t in planned if not found[t]]
    ambiguous = [t for t in planned if len(planned[t])>1 or found[t]>1]
    report = type_report(book)
    result['published_questions'] = {k:sum(v.values()) for k,v in report['published'].items()}
    result['sample_check']=sample_status(data,book)
    import course_checks
    checks=course_checks.report(root)
    result['material_review']={k:checks[k] for k in ('stale','unchecked','missing','unresolved') if k in checks}
    result['answer_sources']=report['answer_sources']
    result['duplicate_candidates']=report['candidate_groups']
    result['extra_locations']=report['extra_locations']
    result['original_coverage'] = '需对照原始资料核实，题量仅统计已发布题'
    result.update(planned_titles=len(planned), missing_count=len(missing), missing_preview=missing[:8],
                  ambiguous_titles=ambiguous, pending_questions=report['pending'],
                  provenance_gaps=report['provenance_gaps'], missing_types=report['missing_originals'])
    result['check_inventory'] = bool(result['import_errors'] or not result['inventory_present'])
    if ambiguous:
        action, module = 'check_titles', 'curriculum'
    elif missing:
        action, module = 'resume_build', 'build'
    elif result['sample_check']['state']=='changed':
        action, module = 'compare_sample', 'chapter-review'
    elif report['answer_sources'].get('待核实') or any(result[k] for k in ('pending_questions','provenance_gaps','missing_types','duplicate_candidates')):
        action, module = 'check_questions', 'questions'
    else:
        action, module = 'audit_course', 'delivery'
    result.update(next_action=action, read_next=['references/'+module+'.md'])
    return result


def _status(data):
    for stage, fields in FIELDS.items():
        row = data['rounds'].get(stage, {})
        if stage == 'wiki' and not row.get('proposal',{}).get('blueprint'):
            return dict(stage=stage, fields=fields+['blueprint'], ready=False, revision=None)
        if row.get('reply') != '确认本轮':
            return dict(stage=stage, fields=fields, proposal=row.get('proposal'),
                        revision=row.get('revision'), ready=False)
    return dict(stage='ready', ready=True)


def change(root, action, stage, proposal=None, revision=None, reply=None):
    with records.writing(root):
        data = state(root)
        rows = data['rounds']
        if action == 'propose':
            current = status(data)
            if not current['ready'] and list(FIELDS).index(stage) > list(FIELDS).index(current['stage']):
                raise ValueError('先完成当前轮确认')
            if not isinstance(proposal, dict):
                raise ValueError('请提交 JSON 对象')
            if stage == 'scope':
                validate_roles(root, proposal.get('source_roles',{}))
                proposal = {'review_mode':'spot', **proposal}
            if stage == 'scope' and proposal.get('review_mode') not in ('self','spot','full'):
                raise ValueError('review_mode 仅支持 self、spot、full')
            if stage == 'wiki':
                validate_blueprint(root,proposal.get('blueprint'))
                if 'sample_title' in proposal:
                    titles={title.strip() for item in proposal['blueprint']
                            for title in item.get('titles',[item['concept']])}
                    if not isinstance(proposal['sample_title'],str) or proposal['sample_title'] not in titles:
                        raise ValueError('样章标题必须对应计划发布的知识页')
            for field in FIELDS[stage]:
                value = proposal.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError('请补充 '+field)
                if field in OPTIONS and value not in OPTIONS[field]:
                    raise ValueError(str(OPTIONS[field]))
            import secrets
            if stage in rows:
                data['history'].append(dict(version=data['version'], rounds=rows.copy()))
            for key in list(FIELDS)[list(FIELDS).index(stage):]:
                rows.pop(key, None)
            rows[stage] = dict(proposal=proposal, revision=secrets.token_hex(12))
        elif action == 'confirm':
            current = status(data)
            if not revision or current.get('revision') != revision or current['stage'] != stage:
                raise ValueError('提案已变动，请重新展示当前版本')
            if reply != '确认本轮':
                raise ValueError('仅接受学生选择“确认本轮”。修改意见请重新提案。')
            rows[stage]['reply'] = reply.strip()
        else:
            raise ValueError('未知操作')
        records.write(root/'alignment.json', data)
        return status(data)


def require(root,book=None):
    data = state(root)
    current = status(data)
    if not current['ready']:
        raise ValueError('等待学生确认 '+current['stage']+'，见 references/alignment.md。保留草稿，勿代填。')
    items = data['rounds']['wiki']['proposal']['blueprint']
    validate_blueprint(root,items)
    if book is not None:
        allowed = {title.strip() for item in items for title in item.get('titles',[item['concept']])}
        old = root/'course.json'
        prior = {t['id']:t for t in records.load(old)['topics']} if old.exists() else {}
        for topic in book['topics']:
            if topic['title'].strip() not in allowed and topic != prior.get(topic['id']):
                raise ValueError('知识页不在已确认的蓝图中，请修改 wiki 提案：'+topic['title'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['status','handoff','propose','confirm'])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--stage', choices=FIELDS)
    parser.add_argument('--file', type=Path)
    parser.add_argument('--revision')
    parser.add_argument('--reply')
    args = parser.parse_args()
    try:
        if args.action == 'handoff':
            result = handoff(args.out)
        elif args.action == 'status':
            data = state(args.out)
            result = dict(status(data), rounds=data['rounds'])
        else:
            if not args.stage:
                parser.error('请指定 --stage')
            result = change(args.out, args.action, args.stage,
                            records.load(args.file) if args.file else None,
                            args.revision, args.reply)
        print(json.dumps(result, ensure_ascii=False))
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))
