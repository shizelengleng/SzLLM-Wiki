(() => {
  const meta = document.currentScript.dataset;
  const restore = new URLSearchParams(location.search).get('restore');
  const part = Number(document.querySelector('.folio')?.dataset.part || 1);
  let timer, previous = -1;
  function save() {
    const scroll = Math.max(0, Math.round(window.scrollY));
    if (previous === scroll) return;
    previous = scroll;
    fetch('/position', {method:'POST',keepalive:true,
      headers:{'X-Study-Key':meta.key,'Content-Type':'application/json'},
      body:JSON.stringify({document:meta.document,unit:Number(meta.unit),part,physical:meta.physical==='1',text_view:meta.textView==='1',scroll})
    }).catch(() => {previous=-1});
  }
  addEventListener('load', () => {
    if (restore !== null) window.scrollTo({top:Number(restore),behavior:'instant'});
    save();
    addEventListener('scroll', () => {clearTimeout(timer);timer=setTimeout(save,400)}, {passive:true});
    addEventListener('pagehide', () => {clearTimeout(timer);save()});
  });
})();

(() => {
  const editor = document.querySelector('.copyEditor');
  if (!editor) return;
  const meta = document.currentScript.dataset;
  const field = editor.querySelector('textarea');
  const button = editor.querySelector('button');
  const status = editor.querySelector('[role=status]');
  const history = document.createElement('select');
  history.setAttribute('aria-label','修订历史');
  const preview = document.createElement('textarea');
  preview.setAttribute('aria-label','历史内容');
  preview.readOnly = true;
  const restore = document.createElement('button');
  restore.type = 'button';
  restore.textContent = '载入编辑区';
  field.before(history, preview, restore);
  function hidePreview() {
    preview.hidden = restore.hidden = true;
    preview.value = '';
  }
  hidePreview();
  function updateHistory() {
    hidePreview();
    history.replaceChildren(new Option('修订历史',''));
    for (let i=version-1; i>=0; --i) history.add(new Option(i ? `版本 ${i}` : '初始文本', String(i)));
    drafts.forEach(name=>history.add(new Option(`冲突草稿 ${name.slice(0,8)}`,name)));
    history.hidden = history.length === 1;
  }
  history.hidden = true;
  history.onchange = () => {
    hidePreview();
    if (history.value) sync(false, history.value);
  };
  restore.onclick = () => {
    if (dirty && !confirm('用所选内容覆盖未保存的修改？')) return;
    field.value = preview.value;
    field.oninput();
    history.value = '';
    hidePreview();
    field.focus();
  };
  let drafts = [];
  let version, busy = false, dirty = false;
  async function sync(save, revision) {
    if (busy) return;
    busy = history.disabled = true;
    button.disabled = true;
    field.readOnly = true;
    status.textContent = save ? '正在保存…' : '正在读取…';
    try {
      const data = {document:meta.document, unit:Number(meta.unit)};
      if (revision) {
        if (revision.endsWith('.md')) data.draft = revision;
        else data.revision = Number(revision);
      }
      if (save) Object.assign(data, {version, text:field.value});
      const response = await fetch('/study-copy', {method:'POST',headers:{'X-Study-Key':meta.key,'Content-Type':'application/json'},body:JSON.stringify(data)});
      if (!response.ok) throw new Error('请求失败，请检查服务与文本长度');
      const result = await response.json();
      if (result.error) throw new Error(result.error);
      if (revision) {
        preview.value = result.text;
        preview.hidden = restore.hidden = false;
        status.textContent = dirty ? '尚未保存' : '预览历史内容';
        return;
      }
      if (!save) {
        field.value = result.text;
        drafts = result.drafts || [];
      }
      version = result.version;
      updateHistory();
      field.disabled = false;
      dirty = false;
      status.textContent = version ? `已保存 · 版本 ${version}` : '从原文开始编辑';
    } catch (err) { status.textContent = err.message; }
    finally { field.readOnly = false; busy = history.disabled = false; button.disabled = !dirty; }
  }
  editor.addEventListener('toggle', () => {if (editor.open && version === undefined) sync(false)});
  button.onclick = () => sync(true);
  field.oninput = () => { dirty = true; button.disabled = false; status.textContent = '尚未保存'; };
  window.addEventListener('beforeunload', e => {if (dirty) {e.preventDefault(); e.returnValue = true;}});
})();

;(()=>{
const meta=document.currentScript.dataset
function initMargins(meta,body,image,cap){
  const base = Number(body?.dataset.start);
  const original = body?.cloneNode(true);
  const panel = document.createElement('aside');
  panel.className = 'marginPanel';
  panel.hidden = true;
  panel.innerHTML = `<strong>批注　⠿</strong><blockquote></blockquote><textarea aria-label="批注内容" maxlength="4000" placeholder="写下想法，留空只划线"></textarea><div role="status"></div><button>保存批注</button> <button type="button">关闭</button>`;
  document.body.append(panel);
  const handle = panel.querySelector('strong'), field = panel.querySelector('textarea');
  const [save, close] = panel.querySelectorAll('button');
  const status = panel.querySelector('[role=status]');
  let active, drag;
  const remove=document.createElement('button');
  remove.type='button';remove.className='delete-mark';remove.textContent='删除批注';
  panel.append(remove);
  remove.onclick=()=>{
    if(save.disabled||!active?.id)return;
    if(remove.textContent==='删除批注'){remove.textContent='确认删除';return}
    sync({action:'delete',id:active.id,version:active.version})
  };
  function place(x,y) {
    panel.style.left = Math.max(6,Math.min(innerWidth-panel.offsetWidth-6,x))+'px';
    panel.style.top = Math.max(6,Math.min(innerHeight-panel.offsetHeight-6,y))+'px';
  }
  const adjust=()=>{
    if (!panel.hidden) place(panel.offsetLeft,panel.offsetTop);
  };window.addEventListener('resize',adjust);if(cap)cap.parentElement.cleanup=()=>{panel.remove();window.removeEventListener('resize',adjust)};handle.onpointerdown = e => {
    drag = [e.clientX-panel.offsetLeft,e.clientY-panel.offsetTop];
    handle.setPointerCapture(e.pointerId);
  };
  handle.onpointermove = e => {if (drag) place(e.clientX-drag[0],e.clientY-drag[1]);};
  handle.onlostpointercapture = () => {drag=null};
  function show(note,rect) {
    if (!panel.hidden && (save.disabled || (field.value !== (active.comment||'') && !confirm('放弃未保存的批注？')))) return;
    sheet.querySelector('.pending')?.remove();
    if (note.rect && !note.id) {
      const draftBox=frame(note.rect);
      draftBox.classList.add('pending');
      draftBox.disabled=true;
    }
    active = note;remove.hidden=!note.id;remove.textContent='删除批注';
    status.textContent = '';
    field.value = note.comment || '';
    panel.querySelector('blockquote').textContent = note.quote || `第 ${meta.unit} 页 · 所选区域`;
    panel.hidden = false;
    const above = rect.top-panel.offsetHeight-12;
    const below = rect.bottom+12;
    if (below+panel.offsetHeight>innerHeight && above>6) place(rect.left,above);
    else place(rect.left,below);
  }
  close.onclick = () => {
    if (!save.disabled && (field.value === (active.comment||'') || confirm('放弃未保存的批注？'))) {panel.hidden = true; sheet.querySelector('.pending')?.remove();}
  };
  function selectText() {
    const selection = getSelection();
    if (!selection.rangeCount || selection.isCollapsed) return;
    const r = selection.getRangeAt(0);
    if (!body.contains(r.commonAncestorContainer) || !r.toString().trim()) return;
    const prefix = document.createRange();
    prefix.selectNodeContents(body);
    prefix.setEnd(r.startContainer,r.startOffset);
    show({start:base+Array.from(prefix.toString()).length,quote:r.toString()},r.getBoundingClientRect());
  }
  body?.addEventListener('pointerup',()=>setTimeout(selectText,0));
  body?.addEventListener('keyup',e=>{if(e.key==='Shift') selectText()});
  const sheet = document.createElement('div');
  const toggle = document.createElement('button');
  function frame(rect) {
    const box = document.createElement('button');
    box.className = 'regionNote';
    const [x,y,r,b] = rect;
    Object.assign(box.style,{left:`${x*100}%`,top:`${y*100}%`,width:`${(r-x)*100}%`,height:`${(b-y)*100}%`});
    sheet.append(box);
    return box;
  }
  if (image) {
    sheet.className = 'regionSheet';
    image.before(toggle, sheet); if(cap)cap.append(toggle);
    sheet.append(image);
    toggle.className = 'regionToggle';
    function mode(on) {
      sheet.classList.toggle('selecting',on);
      toggle.setAttribute('aria-pressed',String(on));
      toggle.textContent = on ? '取消框选' : '框选批注';
    }
    mode(false);
    toggle.onclick = () => mode(!sheet.classList.contains('selecting'));
    let start, pending;
    function point(e) {
      const r = sheet.getBoundingClientRect();
      return [(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height].map(x=>Math.max(0,Math.min(1,x)));
    }
    function bounds(e) {
      const [x,y] = point(e);
      return [Math.min(x,start[0]),Math.min(y,start[1]),Math.max(x,start[0]),Math.max(y,start[1])];
    }
    sheet.onpointerdown = e => {
      if (!sheet.classList.contains('selecting') || !image.naturalWidth || !e.isPrimary || e.button!==0) return;
      e.preventDefault();
      start = point(e);
      sheet.setPointerCapture(e.pointerId);
    };
    sheet.onpointermove = e => {
      if (!start || !e.isPrimary) return;
      pending?.remove();
      pending = frame(bounds(e));
    };
    sheet.onpointercancel = () => {start=null; pending?.remove()};
    sheet.onpointerup = e => {
      if (!start || !e.isPrimary) return;
      const rect = bounds(e);
      start = null;
      pending?.remove();
      if ((rect[2]-rect[0])*sheet.clientWidth<5 || (rect[3]-rect[1])*sheet.clientHeight<5) return;
      mode(false);
      const page = sheet.getBoundingClientRect();
      show({rect},{left:page.left+rect[0]*page.width, top:page.top+rect[1]*page.height,
                   bottom:page.top+rect[3]*page.height});
    };
  }
  function paint(notes) {
    if (image) {
      sheet.querySelectorAll('.regionNote').forEach(el=>el.remove());
      for (const note of notes.filter(n=>n.rect)) {
        const box = frame(note.rect);
        box.setAttribute('aria-label',note.comment || '查看区域批注');
        box.onclick = () => show(note,box.getBoundingClientRect());
      }
      return;
    }
    notes = notes.filter(n=>n.quote);
    body.replaceChildren(...original.cloneNode(true).childNodes);
    const walker = document.createTreeWalker(body,NodeFilter.SHOW_TEXT);
    let text, offset = base;
    const runs = [];
    while ((text=walker.nextNode())) {
      const chars = Array.from(text.data);
      runs.push({text,chars,offset});
      offset += chars.length;
    }
    for (const note of notes.sort((a,b)=>b.start-a.start)) {
      for (const run of runs) {
        const a = Math.max(0,note.start-run.offset);
        const b = Math.min(run.chars.length,note.start+Array.from(note.quote).length-run.offset);
        if (a>=b) continue;
        const r = document.createRange();
        r.setStart(run.text,run.chars.slice(0,a).join('').length);
        r.setEnd(run.text,run.chars.slice(0,b).join('').length);
        const mark = document.createElement('mark');
        mark.className = 'marginMark';
        mark.tabIndex = 0;
        mark.setAttribute('role','button');
        mark.onclick = () => show(note,mark.getBoundingClientRect());
        mark.onkeydown = e => {if(e.key==='Enter')mark.click()};
        r.surroundContents(mark);
      }
    }
  }
  async function sync(changes={}) {
    save.disabled = field.readOnly = true;
    try {
      const response = await fetch('/margins',{method:'POST',headers:{'Content-Type':'application/json','X-Study-Key':meta.key},body:JSON.stringify({document:meta.document,unit:Number(meta.unit),...changes})});
      const data = await response.json();
      if (data.error) throw Error(data.error);
      paint(data.notes);
      if ('comment' in changes||changes.action==='delete') panel.hidden = true;
    } catch (err) {
      if (panel.hidden) {const error=document.createElement('p');error.textContent='批注未加载，请刷新重试';(body || sheet).before(error);}
      else status.textContent=err.message;
    } finally {save.disabled=field.readOnly=false;}
  }
  save.onclick = () => sync({...active,comment:field.value});
  sync();
}
function readingLayout(meta){
 const first=document.querySelector('.regionSheet')||document.querySelector('img.original')
 const folio=document.querySelector('.folioBody')
 if(!first&&!folio)return
 const page=document.querySelector('input[name=n][max]')
 const start=Number(meta.unit),last=Number(page?.max||start)
 const tools=document.createElement('div')
 tools.className='page-layout'
 tools.innerHTML='<select aria-label="阅读大小"><option>60%</option><option>75%</option><option>90%</option><option>100%</option><option>125%</option><option>150%</option><option>200%</option></select><select aria-label="页面排列"><option value="single">单页翻阅</option><option value="flow">连续下滑</option><option value="pair">双页平铺</option></select>'
 const [zoom,layout]=tools.querySelectorAll('select')
 const style=document.createElement('style')
 style.textContent=`.page-layout{display:flex;gap:6px;align-items:center}.page-layout select{font:inherit;font-size:13px;padding:6px;border-radius:7px;background:var(--ds-card,white);color:var(--ds-fg,#243349);border:1px solid var(--ds-line,#ccc)}.page-scroll{overflow-x:auto;padding-bottom:12px}.page-strip{margin:auto;display:grid;align-items:start;gap:12px}.page-strip figure{margin:0;min-width:0}.page-strip figcaption{font-size:13px;padding:5px;display:flex;align-items:center;gap:10px}.page-strip img.original{display:block;width:100%;margin:0}.page-strip .regionSheet{max-width:none!important;margin:0!important}.page-strip .regionSheet img{max-height:none!important}.page-strip figcaption a{color:var(--ds-a,inherit)}`
 document.head.append(style)
 const nav=document.querySelector('nav.pager')
 if(!nav)return
 nav.parentNode.insertBefore(tools,nav)
 document.addEventListener('DOMContentLoaded',()=>document.querySelector('.book-tools')?.append(tools))
 const key='reading.v2.'+(first?'page':'text')
 try{const p=JSON.parse(localStorage.getItem(key));zoom.value=p.zoom;layout.value=p.layout}catch{}
 if(!zoom.value)zoom.value='100%'
 if(!first||last<=1||!first.matches('.regionSheet'))layout.remove()
 if(!layout.isConnected||!layout.value)layout.value='single'
 let strip,more,observer,index=start
 if(first){
   const viewport=document.createElement('div')
   viewport.className='page-scroll';first.before(viewport)
   strip=document.createElement('div');strip.className='page-strip';viewport.append(strip)
   const fig=document.createElement('figure');fig.append(first);strip.append(fig)
   more=document.createElement('div');more.style.height='1px';viewport.after(more)
   observer=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)&&layout.value==='flow')append()},{rootMargin:'480px'})
 }
 function append(){
   observer.disconnect()
   if(index>=last)return
   const n=++index,fig=document.createElement('figure'),img=document.createElement('img'),cap=document.createElement('figcaption'),a=document.createElement('a')
   const url=new URL(document.querySelector('img.original').src)
   url.searchParams.set('n',n)
   img.className='original';img.alt='第 '+n+' 页加载失败，点击页码重试'
   a.href='?n='+n;a.textContent='第 '+n+' 页 ↗';cap.append(a);fig.append(cap,img);strip.append(fig)
   const done=()=>{if(fig.isConnected&&layout.value==='flow'&&n<last)observer.observe(more)}
   img.onload=img.onerror=done;img.src=url
   initMargins({...meta,unit:String(n)},null,img,cap)
   if(strip.children.length===2&&layout.value==='flow'){
     const prev=document.createElement('figcaption');prev.textContent='第 '+start+' 页';strip.firstChild.prepend(prev)
   }
 }
 function update(){
   try{localStorage.setItem(key,JSON.stringify({zoom:zoom.value,layout:layout.value}))}catch{}
   if(strip)strip.style.width=zoom.value
   else folio.style.zoom=zoom.value
 }
 function arrange(){
   if(!strip)return
   if(document.querySelector('.marginPanel:not([hidden])')){layout.value=strip.dataset.mode||'single';return}
   strip.dataset.mode=layout.value
   observer.disconnect()
   for(const fig of [...strip.children].slice(1)){fig.cleanup?.();fig.remove()}
   strip.firstChild.querySelector('figcaption')?.remove()
   index=start
   const pair=layout.value==='pair'
   strip.style.gridTemplateColumns=pair?'repeat(2,minmax(0,1fr))':'minmax(0,1fr)'
   for(const [a,href] of links){
     const url=new URL(href),dir=Math.sign(Number(url.searchParams.get('n'))-start)
     const n=pair?Math.max(1,start+2*dir):start+dir
     url.searchParams.set('n',n);a.href=url;a.hidden=n>last
   }
   if(pair){
     const label=document.createElement('figcaption');label.textContent='第 '+start+' 页';strip.firstChild.prepend(label)
     append()
   }else if(layout.value==='flow')observer.observe(more)
   update()
 }
 const links=[...document.querySelectorAll('nav.pager a')].filter(a=>/上一页|下一页/.test(a.textContent)).map(a=>[a,a.href])
 zoom.onchange=update;layout.onchange=arrange;update();arrange()
}
const body=document.querySelector('.folioBody'),image=document.querySelector('img.original')
if(body||(image&&meta.physical!=='1'))initMargins(meta,body,image)
readingLayout(meta)
})()
