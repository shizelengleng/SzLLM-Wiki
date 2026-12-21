"""Read-only comparison: python scripts/source_changes.py COURSE RAW"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import records


def compare(manifest, current, topics=()):
    before = {r['source']:r['sha256'] for r in manifest}
    if len(before)!=len(manifest):
        raise ValueError('重复的资料路径，请先核对清单')
    impacts=defaultdict(set)
    for t in topics:
        refs=[t]+[r for block in t.get('evidence',{}).values() for r in block['refs']]
        for ref in refs:
            impacts[ref['source']].add(t['id'])
    added=set(current)-set(before)
    missing=set(before)-set(current)
    candidates=defaultdict(list)
    for name in sorted(added):
        candidates[current[name]].append(name)
    result=[]
    for name,sha in sorted(before.items()):
        if current.get(name)==sha:
            continue
        matches=candidates[sha] if name in missing else []
        status='changed' if name in current else 'removed'
        if matches:
            if len(matches)==1 and sum(before[p]==sha for p in missing)==1:
                status='moved'
                added.discard(matches[0])
            else:
                status='ambiguous'
        result.append(dict(source=name,status=status,base=sha,current=current.get(name),
                           candidates=matches,topics=sorted(impacts[name])))
    return result+[dict(source=n,status='added',current=current[n]) for n in sorted(added)]


def scan(root,raw):
    raw=raw.resolve(strict=True)
    if not raw.is_dir():
        raise ValueError('需要资料文件夹')
    current={}
    for p in raw.rglob('*'):
        if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(raw):
            continue
        stat=p.stat()
        with p.open('rb') as stream:
            digest=hashlib.file_digest(stream,'sha256').hexdigest()
        if stat.st_mtime_ns!=p.stat().st_mtime_ns or stat.st_size!=p.stat().st_size:
            raise ValueError('读取时资料发生变化，请重试')
        current[p.relative_to(raw).as_posix()]=digest
    return compare(records.load(root/'manifest.json'),current,records.load(root/'course.json')['topics'])


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('course',type=Path)
    parser.add_argument('raw',type=Path)
    args=parser.parse_args()
    print(json.dumps(scan(args.course,args.raw),ensure_ascii=False,indent=2))

class Monitor:
    """One read-only worker per hub. Cache metadata and digests, never file contents."""
    def __init__(self, courses, interval=30):
        import threading
        self.courses, self.interval = courses, interval
        self.stop = threading.Event()
        self.worker = threading.Thread(target=self.run, daemon=True, name='course-watch')
        self.labels, self.cache = {}, {}
        self.cycle = 0

    def start(self):
        self.worker.start()

    def close(self):
        self.stop.set()
        if self.worker.is_alive():
            self.worker.join(timeout=2)

    def label(self, scope, course):
        return self.labels.get((scope,course),' · 检查中')

    def check(self, course, previous):
        raw=course/'raw'
        if not raw.is_dir() or raw.is_symlink() or raw.resolve()!=course.resolve()/'raw':
            raise ValueError('资料目录不可用')
        manifest=records.load(course/'converted'/'manifest.json')
        cache={}
        for p in raw.rglob('*'):
            if self.stop.is_set():
                raise InterruptedError()
            if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(raw):
                continue
            name=p.relative_to(raw).as_posix()
            def stamp():
                s=p.stat()
                return s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_ino
            key=stamp()
            if name in previous and previous[name][0]==key:
                cache[name]=previous[name]
                continue
            h=hashlib.sha256()
            with p.open('rb') as stream:
                while block:=stream.read(1024*1024):
                    if self.stop.is_set():
                        raise InterruptedError()
                    h.update(block)
            if key!=stamp():
                raise ValueError('文件变化中')
            cache[name]=(key,h.hexdigest())
        count=len(compare(manifest,{n:v[1] for n,v in cache.items()}))
        return cache, (' · %d 项资料变化'%count if count else '')

    def poll(self):
        labels,cache={},{}
        for key in self.courses():
            if self.stop.is_set():
                return
            try:
                cache[key],labels[key]=self.check(key[1],self.cache.get(key,{}) if self.cycle%120 else {})
            except (OSError, ValueError, KeyError, TypeError, RuntimeError):
                labels[key]=' · 暂无法检查'
        self.labels,self.cache=labels,cache
        self.cycle+=1

    def run(self):
        while not self.stop.is_set():
            try:
                self.poll()
            except (OSError, ValueError, KeyError, TypeError, RuntimeError):
                self.labels={k:' · 暂无法检查' for k in self.labels}
            self.stop.wait(self.interval)
