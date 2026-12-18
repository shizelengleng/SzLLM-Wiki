"""UTF-8 course files. Database access is confined to one-time legacy import."""
import json, os, re, tempfile, time, threading
from pathlib import Path
from contextlib import contextmanager, closing


def load(path):
    return json.loads(path.read_text('utf-8-sig'))


def save(path, text):
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf8', dir=path.parent, delete=False, suffix='.tmp') as f:
        temp=Path(f.name)
        try:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        except Exception:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def write(path, value):
    save(path, json.dumps(value,ensure_ascii=False,indent=2)+'\n')


mutex=threading.Lock()

@contextmanager
def writing(root, lock=mutex):
    root.mkdir(parents=True,exist_ok=True)
    with lock, (root/'.writing').open('a+b') as f:
        if f.tell()==0:
            f.write(b'0');f.flush()
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX)
        yield


def record_path(root,token):
    if not re.fullmatch('[0-9a-f]{32}',token): raise ValueError('作答编号无效')
    return root/'attempts'/(token+'.json')


def migrate(root):
    old=root/'practice.sqlite3'
    marker=root/'migration.json'
    if not old.exists() or marker.exists(): return
    import sqlite3
    with writing(root):
        if marker.exists():return
        with closing(sqlite3.connect(old.resolve().as_uri()+'?mode=ro',uri=True)) as con:
            con.row_factory=sqlite3.Row
            rows=[dict(r)|{'payload':json.loads(r['payload'])} for r in con.execute('select * from attempts order by created')]
        for row in rows:
            path=record_path(root,row['id'])
            if not path.exists():write(path,row)
            if load(path)!=row: raise ValueError('旧记录与文件冲突，已保留两份：'+path.name)
        write(marker,dict(backup=old.name,verified=len(rows),ids=[r['id'] for r in rows]))


def append(root,token,key,payload):
    migrate(root)
    with writing(root):
        path=record_path(root,token)
        if not path.exists():
            write(path,dict(id=token,question=key,created=time.time(),payload=payload,feedback=None,provider=None))
        elif load(path)['question']!=key:
            raise ValueError('作答编号冲突，刷新后重试')


def rows(root,kind):
    valid=[];issues=[]
    for path in sorted((root/kind).glob('*.json')):
        try:
            r=load(path)
            if not isinstance(r,dict) or r['id']!=path.stem or not re.fullmatch('[0-9a-f]{32}',path.stem): raise ValueError('文件名与编号不符')
            if kind=='attempts':
                p=r['payload']
                if not isinstance(r['created'],(int,float)) or not isinstance(r['question'],str):raise ValueError('编号或时间无效')
                for key in ['feedback','provider']:
                    if r[key] is not None and not isinstance(r[key],str):raise ValueError(key)
                if not isinstance(p['answer'],list) or not all(isinstance(x,str) for x in p['answer']):raise ValueError('答案无效')
                if p['result'] not in ('correct','wrong','review') or not isinstance(p['question']['stem'],str):raise ValueError('题目或结果无效')
                if not all(isinstance(x,str) for x in (p['note'],p['confidence'],p['question']['origin'],p.get('request',''))):raise ValueError('作答格式错误')
                if 'assisted' not in p:raise ValueError('缺少提示状态')
                if 'verdict' in r:
                    check_verdict(p,r['verdict'])
            elif r['status'] not in ('pending','published') or not all(isinstance(r[k],str) for k in ('topic','title','level','sha256')):
                raise ValueError('任务格式错误')
            valid.append(r)
        except (KeyError,ValueError,TypeError,OSError) as exc:
            issues.append(f'{kind}/{path.name} · {exc}')
    return valid,issues


def history(root):
    migrate(root)
    return sorted(rows(root,'attempts')[0],key=lambda r:r['created'])


def check_verdict(payload, verdict):
    if verdict not in ('correct','wrong') or payload['result']!='review' or 'parent' in payload:
        raise ValueError('复核结论只适用于尚无判分的原始作答')
    if verdict=='correct' and any(step['result']=='wrong' for step in payload.get('steps',[])):
        raise ValueError('已有小问判错，整题不能判为答对')


def effective_payload(row):
    payload = row['payload']
    return dict(payload,result=row['verdict']) if 'verdict' in row else payload


def reply(root,token,text,provider='Agent',*,verdict=None):
    if not text.strip():raise ValueError('讲评为空')
    migrate(root)
    with writing(root):
        path=record_path(root,token)
        if not path.exists():raise ValueError('任务不存在')
        r=load(path)
        if r['feedback'] is not None:raise ValueError('任务已处理')
        if verdict is not None:
            check_verdict(r['payload'],verdict)
            r['verdict']=verdict
        r.update(feedback=text.strip(),provider=provider)
        write(path,r)
