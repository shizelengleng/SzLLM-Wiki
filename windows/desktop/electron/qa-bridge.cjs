globalThis.studyExplainPrompt='请结合截图和我的追问，用通俗的中文解释。先说清关键概念，再结合题目逐步说明为什么这样做，指出容易混淆的地方。看不清的条件请先问我。\n';
function readStudyTurns() {
  const turns = [];
  const messages = [...document.querySelectorAll('.ds-message')];
  for (let i=0; i+1<messages.length; i+=2) {
    const student=messages[i], reply=messages[i+1];
    const body=reply.querySelector('.ds-assistant-message-main-content');
    if (student.querySelector('.ds-markdown,.ds-think-content') || !body) {
      if (i+2===messages.length && !body) break;
      throw Error('无法确认问答顺序，请加载完整对话后重试');
    }
    const clone=body.cloneNode(true);
    for (const el of clone.querySelectorAll('button,script,style,.ds-think-content,[aria-hidden=true]:not(.katex-html)')) el.remove();
    for (const math of clone.querySelectorAll('.katex')) {
      const tex=math.querySelector('annotation')?.textContent;
      if (tex) math.replaceWith('$'+tex+'$');
    }
    for (const br of clone.querySelectorAll('br')) br.replaceWith('\n');
    for (const el of clone.querySelectorAll('p,div,li,tr,pre,h1,h2,h3,h4')) el.append('\n');
    for (const el of clone.querySelectorAll('th,td')) el.append('\t');
    const answer=clone.textContent.replace(/\n{3,}/g,'\n\n').trim();
    if (answer) turns.push({question:globalThis.studyExplainPrompt && student.innerText.trim().startsWith(globalThis.studyExplainPrompt.trim()) ? student.innerText.trim().slice(globalThis.studyExplainPrompt.trim().length).trim() : student.innerText.trim(),answer});
  }
  return turns;
}


  const prompt=globalThis.studyExplainPrompt;
  const chatPage=()=>/^\/(?:a\/chat(?:\/s\/[\w-]+)?\/?)?$/.test(location.pathname);
  function find(){
    const fields=[...document.querySelectorAll('textarea,[contenteditable=true],[contenteditable=plaintext-only]')]
      .filter(el=>el.getBoundingClientRect().width>40 && el.getBoundingClientRect().height>8 && !el.disabled && !el.readOnly && !el.closest('[role=dialog],aside,[role=search]') && getComputedStyle(el).visibility!=='hidden');
    return fields.find(el=>el.id==='chat-input'||/deepseek|发送消息|输入消息/i.test(el.placeholder||'')) || fields.at(-1);
  }
  const read=el=>el.isContentEditable?el.innerText:el.value;
  function write(el,text){
    el.focus();
    if(el.isContentEditable)el.textContent=text;
    else Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(el,text);
    el.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertText',data:text}));
    if(el.isContentEditable){const range=document.createRange();range.selectNodeContents(el);range.collapse(false);getSelection().removeAllRanges();getSelection().addRange(range);}
  }
  function attach(el,png,paste=false){
    const bytes=Uint8Array.from(atob(png.split(',')[1]),c=>c.charCodeAt(0));
    const transfer=new DataTransfer();
    transfer.items.add(new File([bytes],'SzLLM-Wiki.png',{type:'image/png'}));
    const picker=[...document.querySelectorAll('input[type=file]')].filter(i=>!i.disabled && !i.files.length && !i.closest('[role=dialog]'))
      .find(i=>/image|\.png/i.test(i.accept) || !i.accept);
    if(picker && !paste){
      picker.files=transfer.files;
      picker.dispatchEvent(new Event('input',{bubbles:true}));
      picker.dispatchEvent(new Event('change',{bubbles:true}));
    } else {
      el.focus();
      el.dispatchEvent(new ClipboardEvent('paste',{clipboardData:transfer,bubbles:true,cancelable:true}));
    }
  }
  const {ipcRenderer}=require('electron')
if(process.isMainFrame&&location.origin==='https://chat.deepseek.com'){
window.addEventListener('DOMContentLoaded',()=>{
 const btn=document.createElement('button')
 btn.id='sz-bridge'
 btn.style.cssText='position:fixed;right:12px;top:54px;z-index:2147483646;border:1px solid #8885;border-radius:12px;background:Canvas;color:CanvasText;padding:7px 12px;max-width:80%;cursor:pointer'
 document.body.append(btn)
 let busy=false
 btn.onclick=e=>{
   if(!e.isTrusted)return
   try{
     const turn=readStudyTurns().at(-1)
     if(!turn)throw Error('尚无完整回答')
     ipcRenderer.send('wiki:reply',turn.answer.slice(0,32000))
     btn.textContent='已带回贴图页 · 请核对保存'
   }catch(err){btn.textContent=err.message}
 }
 btn.textContent='Wiki · 带回最近回答'
 async function fill(){
   if(busy)return
   busy=true
   try{
     const field=find()
     if(!field||!chatPage())return
     if(document.querySelector('.ds-message')||read(field).trim()){
       if(await ipcRenderer.invoke('wiki:pending'))btn.textContent='有待贴图片 · 请新建空白对话'
       return
     }
     const png=await ipcRenderer.invoke('wiki:take')
     if(!png)return
     if(!field.isConnected||read(field).trim())return
     attach(field,png)
     write(field,prompt)
     btn.textContent='检查附图 · 点击带回最近回答'
   }catch{btn.textContent='请手动粘贴图片'}finally{busy=false}
 }
 ipcRenderer.on('wiki:fill',fill)
 setInterval(fill,1500)
 fill()
})
}