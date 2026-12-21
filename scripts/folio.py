from pathlib import Path
from html import escape
import re
from urllib.parse import urlencode


def boundaries(text, size=3500):
    offsets = [0]
    while len(text) - offsets[-1] > size:
        start = offsets[-1]
        split = text.rfind('\n', start + size // 2, start + size)
        offsets.append(split + 1 if split >= 0 else start + size)
    return offsets


def render(text, unit, params, text_mode=False):
    text = text.replace('\r\n','\n').replace('\r','\n')
    offsets = boundaries(text)
    keyword = params.get('q', [''])[0].strip()[:160]
    matches = list(re.finditer(re.escape(keyword), text, re.I)) if keyword else []
    hit = int(params.get('hit', ['1'])[0]) - 1
    if matches and not 0 <= hit < len(matches):
        raise ValueError
    index = int(params.get('part', ['1'])[0]) - 1
    if matches:
        from bisect import bisect_right
        index = bisect_right(offsets, matches[hit].start()) - 1
    if not 0 <= index < len(offsets):
        raise ValueError
    start = offsets[index]
    end = offsets[index+1] if index+1 < len(offsets) else len(text)
    mode = {'view': 'text'} if text_mode else {}
    hidden = '<input type="hidden" name="view" value="text">' if text_mode else ''
    def link(label, **values):
        url = escape(urlencode(dict(n=unit, **mode, **values)))
        return f'<a href="?{url}#passage">{label}</a>'
    result = ''
    if matches:
        a, b = matches[hit].span()
        content = escape(text[start:a]) + '<mark id="passage">' + escape(text[a:b]) + '</mark>' + escape(text[b:end])
        result = f'{hit+1} / {len(matches)} 处'
        if hit:
            result += link('上一处', q=keyword, hit=hit)
        if hit+1 < len(matches):
            result += link('下一处', q=keyword, hit=hit+2)
    else:
        content = escape(text[start:end])
        if keyword:
            result = '本单元没有匹配内容'
    nav = link('上一段', part=index) if index else ''
    nav += f'<span>第 {index+1} / {len(offsets)} 段</span>'
    if index+1 < len(offsets):
        nav += link('下一段', part=index+2)
    if keyword:
        result += link('退出查找', part=index+1)
    jump=''
    if len(offsets)>1:
        jump=(f'<form class="segment-jump">{hidden}<input type="hidden" name="n" value="{unit}">'
              f'<input aria-label="目标段号" type="number" name="part" min="1" max="{len(offsets)}" '
              f'value="{index+1}" required><button>跳转到段落</button></form>')
    anchor = '' if matches else ' id="passage"'
    return f'''<div class="folio" data-part="{index+1}"><form class="folioBar">{hidden}<input type="hidden" name="n" value="{unit}"><input type="search" name="q" maxlength="160" aria-label="查找文本" placeholder="查找文本" value="{escape(keyword)}"><button>查找</button>{result}</form>
    <div class="folioBar"{anchor}>{nav}{jump}</div><div class="folioBody" data-start="{start}">{content}</div><div class="folioBar">{nav}</div></div>'''


def remember(root, data):
    import records
    doc = data.get('document')
    if not isinstance(doc,str) or not re.fullmatch('[a-f0-9]{64}',doc):
        raise ValueError('资料编号无效')
    for field in ('unit','part','scroll'):
        if type(data.get(field)) is not int or not (0 if field=='scroll' else 1) <= data[field] <= 10000000:
            raise ValueError('阅读位置无效')
    with records.writing(root):
        item = next((r for r in records.load(root/'manifest.json') if r.get('sha256')==doc),None)
        physical = data.get('physical') is True
        if not item or (not physical and data['unit'] > item['units']):
            raise ValueError('资料已变化')
        records.write(root/'positions'/(doc+'.json'),dict(unit=data['unit'],part=data['part'],scroll=data['scroll'],physical=physical,text_view=data.get('text_view') is True))
    return dict(saved=True)


def resume(root,item,index):
    import records
    doc = item.get('sha256','')
    if not re.fullmatch('[a-f0-9]{64}',doc):
        return ''
    try:
        saved = records.load(root/'positions'/(doc+'.json'))
        n, part = saved['unit'], saved['part']
        params = dict(n=n,part=part,restore=saved['scroll'])
        if saved.get('text_view'):
            params['view']='text'
        if saved['physical']:
            params['physical']=1
        label = f'第 {part} 段' if part > 1 else f'第 {n} 页'
        return f' · <a href="/read/{index}?{escape(urlencode(params))}">继续阅读 · {escape(label)}</a>'
    except (OSError,ValueError,KeyError,TypeError):
        return ''


def study_copy(root, data):
    import records
    import json
    from uuid import uuid4
    doc, unit = data.get('document'), data.get('unit')
    if not isinstance(doc,str) or not re.fullmatch('[a-f0-9]{64}',doc) or type(unit)!=int:
        raise ValueError('资料编号无效')
    with records.writing(root):
        item = next((r for r in records.load(root/'manifest.json') if r.get('sha256')==doc),None)
        if not item or not 1 <= unit <= item['units']:
            raise ValueError('请重新打开资料')
        folder = root/'copies'/doc/str(unit)
        current = folder/'current.json'
        if current.exists():
            state = records.load(current)
        else:
            path = (root/item['folder']/'blocks.jsonl').resolve()
            if not path.is_relative_to(root.resolve()):
                raise ValueError('资料路径无效')
            with path.open(encoding='utf8') as stream:
                text = next((json.loads(line)['text'] for i,line in enumerate(stream,1) if i==unit),None)
            if text is None:
                raise ValueError('没有对应文本')
            state = dict(version=0,text=text)
        if 'text' not in data:
            if 'revision' in data:
                revision = data['revision']
                if type(revision) is not int or not 0 <= revision < state['version']:
                    raise ValueError('历史版本不存在')
                return dict(text=(folder/'history'/f'{revision}.md').read_text('utf8'))
            if 'draft' in data:
                draft = data['draft']
                if not isinstance(draft,str) or not re.fullmatch(r'[a-f0-9]{32}\.md', draft):
                    raise ValueError('草稿编号无效')
                return dict(text=(folder/'drafts'/draft).read_text('utf8'))
            return dict(state, drafts=sorted(f.name for f in (folder/'drafts').glob('*.md')))
        text = data['text']
        if not isinstance(text,str) or len(text)>1400000:
            raise ValueError('副本内容过长')
        if data.get('version') != state['version']:
            draft = uuid4().hex+'.md'
            records.save(folder/'drafts'/draft,text)
            return dict(error='其他窗口已更新。当前内容已另存草稿 '+draft)
        records.save(folder/'history'/f"{state['version']}.md",state['text'])
        updated = dict(version=state['version']+1,text=text)
        records.write(current,updated)
        return dict(version=updated['version'])


def margins(root, data):
    import records
    from uuid import uuid4
    doc, unit = data.get('document'), data.get('unit')
    if not isinstance(doc,str) or not re.fullmatch('[a-f0-9]{64}',doc) or type(unit)!=int:
        raise ValueError('资料编号无效')
    with records.writing(root):
        if not any(r.get('sha256')==doc and 1<=unit<=r['units'] for r in records.load(root/'manifest.json')):
            raise ValueError('资料已变化')
        path = root/'margins'/doc/f'{unit}.json'
        notes = records.load(path) if path.exists() else []
        if data.get('action') == 'delete':
            note = next((x for x in notes if x['id'] == data.get('id')), None)
            if not note or note['version'] != data.get('version'):
                raise ValueError('批注已变化，请刷新后重新确认')
            notes.remove(note)
            records.write(path, notes)
            return dict(notes=notes)
        if 'comment' not in data:
            return dict(notes=notes)
        comment = data['comment']
        if not isinstance(comment,str) or len(comment)>4000:
            raise ValueError('批注最多 4000 字')
        if data.get('id'):
            note = next((x for x in notes if x['id']==data['id']),None)
            if not note or note['version']!=data.get('version'):
                raise ValueError('批注已更新，请复制当前文字后刷新')
            note.update(comment=comment,version=note['version']+1)
        elif 'rect' in data:
            rect = data['rect']
            if (not isinstance(rect,list) or len(rect)!=4 or
                    not all(type(v) in (int,float) and 0<=v<=1 for v in rect) or
                    not (rect[0]<rect[2] and rect[1]<rect[3])):
                raise ValueError('请在原页内重新框选')
            notes.append(dict(id=uuid4().hex,rect=rect,comment=comment,version=1))
        else:
            start, quote = data.get('start'),data.get('quote')
            if type(start)!=int or start<0 or not isinstance(quote,str) or not 1<=len(quote)<=4000:
                raise ValueError('请选择不超过 4000 字的正文')
            import json
            item = next(r for r in records.load(root/'manifest.json') if r['sha256']==doc)
            blocks=(root/item['folder']/'blocks.jsonl').resolve()
            if not blocks.is_relative_to(root.resolve()):raise ValueError('资料路径无效')
            with blocks.open(encoding='utf8') as stream:
                text=next((json.loads(line)['text'] for i,line in enumerate(stream,1) if i==unit),'').replace('\r\n','\n').replace('\r','\n')
            end=start+len(quote)
            if text[start:end]!=quote:raise ValueError('选区与原文不符，请重新选择')
            if any(start<x['start']+len(x['quote']) and end>x['start'] for x in notes if 'start' in x):
                raise ValueError('选区已有高亮，点击它即可编辑')
            notes.append(dict(id=uuid4().hex,start=start,quote=quote,before=text[max(0,start-32):start],after=text[end:end+32],comment=comment,version=1))
        records.write(path,notes)
        return dict(notes=notes)


def register_pair(root, pdf, transcript):
    """Register two existing entries using their full catalogue names."""
    import records
    with records.writing(root):
        items = records.load(root / 'manifest.json')
        available = {r['source'] for r in items if r.get('units') and not r.get('error')}
        if pdf not in available or Path(pdf).suffix.lower() != '.pdf':
            raise ValueError('请选择已经导入的 PDF')
        if transcript not in available or Path(transcript).suffix.lower() not in {'.txt', '.md', '.markdown'}:
            raise ValueError('请选择已经导入的 TXT 或 Markdown')
        path = root / 'document-pairs.json'
        pairs = records.load(path) if path.exists() else {}
        if any(source != pdf and text == transcript for source, text in pairs.items()):
            raise ValueError('此文本已关联另一份 PDF')
        pairs[pdf] = transcript
        records.write(path, pairs)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='关联已经入库的 PDF 和完整转换文本')
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--pdf', required=True)
    parser.add_argument('--text', required=True)
    args = parser.parse_args()
    try:
        register_pair(args.out, args.pdf, args.text)
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')
