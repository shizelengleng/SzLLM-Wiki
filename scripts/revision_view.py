"""Local course review. Render diffs as escaped text, never as course HTML."""
import difflib
import json
import re
from html import escape as esc
from pathlib import Path
import course_revision as revision
import source_changes
import records
import views


def signature(root, raw):
    import hashlib
    files = [root/'manifest.json',root/'course.json',*(root/'history/course-revisions').glob('*.json')]
    if not raw.is_dir():
        raise ValueError('资料目录不可用')
    files.extend(p for p in raw.rglob('*') if not p.is_symlink() and p.is_file())
    h = hashlib.sha256()
    for p in sorted(files):
        st = p.stat()
        h.update(repr((str(p),st.st_size,st.st_mtime_ns)).encode())
    return h.hexdigest()


def difference(change):
    def lines(side):
        for key,value in sorted(change[side].items()):
            if value!=change['after' if side=='before' else 'before'].get(key) or key not in change['after' if side=='before' else 'before']:
                yield key+'：'
                yield from (value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2)).splitlines()
    return esc('\n'.join(difflib.unified_diff(list(lines('before')),list(lines('after')),fromfile='当前基准',tofile='提议版本',lineterm='')))


def render(root, raw, token, notice=''):
    stamp=signature(root,raw)
    out=['<div class="practice"><a href="/journal?profile=1">‹ 学习档案</a><h1>课程修订</h1>',
         '<p role="status">'+esc(notice)+'</p>' if notice else '',
         f'<script src="/revision-watch.js" data-base="{stamp}" defer></script>',
         '<p id="changes" role="status"></p><section><h2>原始资料</h2>']
    changes=source_changes.scan(root,raw)
    names=dict(added='新增',removed='缺失',changed='内容变化',moved='疑似移动',ambiguous='位置待确认')
    for item in changes:
        out.append('<p>'+names[item['status']]+' · '+esc(item['source']))
        if item.get('candidates'): out.append(' → '+esc('、'.join(item['candidates'])))
        if item.get('topics'): out.append('<br>关联知识点：'+esc('、'.join(item['topics'])))
        out.append('</p>')
    if not changes:out.append('<p>文件与导入清单一致。</p>')
    out.append('</section><h2>修订提案</h2>')
    paths=[p for p in (root/'history/course-revisions').glob('*.json') if re.fullmatch('[a-f0-9]{64}',p.stem)]
    if not paths:out.append('<p>还没有提案。Agent 提交课程草稿后，可在这里逐项核对。</p>')
    for path in sorted(paths,key=lambda p:p.stat().st_mtime_ns,reverse=True):
        proposal=records.load(path)
        out.append('<section><h3>'+esc(proposal['reason'])+'</h3><p>依据：'+esc(proposal['evidence'])+' · 基准 '+esc(proposal['base'][:12])+'</p>')
        for key,c in proposal['changes'].items():
            status={'pending':'待审','applied':'已采纳','rejected':'已保留旧版','undone':'已撤回'}.get(c['status'],'已处理')
            impact=c['impact']
            out.append(f"""<details><summary>{esc(c['before']['title'])} · {status}</summary>
            <p>涉及 {len(impact['questions'])} 道题、{impact['notes']} 条笔记、{len(impact['attempts'])} 次作答</p>
            <pre style="white-space:pre-wrap;overflow-wrap:anywhere;max-height:48vh;overflow:auto">{difference(c)}</pre>""")
            actions={'pending':[('apply','采纳此项'),('reject','保留旧版')],'applied':[('undo','撤回此项')]}.get(c['status'],[])
            if actions:
                out.append('<form method="post" action="/revision">'+''.join(f'<input type="hidden" name="{k}" value="{esc(v)}">' for k,v in dict(token=token,key=path.stem,topic=key,base=stamp).items()))
                out.extend(f'<button name="action" value="{a}">{label}</button> ' for a,label in actions)
                out.append('</form>')
            out.append('</details>')
        out.append('</section>')
    return views.layout(''.join(out)+'</div>',studying=True)


def submit(root,raw,get):
    action=get('action')
    if action not in ('apply','reject','undo'):raise ValueError('请选择修订操作')
    if signature(root,raw)!=get('base'):return '资料或提案已变化，请重新核对。'
    if action=='apply' and any(get('topic') in item.get('topics',[]) for item in source_changes.scan(root,raw)):
        return '关联资料已变化，请先核对并更新导入清单。'
    result=revision.run(root,action,get('key'),[get('topic')])
    if result['conflicts']:return '该知识点或依赖已变化，本次未写入。'
    return '已更新此项。' if result['changed'] else '该项已处理。'


WATCH="""const base=document.currentScript.dataset.base;
const statusNode=document.getElementById('source-status')
async function updateLabel(){
 if(!document.hidden){
  try{
   const response=await fetch('/source-status',{cache:'no-store'})
   if(!response.ok)throw Error()
   statusNode.textContent=await response.text()
  }catch{statusNode.textContent=' · 暂无法检查'}
 }
}
async function check(){
 const node=document.getElementById('changes')
 try{
  if(!document.hidden){
   const r=await fetch('/revision-stamp',{cache:'no-store'})
   if(!r.ok)throw Error()
   if(await r.text()!==base){
    node.textContent='资料或课程已更新。'
    const a=document.createElement('a');a.href=location.href;a.textContent='重新核对';node.append(a);return
   }
   node.textContent=''
  }
 }catch{node.textContent='暂时无法检查更新。'}
 setTimeout(check,15000)
}
if(statusNode){
 setInterval(updateLabel,10000)
 document.addEventListener('visibilitychange',updateLabel)
}else setTimeout(check,15000)"""
