"""Per-course source review. Only the host Agent decides semantic coverage."""
import argparse
import hashlib
from pathlib import Path
if __name__ == '__main__':
    import integrity
    integrity.guard()

import records

OPTIONS = {'granularity': ['精简','标准','细致','智能调整'],
           'scope': ['教师范围','考试与前置','全部资料','区分考试与拓展'],
           'depth': ['速记','教材','零基础','自适应']}


def digest(text):
    return hashlib.sha256(text.encode('utf8')).hexdigest()


def sync(root, preferences=None):
    with records.writing(root):
        manifest = records.load(root/'manifest.json')
        path = root/'wiki-plan.json'
        plan = records.load(path) if path.exists() else dict(preferences={}, sources={})
        for key, value in (preferences or {}).items():
            if value not in OPTIONS[key]:
                raise ValueError('未知偏好 '+key)
            if plan['preferences'].get(key) != value:
                for previous in plan['sources'].values():
                    previous.pop('inventory_complete', None)
                plan['preferences'][key] = value
        active = set()
        changed = []
        for row in manifest:
            name = row['source']
            active.add(name)
            item = plan['sources'].setdefault(name, dict(sections=[],history=[]))
            version = row.get('sha256')
            if not version or 'error' in row:
                item['state'] = '读取失败'
                continue
            if version != item.get('sha256'):
                if item.get('sha256'):
                    item['history'].append(dict(sha256=item['sha256'], sections=item['sections'],
                                                inventory_complete=item.get('inventory_complete', False)))
                item['inventory_complete'] = False
                item.update(sha256=version, sections=[], state='待核对')
                changed.append(name)
            item['state'] = '可读'
        for name,item in plan['sources'].items():
            if name not in active:
                item['state'] = '未找到'
        records.write(path,plan)
        return dict(file=str(path),changed=changed,preferences=plan['preferences'],
                    choices={k:v for k,v in OPTIONS.items() if not plan['preferences'].get(k)})


def record(root, source, version, location, status, targets, reason=''):
    if not location.strip() or status not in ('待核对','已核对','同源','跳过'):
        raise ValueError('请提供资料位置和核对状态')
    if status in ('同源','跳过') and not reason.strip():
        raise ValueError('请注明同源位置或跳过原因')
    with records.writing(root):
        path=root/'wiki-plan.json'
        plan=records.load(path)
        item=plan['sources'][source]
        row=next((x for x in records.load(root/'manifest.json') if x['source']==source),None)
        if not version or not row or 'error' in row or item.get('state')!='可读' or item.get('sha256')!=version or row.get('sha256')!=version:
            raise ValueError('资料已变化，请先同步并重新核对')
        topics={t['id']:t for t in records.load(root/'course.json')['topics']} if targets else {}
        if status=='已核对' and not targets:
            raise ValueError('已核对条目需要知识页')
        entry=dict(location=location,status=status,reason=reason,
                   targets={k:digest(topics[k]['body']) for k in targets})
        sections=item['sections']
        for i,old in enumerate(sections):
            if old['location']==location:
                sections[i]=entry
                break
        else:
            sections.append(entry)
            item['inventory_complete'] = False
        records.write(path,plan)
        return entry


def confirm(root, source, version, locations):
    """The Agent supplies the full ordered inventory independently from the source."""
    with records.writing(root):
        path = root/'wiki-plan.json'
        plan = records.load(path)
        item = plan['sources'].get(source)
        row = next((x for x in records.load(root/'manifest.json') if x['source']==source), None)
        if (not version or not item or not row or 'error' in row or item.get('state')!='可读'
                or item.get('sha256')!=version or row.get('sha256')!=version):
            raise ValueError('资料已变化，请先同步并重新核对')
        registered = [s['location'] for s in item['sections']]
        if not locations or len(set(locations))!=len(locations) or sorted(locations)!=sorted(registered):
            raise ValueError('请逐项核对完整目录与登记位置')
        item['inventory_complete'] = True
        records.write(path, plan)
        return dict(source=source, locations=len(locations), inventory_complete=True)


def reverse(manifest, topics, plan):
    import re
    from collections import defaultdict
    refs = defaultdict(set)
    for tid, topic in topics.items():
        evidence_map = topic.get('evidence')
        if not isinstance(evidence_map, dict):
            continue
        for evidence in evidence_map.values():
            if not isinstance(evidence,dict):
                continue
            for ref in evidence.get('refs', []):
                refs[ref.get('source'), ref.get('sha256'), ref.get('page')].add(tid)
    result = dict(units=0, cited=0, exceptions=0, review=[], unavailable=[])
    for name, row in manifest.items():
        units = row.get('units')
        if not isinstance(units, int) or units < 1 or 'error' in row or not row.get('sha256'):
            result['unavailable'].append(name)
            continue
        item = plan['sources'].get(name, {})
        indexed = defaultdict(list)
        if item.get('sha256') == row['sha256']:
            for section in item['sections']:
                match = re.fullmatch(r'第(\d+)页', section['location'].strip())
                if match:
                    indexed[int(match[1])].append(section)
        result['units'] += units
        for page in range(1, units + 1):
            hits = refs[name,row['sha256'],page]
            sections = indexed[page]
            if hits:
                result['cited'] += 1
            if sections and all(s.get('status') in ('同源','跳过') and
                                s.get('reason','').strip() for s in sections):
                result['exceptions'] += 1
                if not hits:
                    continue
                reason = '豁免页有引用'
            elif not hits:
                reason = '缺少当前版本逐页引用'
            elif sections and any(s.get('status') == '已核对' and
                                   set(s.get('targets',{})) - hits for s in sections):
                reason = '登记落点缺少本页引用'
            else:
                continue
            result['review'].append(dict(source=name,page=page,reason=reason,topics=sorted(hits)))
    return result


def report(root):
    plan = records.load(root/'wiki-plan.json')
    manifest = {x['source']:x for x in records.load(root/'manifest.json')}
    book = records.load(root/'course.json') if (root/'course.json').exists() else {'topics':[]}
    topics = {t['id']:t for t in book['topics']}
    gaps = []
    if not manifest:
        gaps.append('无资料')
    for k, choices in OPTIONS.items():
        if plan['preferences'].get(k) not in choices:
            gaps.append('待确认 '+k)
    for name in sorted(set(manifest) | set(plan['sources'])):
        row = manifest.get(name)
        item = plan['sources'].get(name)
        if not row or not item or 'error' in row or item.get('state')!='可读' or row.get('sha256')!=item.get('sha256'):
            gaps.append(name+' · 资料变动或不可读，请重新同步')
            continue
        if not item['sections']:
            gaps.append(name+' · 未登记章节')
        if not item.get('inventory_complete'):
            gaps.append(name+' · 完整目录待确认')
        for section in item['sections']:
            label = name+' · '+section['location']
            if not section['location'].strip():
                gaps.append(name+' · 缺少定位')
            if section.get('status') in ('同源','跳过') and section.get('reason','').strip():
                continue
            if section.get('status')!='已核对' or not section.get('targets'):
                gaps.append(label+' · 待核对')
                continue
            for tid, version in section['targets'].items():
                if tid not in topics or digest(topics[tid]['body'])!=version:
                    gaps.append(label+' · 需复核 '+tid)
    return dict(ok=not gaps,sources=len(manifest),gaps=gaps,reverse=reverse(manifest,topics,plan))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['sync','report','record','confirm'])
    parser.add_argument('--locations',nargs='+')
    for flag in ('source','sha256','location','status','reason'):
        parser.add_argument('--'+flag,default='')
    parser.add_argument('--topics',nargs='*',default=[])
    parser.add_argument('--out',type=Path,required=True)
    for key,choices in OPTIONS.items():
        parser.add_argument('--'+key,choices=choices)
    args=parser.parse_args()
    import json
    try:
        if args.action=='record':
            result=record(args.out,args.source,args.sha256,args.location,args.status,args.topics,args.reason)
        elif args.action=='confirm':
            result=confirm(args.out,args.source,args.sha256,args.locations)
        elif args.action=='sync':
            result=sync(args.out,{k:getattr(args,k) for k in OPTIONS if getattr(args,k)})
        else:
            result=report(args.out)
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
        result=dict(ok=False,error=str(exc))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(0 if result.get('ok',True) else 1)
