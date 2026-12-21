(() => {
  const key = document.currentScript.dataset.key;
  const store = 'study.pinboard.'+document.currentScript.dataset.scope;
  const state = JSON.parse(sessionStorage.getItem(store) || '{}');
  const save = () => sessionStorage.setItem(store, JSON.stringify(state));
  const root = document.createElement('div');
  root.id = 'pins';
  root.innerHTML = `
    <button class="pin-tab" aria-controls="pin-panel"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="4"/><circle cx="9" cy="9" r="2"/><path d="m4 18 5-5 3 3 4-5 5 6"/></svg>贴图答疑</button>
    <div id="pin-panel" role="complementary" aria-label="贴图答疑" hidden>
      <div class="pin-row pin-head"><strong>贴图答疑</strong><button class="mode"></button><button class="close">收起 ›</button></div>
      <div class="pin-scroll"><a class="journal-link" href="/journal">全部答疑记录　›</a>
        <div class="pin-row"><button class="snap">＋ 框选截图</button><button class="upload">导入图片</button><input hidden type="file" accept="image/*"></div>
        <small>也可以按 Win + Shift + S 截图，再按 Ctrl + V 粘贴。</small>
        <div role="status"></div>
        <div class="pin-empty">还没有贴图或对话<br><small>贴图会保存在当前学科，翻页也能查看。</small></div>
        <div class="pin-card" hidden>
          <select aria-label="切换贴图"></select><a class="journal-current">展开阅读与关联知识点　›</a>
          <button class="preview" title="放大查看"><canvas></canvas></button>
          <div class="pin-row"><button class="copy">复制图片</button><button class="remove">删除</button></div>
        </div>
        <button class="deep">打开 DeepSeek 网页版 ↗</button>
        <div class="connector-help">
          <button type="button" aria-expanded="false">小窗收录 · 未检测到扩展　查看步骤</button>
          <small hidden>用同一个 Edge 或 Chrome 打开工作台和 DeepSeek。在扩展管理页启用 SzLLM-Wiki Connector，已更新的扩展请点重新加载。首次安装请开启开发者模式，加载已解压的 SzLLM-Wiki/connector 文件夹。刷新两个页面后，在这里点击带学科名的接收按钮。</small>
        </div>
        <small class="guide"></small>
        <div class="share-box">
          <b>收录 DeepSeek 对话</b>
          <div class="pin-row"><input type="url" aria-label="分享链接" placeholder="粘贴分享链接"><button class="read-share">预览</button></div>
          <small class="share-status" role="alert"></small>
          <div class="share-result" hidden><div class="sample"></div>
          <label hidden><input type="checkbox"> 关联当前贴图</label>
          <button class="collect">保存到本学科</button></div>
        </div>
        <div class="notes" hidden><div class="history"></div><details><summary>保存回复</summary><textarea rows="4" maxlength="32000" placeholder="粘贴 DeepSeek 的回复"></textarea><button class="save">保存回复</button></details></div>
      </div>
    </div>
    <dialog><canvas></canvas><div>拖动框选 · Esc 取消</div><button>关闭</button></dialog>`;
  const views = document.querySelector('.reading .prose > nav.topics');
  const narrow = matchMedia('(max-width:600px)');
  function placePins() {
    if (views && narrow.matches) views.after(root);
    else document.body.append(root);
  }
  placePins();
  if (views) narrow.addEventListener('change', placePins);
  const $ = s => root.querySelector(s);
  const help=$('.connector-help button');
  help.onclick=()=>{
    const hint=help.nextElementSibling;
    hint.hidden=!hint.hidden;
    help.setAttribute('aria-expanded',String(!hint.hidden));
  };
  const panel = $('#pin-panel'), tab = $('.pin-tab'), select = $('select'), note = $('textarea');
  const dialog = $('dialog'), screenCanvas = $('dialog canvas'), picture = $('.preview canvas');
  const say = text => $('[role=status]').textContent = text;
  const run = fn => async (...args) => {
    try { await fn(...args); } catch (e) { say(e.message || '操作失败，请重试'); }
  };
  async function api(op, data = {}) {
    const res = await fetch('/conversation', {method:'POST', headers:{'X-Study-Key':key,'Content-Type':'application/json'},body:JSON.stringify({op,...data})});
    if (!res.ok) throw Error('请刷新页面后重试');
    const result = await res.json();
    if (result.error) throw Error(result.error);
    return result;
  }
  function layout() {
    panel.hidden = !state.open;
    tab.hidden = !!state.open;
    tab.setAttribute('aria-expanded', String(!!state.open));
    panel.classList.toggle('floating', !!state.float);
    document.documentElement.classList.toggle('pin-docked', !!state.open && !state.float);
    $('.mode').textContent = state.float ? '固定到右侧' : '浮动';
    const clamp = (n, max) => Math.max(0, Math.min(n, max));
    panel.style.left = state.float ? clamp(state.x ?? innerWidth-400,innerWidth-panel.offsetWidth)+'px' : '';
    panel.style.top = state.float ? clamp(state.y ?? 60,innerHeight-panel.offsetHeight)+'px' : '';
    save();
  }
  $('.mode').onclick = () => { state.float = !state.float; layout(); };
  const handle = $('.pin-head strong');
  handle.onpointerdown = e => {
    if (!state.float || e.button) return;
    handle.setPointerCapture(e.pointerId);
    const dx = e.clientX-panel.offsetLeft, dy = e.clientY-panel.offsetTop;
    handle.onpointermove = ev => { state.x=ev.clientX-dx; state.y=ev.clientY-dy; layout(); };
    handle.onlostpointercapture = () => handle.onpointermove=null;
  };
  addEventListener('resize',layout);
  let sequence=0, blob;
  function draw(canvas, source, w, h) {
    canvas.width=w; canvas.height=h;
    canvas.getContext('2d').drawImage(source,0,0,w,h);
  }
  async function show(id) {
    const ticket=++sequence;
    $('.share-result').hidden=true;
    state.id=id; save(); say(''); blob=null;
    $('.pin-card').hidden=$('.notes').hidden=true;
    $('.pin-empty').hidden=!!id;
    $('.deep').textContent='打开 DeepSeek 网页版 ↗';
    $('.guide').textContent='在独立浏览器窗口中答疑，工作台翻页不影响对话。';
    if (!id) return;
    $('.journal-current').href='/journal?id='+id;
    const data=await api('get',{id});
    if (data.png) {
    const file=new Blob([Uint8Array.from(atob(data.png),c=>c.charCodeAt(0))],{type:'image/png'});
    const bitmap=await createImageBitmap(file);
    if (ticket!==sequence) { bitmap.close(); return; }
    draw(picture,bitmap,bitmap.width,bitmap.height); bitmap.close(); blob=file;
    } else if (ticket!==sequence) return;
    $('.preview').hidden=$('.copy').hidden=!blob;
    $('.history').replaceChildren();
    for (const turn of data.turns) for (const text of [turn.question || (turn.route==='deepseek-web'?'（无文字提问，附件未导入）':''),turn.answer]) if (text) {
      const item=document.createElement('div'); item.textContent=(text===turn.answer?'回复 · ':'提问 · ')+text; $('.history').append(item);
    }
    note.value=sessionStorage.getItem(store+'.draft.'+id)||'';
    $('details').open=!!note.value;
    $('.pin-card').hidden=$('.notes').hidden=false;
    if (!blob) return;
    $('.deep').textContent='复制图片并打开 DeepSeek ↗';
    $('.guide').textContent='到网页版按 Ctrl + V 粘贴，再输入你的问题。';
  }
  async function refresh(preferred=state.id) {
    const {items}=await api('list');
    select.replaceChildren(...items.map(({id,created,chat},i)=>new Option(`${chat?"对话":"贴图"} ${items.length-i}　${new Date(created*1000).toLocaleString('zh-CN')}`,id)));
    if (items.some(x=>x.id===preferred)) select.value=preferred;
    await show(select.value);
  }
  const link=$('[type=url]'), status=$('.share-status'), result=$('.share-result');
  let preview;
  link.oninput=()=>{ result.hidden=true; status.textContent=''; };
  $('.read-share').onclick=async()=>{
    result.hidden=true; status.textContent='正在读取分享页…';
    const url=link.value.trim(), id=state.id;
    $('.read-share').disabled=true;
    try {
      const data=await api('preview',{source:url});
      if (url!==link.value.trim() || id!==state.id) { status.textContent='请重新预览'; return; }
      preview=data;
      status.textContent=`共 ${data.turns.length} 轮，仅收录文字，附件未导入。`;
      $('.sample').textContent=data.turns.map((t,i)=>`${i+1} · ${t.question || '无文字提问'}\n${t.answer}`).join('\n\n');
      $('.share-result label').hidden=!blob || !select.selectedOptions[0]?.text.startsWith('贴图');
      $('[type=checkbox]').checked=false;
      result.hidden=false;
    } catch(e) { status.textContent=e.message; }
    finally { $('.read-share').disabled=false; }
  };
  $('.collect').onclick=run(async()=>{
    const data=await api('collect',{...preview,pin:$('[type=checkbox]').checked?state.id:''});
    link.value=''; result.hidden=true; await refresh(data.id);
    status.textContent=data.added?`已新增 ${data.added} 轮问答`:data.updated?'已更新记录':'已收录，无新增问答';
  });
  addEventListener('study-collected',run(async()=>{
    if (state.open) { await refresh(); status.textContent='扩展已收录，可在列表中切换对话'; }
  }));
  select.onchange=run(()=>show(select.value));
  note.oninput=()=>sessionStorage.setItem(store+'.draft.'+state.id,note.value);
  $('.save').onclick=run(async()=>{
    const id=state.id;
    await api('answer',{id,answer:note.value}); sessionStorage.removeItem(store+'.draft.'+id);
    if (state.id===id) await show(id);
  });
  $('.remove').onclick=run(async()=>{
    if (!confirm('删除当前记录？关联的其他记录会保留。')) return;
    const id=state.id; await api('delete',{id}); sessionStorage.removeItem(store+'.draft.'+id); await refresh();
  });
  async function copy() {
    if (!navigator.clipboard?.write || !window.ClipboardItem) throw Error('浏览器无法复制，请使用系统截图粘贴。');
    return navigator.clipboard.write([new ClipboardItem({'image/png':blob})]);
  }
  $('.copy').onclick=run(async()=>{ await copy(); say('图片已复制'); });
  $('.deep').onclick=run(async()=>{
    const pending=blob ? Promise.resolve(copy()).then(()=>true,()=>false) : null;
    const url='https://chat.deepseek.com/';
    const popup=window.open('', 'studyDeepSeek','popup,width=480,height=760,left='+Math.max(0,window.screenX+outerWidth-490)+',top='+window.screenY);
    if (popup) {
      try { if (popup.location.href==='about:blank') { popup.opener=null; popup.location.replace(url); } } catch { /* Existing cross-origin conversation */ }
      popup.focus();
    }
    const copied=await pending;
    say([pending && (copied?'图片已复制。':'复制失败，请点「复制图片」重试。'),!popup && '小窗被拦截，请允许弹窗或使用下方链接。'].filter(Boolean).join(''));
    if (!popup) {
      const a=document.createElement('a'); a.href=url; a.target='_blank'; a.rel='noopener noreferrer'; a.textContent='在新标签页打开 DeepSeek ↗'; $('[role=status]').append(a);
    }
  });
  async function pin(source) {
    const canvas=document.createElement('canvas');
    let scale=Math.min(1,2400/Math.max(source.width,source.height)), png;
    do {
      draw(canvas,source,Math.max(1,Math.round(source.width*scale)),Math.max(1,Math.round(source.height*scale)));
      png=canvas.toDataURL().split(',')[1]; scale*=0.8;
    } while (png.length>5500000);
    const result=await api('new',{png});
    state.open=true; layout(); await refresh(result.id); $('.pin-scroll').scrollTop=0;
  }
  const upload=run(async file=>{
    if (!file) return;
    const image=await createImageBitmap(file);
    try { await pin(image); } finally { image.close(); }
  });
  $('.upload').onclick=()=>$('input').click();
  $('input').onchange=e=>{ upload(e.target.files[0]); e.target.value=''; };
  addEventListener('paste',e=>{
    if (!state.open || dialog.open || e.target.closest('textarea,input,[contenteditable]')) return;
    const image=[...e.clipboardData.files].find(f=>f.type.startsWith('image/'));
    if (image) { e.preventDefault(); upload(image); }
  });
  $('.preview').onclick=()=>{ draw(screenCanvas,picture,picture.width,picture.height); dialog.showModal(); };
  $('dialog button').onclick=()=>dialog.close();
  dialog.onclose=()=>{ dialog.classList.remove('crop'); screenCanvas.width=1; screenCanvas.onpointerdown=null; };
  $('.snap').onclick=run(async()=>{
    if (!navigator.mediaDevices?.getDisplayMedia) throw Error('请使用系统截图，再粘贴到这里。');
    let stream;
    root.style.visibility='hidden';
    try {
      stream=await navigator.mediaDevices.getDisplayMedia({video:true,audio:false,preferCurrentTab:true});
      const video=document.createElement('video'); video.srcObject=stream; video.muted=true; await video.play();
      draw(screenCanvas,video,video.videoWidth,video.videoHeight);
    } catch { say('未截取画面。也可以直接粘贴截图。'); return; }
    finally { stream?.getTracks().forEach(t=>t.stop()); root.style.visibility=''; }
    dialog.classList.add('crop'); dialog.showModal();
    screenCanvas.onpointerdown=e=>{
      if (e.button) return;
      const r=screenCanvas.getBoundingClientRect(), sx=screenCanvas.width/r.width, sy=screenCanvas.height/r.height;
      const x=e.clientX-r.left,y=e.clientY-r.top;
      screenCanvas.setPointerCapture(e.pointerId);
      const box=document.createElement('i'); dialog.append(box);
      function rect(ev) {
        const a=Math.max(0,Math.min(r.width,ev.clientX-r.left)), b=Math.max(0,Math.min(r.height,ev.clientY-r.top));
        return [Math.min(x,a),Math.min(y,b),Math.abs(a-x),Math.abs(b-y)];
      }
      screenCanvas.onpointermove=ev=>{
        const [l,t,w,h]=rect(ev); box.style.cssText=`left:${l+r.left}px;top:${t+r.top}px;width:${w}px;height:${h}px`;
      };
      screenCanvas.onlostpointercapture=()=>{ box.remove(); screenCanvas.onpointermove=screenCanvas.onpointerup=null; };
      screenCanvas.onpointerup=run(async ev=>{
        const [l,t,w,h]=rect(ev); if(w<4||h<4) return;
        const crop=document.createElement('canvas'); crop.width=Math.round(w*sx); crop.height=Math.round(h*sy);
        crop.getContext('2d').drawImage(screenCanvas,-l*sx,-t*sy); dialog.close(); await pin(crop);
      });
    };
  });
  tab.onclick=run(async()=>{ state.open=true; layout(); await refresh(); });
  $('.close').onclick=()=>{ state.open=false; layout(); tab.focus(); };
  addEventListener('keydown',e=>{ if(e.key==='Escape' && state.open && !document.querySelector('dialog[open]')) $('.close').click(); });
  addEventListener('pageshow',run(async()=>{ Object.assign(state,JSON.parse(sessionStorage.getItem(store)||'{}')); layout(); if(state.open) await refresh(); }));
  layout();
})();
