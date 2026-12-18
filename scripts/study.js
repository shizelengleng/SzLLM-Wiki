// Keep the student's draft intact while the host agent writes its response.
const hint = document.querySelector('#hint');
if (hint) hint.addEventListener('toggle', () => {
  if (hint.open) document.querySelector('[name=assisted]').value = '1';
});
async function updateFeedback() {
  const pending = [...document.querySelectorAll('[data-waiting]')];
  if (!pending.length) { if(document.querySelector('#notes')) setTimeout(updateFeedback,3000); return; }
  try {
    const response = await fetch(location.href, {cache:'no-store'});
    const page = new DOMParser().parseFromString(await response.text(),'text/html');
    for (const block of pending) {
      const fresh = page.getElementById(block.id.replace(/^popup-/,''));
      if (fresh && !fresh.hasAttribute('data-waiting')) {const copy=fresh.cloneNode(true);copy.id=block.id;block.replaceWith(copy);}
    }
  } catch { /* Retry when the service is reachable. */ }
  setTimeout(updateFeedback, document.hidden ? 12000 : 3000);
}
setTimeout(updateFeedback,3000);

// Keep the current answer and reading position while checking a citation.
document.addEventListener('click', async event => {
  const link = event.target.closest('a[href]');
  if (!link || link.closest('.peek') || event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  const reader = new URL('read/', location.href);
  if (link.origin !== reader.origin || !link.pathname.startsWith(reader.pathname)) return;
  event.preventDefault();
  document.querySelector('.peek')?.remove();
  const split = !link.closest('dialog') && link.closest('.reading') && matchMedia('(min-width: 960px)').matches;
  const panel = document.createElement(split ? 'aside' : 'dialog');
  panel.className = 'peek';
  panel.setAttribute('aria-label','原页预览');
  panel.innerHTML = '<div><b></b><a target="_blank" rel="noopener">独立阅读 ↗</a><button class="mini">关闭</button></div><p>正在打开原页…</p>';
  panel.querySelector('b').textContent = link.textContent.replace(' ↗','');
  panel.querySelector('a').href = link.href;
  const close = () => {panel.remove();link.focus({preventScroll:true})};
  panel.querySelector('button').onclick = close;
  panel.oncancel = close;
  document.body.append(panel);
  if (!split) panel.showModal();
  panel.querySelector('button').focus({preventScroll:true});
  try {
    const res = await fetch(link.href);
    const doc = new DOMParser().parseFromString(await res.text(),'text/html');
    const original = doc.querySelector('.original,pre');
    if (!original) throw Error();
    panel.querySelector('p').replaceWith(original);
  } catch {panel.querySelector('p').textContent = '该原页暂时无法预览，请打开原件。'}
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') document.querySelector('aside.peek button')?.click();
});

const content = document.querySelector('#content');
const notebook = document.querySelector('#notes');
if (content && notebook) {
  if (location.hash === '#notes') notebook.open = true;
  const pick = document.createElement('button');
  pick.className='mini note-action'; pick.textContent='划线或批注';
  const panel=document.createElement('div');
  panel.className='note-popup'; panel.setAttribute('role','dialog');
  panel.setAttribute('aria-labelledby','note-title');
  panel.innerHTML=`<div class="note-grip" title="拖动浮窗"><strong id="note-title"></strong><button type="button" aria-label="关闭批注">×</button></div><div role="status"></div>`;
  const grip=panel.firstChild, status=panel.lastChild;
  pick.hidden=panel.hidden=true;
  document.body.append(pick,panel);
  let quote,anchor,drag,busy=false,source;
  function move(el,x,y){
    const v=window.visualViewport, left=v?.offsetLeft||0, top=v?.offsetTop||0;
    el.style.maxHeight=((v?.height||innerHeight)-16)+'px';
    el.style.left=Math.max(left+8,Math.min(x,left+(v?.width||innerWidth)-el.offsetWidth-8))+'px';
    el.style.top=Math.max(top+8,Math.min(y,top+(v?.height||innerHeight)-el.offsetHeight-8))+'px';
  }
  function near(el,r){
    el.hidden=false;
    const h=el.offsetHeight+10;
    move(el,r.left,r.bottom+h>innerHeight && r.top>h?r.top-h:r.bottom+10);
  }
  function followSelection(){
    const s=getSelection();
    if(pick.hidden || !s.rangeCount || s.isCollapsed) return;
    anchor=s.getRangeAt(0).getBoundingClientRect();
    if(anchor.bottom<0 || anchor.top>innerHeight) pick.hidden=true;
    else near(pick,anchor);
  }
  function fit(){
    followSelection();
    if(!panel.hidden) move(panel,panel.offsetLeft,panel.offsetTop);
  }
  window.addEventListener('resize',fit);
  window.visualViewport?.addEventListener('resize',fit);
  window.addEventListener('scroll',followSelection,true);
  grip.onpointerdown=e=>{
    if(e.button || e.target.closest('button')) return;
    grip.setPointerCapture(e.pointerId);
    drag=[e.clientX-panel.offsetLeft,e.clientY-panel.offsetTop];
  };
  grip.onpointermove=e=>{
    if(drag && grip.hasPointerCapture(e.pointerId)) move(panel,e.clientX-drag[0],e.clientY-drag[1]);
  };
  grip.onlostpointercapture=()=>drag=null;
  document.addEventListener('selectionchange',()=>{
    const s=getSelection(); pick.hidden=true;
    if(!panel.hidden || !s.rangeCount || s.isCollapsed || !content.contains(s.anchorNode) || !content.contains(s.focusNode)) return;
    const range=s.getRangeAt(0);
    quote=range.toString().trim(); anchor=range.getBoundingClientRect();
    if(quote) near(pick,anchor);
  });
  pick.onmousedown=e=>e.preventDefault();
  function close(saved=false){
    const field=panel.querySelector('textarea[name=note]');
    if(!saved && (busy || (field && field.value!==field.defaultValue && !confirm('放弃未保存的批注？')))) return false;
    if(field && field.form.dataset.storage) sessionStorage.removeItem(field.form.dataset.storage);
    panel.hidden=true; panel.querySelector('form')?.remove(); status.textContent='';
    source?.focus({preventScroll:true}); source=null;
    return true;
  }
  grip.querySelector('button').onclick=()=>close();
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape' && (!panel.hidden || !pick.hidden)){
      e.stopImmediatePropagation(); pick.hidden=true; close();
    }
  },true);
  function openNote(original,r,mark){
    if(!close()) return;
    source=mark; pick.hidden=true; getSelection().removeAllRanges();
    const form=original.cloneNode(true), field=form.elements.note;
    for(const answer of form.querySelectorAll('.note-answer')) answer.id='popup-'+answer.id;
    grip.firstChild.textContent=mark?'我的批注':'添加批注';
    if(!mark){
      form.elements.quote.value=quote; form.elements.quote.readOnly=true;
      field.value=''; form.querySelector('[value=lock]').remove();
      if(content.textContent.indexOf(quote)!==content.textContent.lastIndexOf(quote)) status.textContent='这段文字出现多次。请多选几个字以定位，或仅存入笔记。';
    }
    const draftKey=['popup-note',document.body.dataset.courseId,form.elements.topic.value,form.elements.revision.value,form.elements.id?.value||quote].join('.');
    form.dataset.storage=draftKey;
    if(sessionStorage.getItem(draftKey)!==null){field.value=sessionStorage.getItem(draftKey);status.textContent='已恢复本次会话的批注草稿';}
    field.addEventListener('input',()=>sessionStorage.setItem(draftKey,field.value));
    panel.append(form); near(panel,r);
    if(!mark) field.focus({preventScroll:true});
    else grip.querySelector('button').focus({preventScroll:true});
    form.onsubmit=async e=>{
      e.preventDefault(); if(busy) return;
      const op=e.submitter.value;
      if(op==='ask' && field.value!==field.defaultValue && !confirm('将当前输入作为问题发送给宿主 Agent，原批注保持不变。继续吗？')) return;
      if(op==='remove' && !confirm('移除这条标记和批注？')) return;
      const body=new URLSearchParams(new FormData(form)); body.set('op',op);
      busy=true; field.readOnly=true; status.textContent='正在保存…';
      try{
        const res=await fetch(form.action,{method:'POST',body});
        const fresh=new DOMParser().parseFromString(await res.text(),'text/html').querySelector('#notes');
        if(!res.ok || !fresh || fresh.querySelector('[name=revision]').value!==body.get('revision')) throw Error();
        // Keep unrelated drafts in the notebook intact.
        const drafts=new Map([...notebook.querySelectorAll('textarea')].filter(el=>el.value!==el.defaultValue).map(el=>[(el.form.elements.id?.value||'')+el.name,el.value]));
        notebook.replaceChildren(...fresh.childNodes);
        notebook.querySelectorAll('form').forEach(bindNotebookDraft);
        for(const el of notebook.querySelectorAll('textarea')){
          const key=(el.form.elements.id?.value||'')+el.name;
          if(drafts.has(key) && (!mark || el.form.elements.id?.value!==body.get('id'))) el.value=drafts.get(key);
        }
        close(true); draw(); busy=false;
        if(op==='ask'){
          const saved=[...notebook.querySelectorAll('form')].find(f=>f.elements.id?.value===body.get('id'));
          const hit=[...content.querySelectorAll('[data-note-id]')].find(m=>m.dataset.noteId===body.get('id'));
          if(saved && hit) openNote(saved,hit.getBoundingClientRect(),hit);
        }
      }catch{ status.textContent='未能确认保存结果。请保留草稿，核对服务和笔记版本。'; fit(); }
      finally{busy=false; field.readOnly=false;}
    };
  }
  pick.onclick=()=>openNote(notebook.querySelector('form'),anchor);
  function draw(){
    for(const old of content.querySelectorAll('[data-note-id]')) old.replaceWith(...old.childNodes);
    content.normalize();
    for(const block of notebook.querySelectorAll('blockquote')){
      const value=block.textContent, form=block.closest('form');
      if(!value) continue;
      const nodes=document.createTreeWalker(content,NodeFilter.SHOW_TEXT);
      let node,all='',parts=[];
      while((node=nodes.nextNode())){parts.push([node,all.length]);all+=node.data;}
      const pos=all.indexOf(value);
      if(pos<0 || all.lastIndexOf(value)!==pos){block.append('（请重新核对位置）');continue;}
      for(const [text,start] of parts){
        const l=Math.max(0,pos-start),r=Math.min(text.length,pos+value.length-start);
        if(l>=r || text.parentElement.closest('math,a,button')) continue;
        const range=new Range();range.setStart(text,l);range.setEnd(text,r);
        const mark=document.createElement(block.dataset.style==='下划线'?'u':'mark');
        mark.dataset.noteId=form.elements.id.value; mark.tabIndex=0;
        mark.setAttribute('role','button'); mark.setAttribute('aria-haspopup','dialog'); mark.title='查看批注';
        mark.onclick=e=>{e.preventDefault();e.stopPropagation();if(getSelection().isCollapsed) openNote(form,mark.getBoundingClientRect(),mark);};
        mark.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.stopPropagation();e.preventDefault();openNote(form,mark.getBoundingClientRect(),mark);}};
        range.surroundContents(mark);
      }
    }
  }
  draw();
}



// Session drafts are scoped to the course, original question and panel instance.
(()=>{
  const prefix='exam.'+document.body.dataset.courseId+'.';
  const load=key=>JSON.parse(sessionStorage.getItem(key)||'{}');
  const save=(key,data)=>sessionStorage.setItem(key,JSON.stringify(data));
  const completed=document.querySelector('[data-completed]')?.dataset.completed;
  if(completed){
    for(const id of Object.keys(sessionStorage).filter(k=>k.startsWith(prefix))){
      if(load(id).id===completed)sessionStorage.removeItem(id);
    }
  }
  function protect(form,key,onChange){
    const old=load(key), fields=form.elements;
    if(old.id){
      fields.id.value=old.id;
      for(const [index,el] of form.querySelectorAll('[name=answer]').entries()){
        if(el.type==='text' || el.type==='textarea')el.value=old.answers[index]??'';
        else el.checked=old.answers.includes(el.value);
      }
      fields.note.value=old.note;
      fields.uncertain.checked=old.unsure;
      fields.assisted.value=old.assisted;
    }
    function persist(){
      const answers=new FormData(form).getAll('answer');
      if(answers.some(Boolean) || fields.note.value || fields.uncertain.checked || fields.assisted.value==='1'){
        save(key,{answers,id:fields.id.value,note:fields.note.value,unsure:fields.uncertain.checked,assisted:fields.assisted.value});
      }else sessionStorage.removeItem(key);
      onChange?.();
    }
    form.addEventListener('input',persist);
    form.addEventListener('submit',persist);
    const hint=form.querySelector('details');
    hint.addEventListener('toggle',()=>{if(hint.open){fields.assisted.value='1';persist();}});
  }
  const main=document.querySelector('section.exam form');
  if(main)protect(main,prefix+'question.'+main.elements.key.value);
  for(const panel of document.querySelectorAll('.study-slot')){
    const name=prefix+panel.dataset.layout+'.'+panel.dataset.slot;
    const draft=name+'.draft', state=load(name), current=panel.dataset.question;
    const [pin,discard]=panel.querySelectorAll('button');
    const body=panel.querySelector('.slot-content'), label=panel.querySelector('small');
    let key=state.pinned || (load(draft).id && state.key) || current;
    let seq=0;
    function update(){
      const dirty=!!load(draft).id;
      label.textContent=state.pinned?'已固定':dirty?'草稿已保留':'跟随章节';
      pin.textContent=state.pinned?'取消固定':'固定本题';
      pin.disabled=!key;
      discard.hidden=!dirty;
      state.key=key;state.open=panel.open;save(name,state);
    }
    async function render(){
      const ticket=++seq;
      update();
      if(!key){body.textContent='这一节还没有练习。';return;}
      body.textContent='正在加载…';
      try{
        const res=await fetch('study?q='+encodeURIComponent(key));
        const doc=new DOMParser().parseFromString(await res.text(),'text/html');
        if(ticket!==seq)return;
        const section=doc.querySelector('section.exam');
        if(!section)throw Error();
        const form=section.querySelector('form');
        if(form.elements.key.value!==key)throw Error();
        form.querySelector('#hint').removeAttribute('id');
        body.replaceChildren(section);
        protect(form,draft,update);
      }catch{if(ticket===seq)body.textContent='无法读取题目，请刷新页面或取消固定。';}
    }
    pin.onclick=()=>{
      state.pinned=state.pinned?'':key;
      if(!state.pinned && !load(draft).id && current!==key){key=current;render();}else update();
    };
    discard.onclick=()=>{
      if(!confirm('放弃本题未提交的答案和思路？'))return;
      sessionStorage.removeItem(draft);key=state.pinned||current;render();
    };
    panel.open=!!state.open;
    panel.ontoggle=()=>{update();if(panel.open && !body.childNodes.length)render();};
    update();
  }
})();

// Restore unsent notebook and Markdown edits only against the same source version.
document.querySelectorAll('#notes form,#edit form').forEach(bindNotebookDraft);
function bindNotebookDraft(form){
  const fields=[...form.querySelectorAll('textarea')];
  if(!fields.length)return;
  const key=['notebook',document.body.dataset.courseId,form.elements.topic.value,form.elements.revision.value,form.elements.id?.value||fields[0].name].join('.');
  const previous=JSON.parse(sessionStorage.getItem(key)||'null');
  if(previous){
    if(previous.receipt && new URL(location.href).searchParams.get('saved')===previous.receipt)sessionStorage.removeItem(key);
    else if(fields.every((el,i)=>el.defaultValue===previous.defaults[i])){
      fields.forEach((el,i)=>el.value=previous.text[i]);
      const notice=document.createElement('small');notice.textContent='已恢复本次会话的草稿';form.prepend(notice);
    }
  }
  function remember(receipt){
    if(fields.every(el=>el.value===el.defaultValue)){sessionStorage.removeItem(key);return;}
    sessionStorage.setItem(key,JSON.stringify({receipt,text:fields.map(el=>el.value),defaults:fields.map(el=>el.defaultValue)}));
  }
  form.addEventListener('input',()=>remember(null));
  form.addEventListener('submit',e=>{
    if(!['update','note','edit','remove'].includes(e.submitter?.value))return;
    const receipt=crypto.randomUUID();
    const id=document.createElement('input');id.type='hidden';id.name='receipt';id.value=receipt;form.append(id);remember(receipt);
  });
}

for (const lesson of document.querySelectorAll('figure.lesson')) {
  const groups = [...lesson.querySelectorAll('.track')];
  let track = 0, step = 0;
  function show() {
    groups.forEach((group,i) => group.hidden = i !== track);
    const slides = [...groups[track].children];
    slides.forEach((slide,i) => slide.hidden = i !== step);
    lesson.querySelectorAll('[data-track]').forEach(b => b.setAttribute('aria-pressed',String(+b.dataset.track === track)));
    lesson.querySelector('output').textContent = `${step+1} / ${slides.length}`;
    lesson.querySelector('[data-go=back]').disabled = step === 0;
    lesson.querySelector('[data-go=next]').disabled = step === slides.length - 1;
  }
  lesson.addEventListener('click',event => {
    const button = event.target.closest('button');
    if (!button || button.disabled) return;
    if (button.dataset.track !== undefined) {track = +button.dataset.track; step = 0;}
    else if (button.dataset.go === 'start') step = 0;
    else step += button.dataset.go === 'next' ? 1 : -1;
    show();
  });
  show();lesson.hidden = false;
}

for (const index of document.querySelectorAll('.course-index')) {
  const tools = index.querySelector('.index-tools');
  const input = tools.querySelector('input');
  const chapter = tools.querySelector('select');
  const buttons = [...tools.querySelectorAll('[data-filter]')];
  const empty = index.querySelector('.index-empty');
  const normalize = s => s.normalize('NFKC').toLowerCase();
  const rows = [...index.querySelectorAll('.chapter')].map(row => ({
    row, text: normalize(row.dataset.chapter + ' ' + row.querySelector('a').textContent)
  }));
  const map=document.createElement('nav');
  map.className='unit-map';
  map.setAttribute('aria-label','知识点定位');
  if (rows.length>4 && rows.length<=200) {
    for (const item of rows) {
      const a=document.createElement('a');
      a.href='#'+item.row.id;
      a.title=item.row.querySelector('a').textContent;
      a.setAttribute('aria-label',a.title);
      a.dataset.state=item.row.dataset.progress;
      item.jump=a;
      map.append(a);
    }
    tools.after(map);
  }
  let state = 'all';
  function update() {
    const terms = normalize(input.value).trim().split(/\s+/);
    let count = 0;
    for (const {row,text,jump} of rows) {
      row.hidden = Boolean((chapter?.value && row.dataset.chapter !== chapter.value) ||
        (state !== 'all' && row.dataset.progress !== state) ||
        !terms.every(term => text.includes(term)));
      if (jump) jump.hidden=row.hidden;
      if (!row.hidden) count++;
    }
    for (const b of buttons) b.setAttribute('aria-pressed',String(b.dataset.filter === state));
    tools.querySelector('output').textContent = count + ' / ' + rows.length + ' 节';
    empty.hidden = count !== 0;
  }
  input.addEventListener('input',update);
  chapter?.addEventListener('change',update);
  for (const b of buttons) b.addEventListener('click', () => {state=b.dataset.filter;update();});
  empty.querySelector('button').addEventListener('click', () => {
    input.value=''; if (chapter) chapter.value=''; state='all'; update(); input.focus();
  });
  window.addEventListener('pageshow',update);
  tools.hidden=false;
  update();
}
