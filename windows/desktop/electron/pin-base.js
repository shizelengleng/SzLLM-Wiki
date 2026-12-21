const {ipcRenderer}=require('electron')
window.addEventListener('DOMContentLoaded',()=>{
 const root=document.querySelector('#pins')
 if(!root){document.body.textContent='当前课程未启用贴图。';return}
 const $=s=>root.querySelector(s)
 const css=document.createElement('style')
 css.textContent=`
 html,html.pin-docked,html body{margin:0!important;padding:0!important;width:100%!important;max-width:none!important;overflow:hidden}
 body>:not(#pins){display:none!important}
 #pins#pins,#pins #pin-panel{display:flex!important;position:fixed!important;inset:0!important;flex-direction:column;width:100%!important;height:100dvh!important;max-width:none!important;max-height:none!important;border-radius:0!important;box-sizing:border-box;box-shadow:none!important;background:var(--ds-card,Canvas)!important;color:var(--ds-fg,CanvasText)!important;border:0!important;border-left:1px solid var(--ds-line)!important}
 #pins .pin-scroll{padding:18px!important;overflow:auto;min-height:0}
 #pins .pin-head{padding:10px 16px!important;cursor:auto}
 #pins .pin-row{gap:8px!important;flex-wrap:wrap;margin-block:8px}
 #pins .pin-tab,#pins [hidden]{display:none!important}
 #pins #pin-panel :is(button,select,input,textarea){background:var(--ds-soft,Canvas)!important;color:var(--ds-a,CanvasText)!important;border:1px solid var(--ds-line)!important;min-height:34px;border-radius:9px!important;max-width:100%;box-sizing:border-box}
 #pins #pin-panel :is(b,strong,small,a,.pin-empty,.history,.share-box,.pin-head,.pin-card){color:inherit!important;background:transparent!important}
 #pins #pin-panel button:hover{background:var(--ds-hover)!important}
 #pins .deep{width:100%;margin:12px 0}
 #pins .preview canvas{max-height:34vh;object-fit:contain}
 `
 document.head.append(css)
 const status=$('[role=status]')
 $('.connector-help')?.remove()
 $('.pin-tab').click()
 const mode=$('.mode')
 let floating=false
 const update=()=>{
   const has=!$('.pin-card').hidden&&!$('.preview').hidden
   const set=(s,text)=>{if($(s).textContent!==text)$(s).textContent=text}
   set('.deep',has?'将选中图片带到 DeepSeek ↗':'打开 DeepSeek ↗')
   set('.guide',has?'自动填写解释提示词，确认后自行发送。':'框选或导入图片后，可以带图提问。')
   set('.mode',floating?'放回侧栏':'独立小窗')
 }
 new MutationObserver(update).observe(root,{childList:true,subtree:true,attributes:true,attributeFilter:['hidden']})
 update()
 ipcRenderer.on('wiki:mode',(_,v)=>{floating=v;update()})
 $('.pin-head strong').onpointerdown=null
 mode.onclick=()=>ipcRenderer.send('wiki:dock','float')
 $('.close').onclick=()=>ipcRenderer.send('wiki:dock','hide')
 $('.snap').onclick=()=>ipcRenderer.send('wiki:snap')
 ipcRenderer.on('wiki:image',(_,png)=>{
   const dt=new DataTransfer()
   dt.items.add(new File([Uint8Array.from(atob(png.split(',')[1]),x=>x.charCodeAt(0))],'截图.png',{type:'image/png'}))
   const input=$('input[type=file]');input.files=dt.files;input.dispatchEvent(new Event('change'))
 })
 const image=()=>!$('.pin-card').hidden&&!$('.preview').hidden?$('.preview canvas').toDataURL():''
 $('.deep').onclick=async()=>{
   try{status.textContent=await ipcRenderer.invoke('wiki:ask','open',image())}catch{status.textContent='小窗启动失败，请重试。'}
 }
 $('.copy').onclick=async()=>{
   if(!image())return
   try{await ipcRenderer.invoke('wiki:copy-pin',image());status.textContent='图片已复制'}catch{status.textContent='复制失败'}
 }
 const reply=text=>{
   if(!$('.notes').hidden&&!$('textarea').value.trim()){
     $('details').open=true;$('textarea').value=text;$('textarea').dispatchEvent(new Event('input'))
     $('textarea').focus();status.textContent='核对回复后点击保存'
   }else{
     const preview=document.createElement('textarea');preview.value=text;preview.readOnly=true
     status.replaceChildren('请先复制回复，原草稿已保留。',preview)
   }
 }
 ipcRenderer.on('wiki:reply',(_,text)=>reply(text))
 const question=document.createElement('input'),vision=document.createElement('button')
 question.placeholder='关于这张图的问题（可选）'
 question.maxLength=1200
 question.style.cssText='width:100%;box-sizing:border-box;padding:8px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:8px'
 vision.textContent='WorkBuddy 识图 · 可能消耗积分'
 $('.guide').after(question,vision)
 const sync=()=>{const hide=$('.pin-card').hidden||$('.preview').hidden; for(const el of [question,vision])if(el.hidden!==hide)el.hidden=hide}
 new MutationObserver(sync).observe(root,{subtree:true,attributes:true,attributeFilter:['hidden']})
 sync()
 vision.onclick=async e=>{
   if(!e.isTrusted||vision.disabled)return
   const png=image(),ask=question.value
   if(!png)return
   vision.disabled=true
   status.textContent='正在读图…'
   try{
     const r=await ipcRenderer.invoke('wiki:vision',png,ask)
     if(r.error)status.textContent=r.error
     else if(image()===png&&question.value===ask)reply(r.text)
     else{const view=document.createElement('textarea');view.readOnly=true;view.value=r.text;status.replaceChildren('上一张图的回答',view)}
   }catch{status.textContent='识图失败，请重试。'}
   finally{vision.disabled=false}
 }
 const browser=document.createElement('button')
 browser.textContent='系统浏览器 ↗'
 browser.onclick=()=>ipcRenderer.invoke('wiki:ask','browser')
 $('.guide').after(browser)
})



