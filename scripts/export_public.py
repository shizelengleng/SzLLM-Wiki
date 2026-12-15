"""Build a standalone public reader from a reviewed data structures course."""
import argparse
import json
import re
import shutil
from html import escape as e
from pathlib import Path
from urllib.parse import unquote

import knowledge

HERE = Path(__file__).resolve().parent
BOOKS = {'大话数据结构': '《大话数据结构》', 'hello-algo': '《Hello 算法》C 版',
         '数据结构复习纲要': '《数据结构复习纲要与习题集》', '算法与数据结构期末': '《算法与数据结构期末复习书》'}


def exercises(topic):
    rows = []
    for q in topic['questions']:
        if q['origin'] != 'AI生成' or q.get('request_id') or not q.get('options'):
            continue
        answers = set(q['answer'])
        opts = q['options']
        if not answers or not answers <= set(opts) or len(opts) != len(set(opts)):
            raise ValueError(q['id'])
        kind = 'checkbox' if len(answers) > 1 else 'radio'
        fields = ''.join(f'<label><input type="{kind}" name="opt" data-key="{int(o in answers)}">{e(o)}</label>' for o in opts)
        title = '多选' if kind == 'checkbox' else '单选'
        rows.append(f'<form><strong>{len(rows)+1} · {title}　{e(q["stem"])}</strong>{fields}'
                    f'<button>核对答案</button><output aria-live="polite"></output>'
                    f'<div hidden>参考答案　{e("、".join(q["answer"]))}<p>{e(q["explain"])}</p></div></form>')
    return rows


def lesson(topic):
    refs, marks = [], {}
    for i, (key, item) in enumerate(topic['evidence'].items(), 1):
        marks[key] = f'<a href="#ref-{i}"><sup>[{i}]</sup></a>'
        sources = []
        for ref in item['refs']:
            name = next(v for k, v in BOOKS.items() if ref['source'].startswith(k))
            unit = '文本分段' if ref['source'].endswith('.txt') else '页码'
            sources.append(f'{name} {unit} {int(ref["page"])}')
        refs.append(f'<li id="ref-{i}">{e(item["kind"])}　{"、".join(sources)}</li>')
    body = knowledge.outline(knowledge.loop_colors(knowledge.render(topic['body'].replace('（hello-algo_1.3.0_zh_c.txt）', '（1.3.0）'), marks)))
    body = re.sub(r'/study\?topic=([a-z0-9-]+)', r'/\1/', body)
    return body + '<h2>参考资料</h2><ol>' + ''.join(refs) + '</ol>'


def build(course, out):
    topics = json.loads(course.read_text('utf8'))['topics']
    titles = {t['id']: e(t['title']) for t in topics}
    if len(titles) != len(topics) or not all(re.fullmatch('[a-z0-9-]+', k) for k in titles):
        raise ValueError('主题标识重复或不合法')

    def link(k):
        return f'<a href="/{k}/">{titles[k]}</a>'

    pages, chapters, total = {}, {}, 0
    for i, t in enumerate(topics):
        k = t['id']
        chapter = e(t['chapter'])
        chapters.setdefault(chapter, []).append(link(k))
        quiz = exercises(t)
        total += len(quiz)
        more = ''.join(link(x) for x in t['links'])
        jump = f'<a href="#quiz">随堂练习 · {len(quiz)}</a>' if quiz else ''
        page = f'<small>{chapter}　{jump}</small><h1>{titles[k]}</h1>' + lesson(t)
        if more:
            page += '<h2>关联知识点</h2><nav>' + more + '</nav>'
        if quiz:
            page += '<h2 id="quiz">随堂练习</h2>AI 生成 · 仅在本页核对答案' + ''.join(quiz)
        if i+1 < len(topics):
            page += '<footer>下一节　' + link(topics[i+1]['id']) + '</footer>'
        pages[f'/{k}/'] = (titles[k], page)

    index = f'<small>公开课程　/　{len(chapters)} 章　{len(topics)} 节　{total} 道自测题</small><h1>数据结构与算法</h1>'
    pages['/'] = ('数据结构与算法', index + '<section>' + ''.join(
        f'<article><h2>{ch}</h2><nav>{"".join(items)}</nav></article>' for ch, items in chapters.items()) + '</section>')
    for path, (title, body) in pages.items():
        if re.search(r'(?i)[a-z]:[\\/]|localhost|127\.0\.0\.1|z-library|\.docx|\.txt|\.pdf|\[@|<script', body):
            raise ValueError(path)
        for href in re.findall('href="([^"]*)"', body):
            dest, _, anchor = unquote(href).partition('#')
            if (dest or path) not in pages or (anchor and f'id="{anchor}"' not in pages[dest or path][1]):
                raise ValueError((path, href))
    out.mkdir(parents=True, exist_ok=False)
    for path, (title, body) in pages.items():
        folder = out / path.strip('/')
        folder.mkdir(exist_ok=True)
        (folder/'index.html').write_text(f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · SzLLM-Wiki</title>
<link rel="icon" href="/icon.png"><link rel="stylesheet" href="/reader.css"><script defer src="/quiz.js"></script>
<header><a href="/"><img src="/icon.png" width="32" alt=""> SzLLM-Wiki　/　课程目录</a></header>
<main class="reading">{body}</main></html>""", 'utf8')
    shutil.copy(HERE.parent/'connector/icon128.png', out/'icon.png')
    shutil.copy(HERE/'quiz.js', out)
    colors = '\n'.join(line for line in (HERE/'paper.css').read_text('utf8').splitlines() if line.startswith('.reading #content') and 'loop-' in line)
    (out/'reader.css').write_text((HERE/'reader.css').read_text('utf8') + '\n' + colors, 'utf8')
    print(len(pages), 'pages,', total, 'questions')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for arg in ('course', 'out'):
        parser.add_argument('--' + arg, type=Path, required=True)
    build(**vars(parser.parse_args()))

