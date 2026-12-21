"""python scripts/course_revision.py ROOT propose draft.json --reason WHY --evidence REF
ROOT show ID | apply ID TOPIC ... | undo ID TOPIC ... | reject ID TOPIC ...
ROOT recover | grades ATTEMPT | regrade ATTEMPT correct|wrong --reason WHY
Draft is a complete course with existing topic IDs; unselected items stay pending.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import alignment
import knowledge as kb
import records as db
import study


def digest(value):
    return hashlib.sha256(study.encode(value).encode()).hexdigest()


def topics(book):
    return {t['id']: t for t in book['topics']}


def deps(root, t, catalog, manifest):
    refs = [t] + [r for e in t.get('evidence', {}).values() for r in e['refs']]
    keys = {(r['source'], r['sha256']) for r in refs}
    return digest({
        'sources': [r for r in manifest if (r['source'], r.get('sha256')) in keys],
        'links': {i: [catalog.get(i)]
                  for i in t.get('links', {})},
    })


def propose(root, book, draft, reason, evidence, attempts):
    if not reason.strip() or not evidence.strip():
        raise ValueError('需要理由和来源证据')
    old, new = topics(book), topics(draft)
    if (list(old) != list(new) or len(new) != len(draft['topics'])
            or dict(draft, topics=[]) != dict(book, topics=[])):
        raise ValueError('仅接受原知识点修订，拆分合并或课程结构变化需另行确认')
    manifest = db.load(root/'manifest.json')
    changes = {}
    for i, t in old.items():
        target = new[i]
        if target == t:
            continue
        if target.get('version_body') != t.get('version_body') or ('preview' in t and 'preview' not in target):
            raise ValueError('不可改写版本标识或隐式删除预览')
        ids = sorted({q['id'] for x in (t, target) for q in x['questions']})
        changes[i] = dict(before=t, after=target, status='pending',
                          dependency=[deps(root, x, old, manifest) for x in (t, target)],
                          impact=dict(questions=ids, card='card' in t or 'card' in target,
                                      notes=len(kb.state(root, t)[1]['notes']),
                                      attempts=[r['id'] for r in attempts if r['payload']['question'].get('id') in ids]))
    if not changes:
        raise ValueError('无差异')
    return dict(base=digest(book), reason=reason, evidence=evidence, changes=changes, batches=[])


def recover(root, folder):
    journal = folder/'pending.json'
    if not journal.exists():
        return
    job = db.load(journal)
    current = digest(db.load(root/'course.json'))
    if current == job['after']:
        db.write(folder/(job['id']+'.json'), job['proposal'])
    elif current == job['before']:
        # Only restore files still matching our own generated output.
        for name, old, generated in job['files']:
            path = root/name
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError('恢复路径越界')
            actual = path.read_text('utf8') if path.exists() else None
            if actual == old:
                continue
            if actual != generated:
                raise ValueError('恢复冲突，需人工核对 '+name)
            if old is None:
                path.unlink()
            else:
                db.save(path, old)
    else:
        raise ValueError('中断后课程已变更，需人工核对')
    journal.unlink()


def publish(root, folder, book, updated, proposal):
    alignment.require(root, updated)
    files = []

    def snapshot(path, generated):
        old = path.read_text('utf8') if path.exists() else None
        if old != generated:
            files.append([str(path.relative_to(root)), old, generated])

    index = ['# '+updated['title']]
    for t in updated['topics']:
        page = kb.topicfile(root, t)
        if not page.exists() or t != topics(book)[t['id']]:
            snapshot(page, kb.document(t, t['body']))
        index.append(f"- [{t['title']}](topics/{t['id']}.md)")
    snapshot(root/'wiki/index.md', '\n\n'.join(index)+'\n')
    snapshot(root/'history/course.previous.json', json.dumps(book, ensure_ascii=False, indent=2)+'\n')
    job = dict(before=digest(book), after=digest(updated), files=files,
               proposal=proposal, id=proposal['id'])
    db.write(folder/'pending.json', job)

    def verify(candidate):
        if digest(candidate) != job['after'] or digest(db.load(root/'course.json')) != job['before']:
            raise ValueError('发布基准变化')

    try:
        study._publish_checked(root, updated, verify)
    except Exception:
        recover(root, folder)
        raise
    recover(root, folder)


def run(root, action, key='', selected=(), reason='', evidence=''):
    bookfile = root/'course.json'
    if not bookfile.is_file():
        raise ValueError('需要已发布课程目录')
    folder = root/'history/course-revisions'
    with db.writing(root):
        recover(root, folder)
        if action == 'recover':
            return {'recovered': True}
        book = db.load(bookfile)
        attempts, issues = db.rows(root, 'attempts')
        if issues:
            raise ValueError(str(issues))
        if action in ('grades', 'regrade'):
            row = next((r for r in attempts if r['id'] == key and 'parent' not in r['payload']), None)
            if not row:
                raise ValueError('原作答不存在')
            path = folder/'grades'/(key+'.json')
            grades = db.load(path) if path.exists() else dict(original=db.effective_payload(row)['result'],
                                                              question=row['question'], history=[])
            if action == 'regrade':
                if len(selected) != 1 or selected[0] not in ('correct','wrong') or not reason.strip():
                    raise ValueError('需要判定和理由')
                entry = dict(result=selected[0], reason=reason)
                if grades['history'][-1:] != [entry]:
                    grades['history'].append(entry)
                    db.write(path, grades)
            return grades
        if action == 'propose':
            p = propose(root, book, db.load(Path(key)), reason, evidence, attempts)
            key = p['id'] = digest(p)
            path = folder/(key+'.json')
            if not path.exists():
                db.write(path, p)
            return db.load(path)
        if len(key) != 64 or not all(c in '0123456789abcdef' for c in key):
            raise ValueError('提案编号无效')
        path = folder/(key+'.json')
        p = db.load(path)
        if action == 'show':
            return p
        if action not in ('apply','undo','reject') or not selected or set(selected)-p['changes'].keys():
            raise ValueError('请明确选择提案中的知识点 ID')
        updated = copy.deepcopy(book)
        current = topics(book)
        manifest = db.load(root/'manifest.json')
        reverse = action == 'undo'
        done, conflicts = [], []
        for i in dict.fromkeys(selected):
            c = p['changes'][i]
            if c['status'] != ('applied' if reverse else 'pending'):
                continue
            if action == 'reject':
                c['status'] = 'rejected'
                done.append(i)
                continue
            src, dst = ('after','before') if reverse else ('before','after')
            t = current.get(i)
            if (t != c[src] or kb.read(root,t) != t['body'].strip() or kb.state(root,t)[1]['locks']
                    or c['dependency'] != [deps(root,c[k],current,manifest) for k in ('before','after')]):
                conflicts.append(i)
                continue
            candidate = copy.deepcopy(updated)
            candidate['topics'] = [copy.deepcopy(c[dst]) if x['id']==i else x for x in candidate['topics']]
            try:
                study.validate(candidate, manifest)
                kb.check_quotes(root, c[dst], manifest)
                active = {k for k,_,_ in study.items(candidate)}
                protected = {r['question'] for r in attempts}
                protected.update(k for k,_,q in study.items(book) if q.get('request_id'))
                if any(k in protected-active for k,_,_ in study.items(book)):
                    raise ValueError('已有作答')
            except ValueError:
                conflicts.append(i)
                continue
            updated = candidate
            c['status'] = 'undone' if reverse else 'applied'
            done.append(i)
        if done:
            if action == 'apply':
                for i in done:
                    c = p['changes'][i]
                    c['dependency'] = [deps(root,c[k],topics(updated),manifest) for k in ('before','after')]
            p['batches'].append(dict(action=action, ids=done, before=digest(book), after=digest(updated)))
            if action == 'reject':
                db.write(path,p)
            else:
                publish(root,folder,book,updated,p)
        return dict(changed=done, conflicts=conflicts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('root', type=Path)
    parser.add_argument('action', choices='propose show apply undo reject recover grades regrade'.split())
    parser.add_argument('key', nargs='?', default='')
    parser.add_argument('selected', nargs='*')
    parser.add_argument('--reason', default='')
    parser.add_argument('--evidence', default='')
    try:
        result = run(**vars(parser.parse_args()))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if result.get('conflicts'):
            raise SystemExit(2)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))