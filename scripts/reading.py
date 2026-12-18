"""Reader navigation using course-authored terms and rendered section ids."""
import re
from html import escape, unescape
from functools import lru_cache
import records


def glossary(root, topics):
    try:
        terms = records.load(root/'wiki'/'terms.json')
    except (OSError, ValueError):
        terms = {}
    ids = {t['id'] for t in topics if t.get('summary') or t.get('preview')}
    owners = {}
    for topic in topics:
        for name in topic.get('preview', {}).get('aliases', []):
            owners.setdefault(name, set()).add(topic['id'])
    auto = {name: next(iter(keys)) for name, keys in owners.items() if len(keys)==1}
    if isinstance(terms, dict):
        auto.update({k:v for k,v in terms.items() if isinstance(v,str) and v in ids})
    terms = auto
    return {word: dest for word, dest in terms.items()
            if 2 <= len(word) <= 40 and word == word.strip()
            and isinstance(dest, str) and dest in ids and re.fullmatch('[a-z][a-z0-9-]*',dest)}


def link_terms(html, terms, current):
    """Only annotate ordinary paragraphs. Explicit links take priority."""
    if not terms:
        return html
    seen = {current, *re.findall(r'href="/study\?topic=([a-z0-9-]+)', html)}
    def literal(word):
        escaped = re.escape(word)
        if word.isascii():
            return r'(?<![A-Za-z0-9_])'+escaped+r'(?![A-Za-z0-9_])'
        return escaped
    matcher = re.compile('|'.join(literal(w) for w in sorted(terms, key=len, reverse=True)))
    def replace(match):
        key = terms[match[0]]
        if key in seen or len(seen) - initial >= 6:
            return match[0]
        seen.add(key)
        return f'<a href="/study?topic={key}">{match[0]}</a>'
    initial = len(seen)
    def paragraph(match):
        return re.sub(r'<(a|code|math|button|svg)\b[^>]*>.*?</\1>|<[^>]+>|&\w+;|[^<&]+',
                      lambda m: m[0] if m[0][0] in '<&' else matcher.sub(replace,m[0]),
                      match[0], flags=re.S)
    return re.sub(r'<p class="paragraph">.*?</p>',paragraph,html,flags=re.S)


@lru_cache(maxsize=192)
def passages(body):
    from knowledge import render, outline, CITE
    html = outline(render(CITE.sub('',body),{})).split('<div id="content">',1)[1]
    chunks = re.split(r'<h[23] id="(sec-[^"]+)"[^>]*>(.*?)</h[23]>',html,flags=re.S)
    def plain(s):
        return ' '.join(unescape(re.sub('<[^>]*>', ' ',s)).split())
    return [('', '', plain(chunks[0]))] + [
        (chunks[i],plain(chunks[i+1]),plain(chunks[i+2])) for i in range(1,len(chunks),3)]


def results(topics, read_body, query):
    needle = query.lower()
    def highlight(s):
        return ''.join('<mark>'+escape(w)+'</mark>' if i%2 else escape(w)
                       for i,w in enumerate(re.split('('+re.escape(query)+')',s,flags=re.I)))
    hits = []
    for topic in topics:
        title = topic['title']
        if needle in title.lower():
            priority, section, heading, text = 0, '', '', topic.get('summary') or passages(read_body(topic))[0][2]
        else:
            matches = [(1 if needle in h.lower() else 2,k,h,p)
                       for k,h,p in passages(read_body(topic)) if needle in (h+' '+p).lower()]
            if not matches:
                continue
            priority, section, heading, text = min(matches,key=lambda m:m[0])
        start = max(0,text.lower().find(needle)-28)
        stop = start+max(110,len(needle)+35)
        snippet = ('…' if start else '')+text[start:stop]+('…' if stop<len(text) else '')
        href = '/study?topic='+topic['id']+('#'+section if section else '')
        label = title+(' · '+heading if heading else '')
        hits.append((priority, f'<article><div><a href="{escape(href)}">{highlight(label)}</a>'
                     f'<small>{highlight(snippet)}</small></div></article>'))
    hits.sort(key=lambda pair:pair[0])
    return f'<h2>找到 {len(hits)} 个知识点</h2>'+''.join(row for _,row in hits)
