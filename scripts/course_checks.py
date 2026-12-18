"""Versioned inventory and terminology decisions. No inference from file names."""
import argparse
import json
from pathlib import Path

if __name__ == '__main__':
    import integrity
    integrity.guard()

import records
import alignment


def label(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError('名称、题号与说明必须为非空文本')
    return value.strip()


def report(root, data=None):
    version = alignment.state(root)['version']
    path = root/'course-checks.json'
    if data is None:
        data = records.load(path) if path.exists() else {'version':version}
    if not isinstance(data,dict) or data.get('version') != version:
        return dict(version=version,stale=True)
    sources = {r['source']:r['units'] for r in records.load(root/'manifest.json') if 'error' not in r}
    book = records.load(root/'course.json') if (root/'course.json').exists() else {}
    inventory = data.get('inventory',{})
    terms = data.get('terms',{})
    if not isinstance(inventory,dict) or not isinstance(terms,dict) or inventory.keys()-sources.keys():
        raise ValueError('核对 inventory、terms 与清单中的资料名')
    if data.keys()-{'version','inventory','terms'}:
        raise ValueError('未知核查字段')
    def location(row):
        if not isinstance(row,dict):
            raise ValueError('位置应为对象')
        name,page = row.get('source'),row.get('page')
        if not isinstance(name,str) or type(page)!=int or not 1<=page<=sources.get(name,0):
            raise ValueError('资料或页码无效')
        return name,page

    actual = {}
    for paper in book.get('papers',{}).values():
        for row in paper['entries']:
            if row['origin']!='原题':
                continue
            key=(paper['source'],row['page'],row['number'])
            pending=bool(row.get('pending'))
            actual[key]='pending' if pending else 'published'
            for ref in row.get('also_seen',[]):
                actual[ref['source'],ref['page'],ref['number']]='pending' if pending else 'additional'
    summary={}
    for name in sources:
        block=inventory.get(name,{})
        if not isinstance(block,dict) or not isinstance(block.get('items',[]),list):
            raise ValueError('逐份登记 items 数组')
        checked=block.get('checked',False)
        if type(checked)!=bool:
            raise ValueError('checked 需为布尔值')
        if checked:
            label(block.get('basis'))
        found=set()
        stats=dict(checked=checked,missing=[],skipped=[],pending=[],published=0,additional=0)
        for item in block.get('items',[]):
            if not isinstance(item,dict) or item.keys()-{'page','number','skip'}:
                raise ValueError('逐题登记 page、number 和可选 skip')
            key=(*location(dict(item,source=name)),label(item.get('number')))
            if key in found:
                raise ValueError('同页题号重复')
            found.add(key)
            state=actual.get(key,'missing')
            if 'skip' in item:
                label(item['skip'])
                if state!='missing':
                    raise ValueError('已登记题不可同时跳过')
                stats['skipped'].append(item)
            elif state in ('pending','missing'):
                stats[state].append(item)
            else:
                stats[state]+=1
        stats['unlisted']=[list(k[1:]) for k in actual if k[0]==name and k not in found]
        stats['expected']=len(found)
        summary[name]=stats
    conflicts=[]
    flags=[]
    for term,entry in terms.items():
        label(term)
        if not isinstance(entry,dict) or not isinstance(entry.get('refs'),list) or not entry['refs']:
            raise ValueError('术语需要可定位的依据')
        for ref in entry['refs']:
            location(ref)
            label(ref.get('statement'))
        if 'decision' not in entry:
            conflicts.append(term)
        else:
            label(entry['decision'])
        aliases=entry.get('check_forms',[])
        if not isinstance(aliases,list):
            raise ValueError('check_forms 应为数组')
        for form in aliases:
            label(form)
            for topic in book.get('topics',[]):
                if form in topic.get('body',''):
                    flags.append(dict(term=term,form=form,topic=topic['id']))
    return dict(version=version,stale=False,sources=summary,unresolved=conflicts,
                decisions={k:v['decision'] for k,v in terms.items() if 'decision' in v},
                review_forms=flags,unchecked=[n for n,v in summary.items() if not v['checked']],
                missing=sum(len(v['missing']) for v in summary.values()))


def update(root,data):
    with records.writing(root):
        result=report(root,data)
        if result['stale']:
            raise ValueError('请按当前清单版本核实资料')
        path=root/'course-checks.json'
        if path.exists():
            import hashlib
            key=hashlib.sha256(path.read_bytes()).hexdigest()
            records.write(root/'history'/('checks-'+key+'.json'),records.load(path))
        records.write(path,data)
        return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--file',type=Path)
    args=parser.parse_args()
    try:
        result=update(args.out,records.load(args.file)) if args.file else report(args.out)
        print(json.dumps(result,ensure_ascii=False))
    except (ValueError,TypeError,KeyError,OSError) as error:
        parser.error(str(error))
