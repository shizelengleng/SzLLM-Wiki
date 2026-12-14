from pathlib import Path
from collections import Counter
import json, shutil
from pages import IMAGES
from optional_env import GROUPS, available

FORMATS = {'.md':(),'.txt':(),'.pdf':('pdf',),'.docx':('word',),'.pptx':('slides',),'.doc':('pdf','filee'),'.ppt':('pdf','filee'),**dict.fromkeys(IMAGES,('image','pdf'))}


def sources(raw):
    for src in sorted(raw.rglob('*')):
        if src.is_file() and not src.name.startswith('~$') and src.resolve().is_relative_to(raw):
            yield src


def entries(raw):
    from workspace import roots
    seen=set()
    for prefix,folder in roots(raw):
        for src in sources(folder):
            key=prefix+src.relative_to(folder).as_posix()
            if key in seen:raise ValueError('资料名称冲突：'+key)
            seen.add(key)
            yield src,key,prefix


def plan(raw):
    counts=Counter(p.suffix.lower() for p,_,_ in entries(raw.resolve()))
    ready={k:available(k) for k in GROUPS}
    ready['filee']=bool(shutil.which('filee') or shutil.which('filee-cli'))
    return [dict(ext=ext,count=n,supported=ext in FORMATS,
                 missing=[k for k in FORMATS.get(ext,()) if not ready[k]]) for ext,n in sorted(counts.items())]


def search(root,records,query):
    needle=query.strip().lower()
    if not needle: return
    for i,r in enumerate(records):
        if 'folder' not in r: continue
        path=(root/r['folder']/'blocks.jsonl').resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file(): continue
        with path.open(encoding='utf8') as f:
            for row in map(json.loads,f):
                text=row['text']
                pos=text.lower().find(needle)
                if pos>=0:
                    yield dict(index=i,source=r['source'],number=row['number'],kind=row['kind'],snippet=text[max(0,pos-42):pos+len(needle)+64])
