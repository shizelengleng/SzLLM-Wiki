const {ipcRenderer}=require('electron')
window.addEventListener('DOMContentLoaded',()=>{
  const bar=document.createElement('div')
  bar.id='dock-controls'
  for(const [name,action] of [['−','less'],['＋','more'],['收起 ×','hide']]){
    const b=document.createElement('button')
    b.type='button'
    b.textContent=name
    b.title={less:'缩窄练习栏',more:'加宽练习栏',hide:'收起并保留作答'}[action]
    b.onclick=()=>ipcRenderer.send('wiki:dock',action)
    bar.append(b)
  }
  document.body.prepend(bar)
})
window.addEventListener('keydown',e=>{
  if(!e.isComposing&&e.keyCode!==229&&e.key==='Escape')ipcRenderer.send('wiki:dock','hide')
})

// Keep the native Wiki form and its submitter, validation and grading.
window.addEventListener('DOMContentLoaded',()=>{
 const bar=document.querySelector('#dock-controls')
 const css=document.createElement('style')
 css.textContent=`
 body>header,#pins,.reading aside,.lesson-rail,.reading .prose>:not(.item):not(h1),.practice>.learn:first-child{display:none!important}
 #dock-controls#dock-controls{display:flex;position:sticky;top:0;padding:8px;z-index:100;align-items:center;background:var(--ds-card,Canvas);border-bottom:1px solid var(--ds-line);gap:3px}
 #dock-controls#dock-controls button{width:30px;height:30px;background:transparent;color:inherit;margin:0;display:flex;align-items:center;justify-content:center;padding:6px;border:0;border-radius:7px;min-width:30px}
 #dock-controls#dock-controls button:hover{background:var(--ds-soft)}
 #dock-controls#dock-controls button svg{flex:none;width:16px!important;height:16px!important} #dock-controls#dock-controls button{padding:0!important;min-height:30px!important;border:none!important} html[data-skin] body main .exam label:has(input:checked) .letter{background:var(--ds-soft)!important;color:var(--ds-a)!important} #dock-controls strong{margin:0 auto 0 6px;font:600 14px "Microsoft YaHei UI"}
 #dock-controls button:focus-visible,.exam form button:focus-visible{outline:2px solid var(--ds-a);outline-offset:2px}
 .exam form textarea{field-sizing:content;min-height:84px;max-height:38vh;resize:vertical}
 .exam form .send{position:static;bottom:auto;display:flex;align-items:center;justify-content:space-between;gap:7px;flex-wrap:wrap;background:var(--ds-card,Canvas);padding:10px 4px;border-top:1px solid var(--ds-line);z-index:3}
 html[data-skin] body main .exam form .send button[name=confidence]{background:var(--ds-soft)!important;color:var(--ds-a)!important;border:1px solid var(--ds-line)!important;border-radius:var(--ds-radius)!important}
 .exam .send button:disabled{opacity:.52;cursor:default}
 .exam .send output{flex-basis:100%;font-size:12px;color:var(--ds-low);text-align:right}
 .exam form label:has(input[name=answer]:checked){box-shadow:inset 3px 0 var(--ds-a)}
 .exam h2[data-short]{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
 `
 document.head.append(css)
 const title=document.createElement('strong')
 title.textContent='随文练习'
 bar.prepend(title)
 const icon=(btn,path)=>{
   btn.setAttribute('aria-label',btn.title)
   btn.innerHTML='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+path+'"/></svg>'
 }
 bar.querySelectorAll('button').forEach((b,i)=>icon(b,['M5 12h14','M5 12h14M12 5v14','M5 5l14 14M19 5L5 19'][i]))
 for(const small of document.querySelectorAll('.item small')){
   const last=small.lastChild
   if(last?.nodeType===3&&last.textContent.includes('　'))last.textContent=last.textContent.split('　')[0]
 }
 const exam=document.querySelector('.exam')
 const skip=exam?.nextElementSibling
 if(skip?.matches('a')&&skip.textContent.includes('跳过')){
   skip.style.cssText='display:inline-flex;margin:12px 0;padding:8px 0;font-size:14px'
   exam.append(skip)
 }
 const pop=document.createElement('button')
 pop.title='独立小窗';pop.textContent='↗';pop.id='detach'
 pop.onclick=()=>ipcRenderer.send('wiki:dock','float')
 bar.lastElementChild.before(pop)
 ipcRenderer.on('wiki:mode',(_,v)=>{pop.textContent=v?'↙':'↗';pop.title=v?'放回侧栏':'独立小窗'})
 css.textContent+=`
 html body{margin:0!important;padding:0!important;max-width:none!important;overflow-wrap:anywhere}
 html body main,html body #practice-back{box-sizing:border-box;padding-inline:clamp(14px,4vw,28px)!important}
 html body main .reading .prose{width:100%!important;box-sizing:border-box;padding:0!important;min-width:0}
 html body main .reading .prose article.item{padding:16px!important;margin-block:14px!important}
 html body main .exam h2{font-size:18px!important;line-height:1.65!important;margin:12px 0!important}
 html body main .exam{padding:16px!important;box-sizing:border-box}
 html body main .exam form .send{position:static!important;padding-block:14px!important}
 html body main .practice a{position:static!important}
 `
 const form=document.querySelector('.exam form[action$="/answer"]')
 if(!form)return
 const fields=[...form.querySelectorAll('[name=answer]')]
 const send=form.querySelector('button[name=confidence]')
 if(!fields.length||!send)return
 const stem=form.closest('.exam').querySelector('h2')
 if(stem && stem.scrollHeight>2.1*parseFloat(getComputedStyle(stem).lineHeight)){
   const toggle=document.createElement('button')
   const show=expanded=>{
     stem.toggleAttribute('data-short',!expanded)
     toggle.title=expanded?'折叠题干':'展开题干'
     toggle.setAttribute('aria-expanded',String(expanded))
     icon(toggle,expanded?'m6 15 6-6 6 6':'m6 9 6 6 6-6')
   }
   show(true)
   toggle.onclick=()=>show(stem.hasAttribute('data-short'))
   title.after(toggle)
 }
 const status=document.createElement('output')
 send.parentElement.prepend(status)
 const choice=fields[0].matches('[type=radio],[type=checkbox]')
 if(choice&&stem){
   const exam=stem.closest('.exam')
   css.textContent+=`
   @media(min-width:820px){
     html body main:has(.exam),html body main .practice:has(.exam),html body main .exam{width:100%!important;max-width:1200px!important;box-sizing:border-box;margin-inline:auto!important}
     html body main .exam:not([data-split]){max-width:760px!important}
   }
   .exam[data-split]{display:grid!important;grid-template-columns:var(--stem-width) minmax(0,1fr);column-gap:24px;align-items:start}
   .exam[data-split]>:not(h2,form){grid-column:1/-1}
   .exam[data-split]>h2{grid-column:1;min-width:0}
   .exam[data-split]>form{grid-column:2;min-width:0;margin-top:0}
   .exam[data-split]>form label{overflow-wrap:anywhere}
   `
   let frame
   const adapt=()=>{
     cancelAnimationFrame(frame)
     frame=requestAnimationFrame(()=>{
       exam.removeAttribute('data-split')
       const rem=parseFloat(getComputedStyle(document.documentElement).fontSize)
       const style=getComputedStyle(exam)
       const available=Math.min(1200,exam.parentElement.clientWidth)-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight)-24
       const min=23*rem
       if(available<2*min||stem.hasAttribute('data-short'))return
       const base=Math.min(available,46*rem)
       function measure(node){
         const prev=node.style.cssText
         const heights=new Map()
         return {min,preferredMin:min,max:Math.min(available-min,42*rem),height(w){
           if(!heights.has(w)){
             node.style.cssText+=';box-sizing:border-box!important;width:'+w+'px!important;max-width:none!important'
             heights.set(w,node.scrollWidth>w+2?1e6:node.offsetHeight)
             node.style.cssText=prev
           }
           return heights.get(w)
         }}
       }
       const question=measure(stem),answer=measure(form)
       const triggered=twoColumnTriggered(question.height(base),answer.height(base))
       const result=solveQuestionLayout({available,base,stackedNeed:0,columns:{triggered,question,answer}})
       if(result.kind==='columns'&&question.height(result.question)<1e6&&answer.height(result.answer)<1e6){
         exam.style.setProperty('--stem-width',result.question+'px')
         exam.setAttribute('data-split','')
       }
     })
   }
   window.addEventListener('resize',adapt)
   document.fonts.ready.then(adapt)
   new MutationObserver(adapt).observe(stem,{attributes:true,attributeFilter:['data-short']})
   form.addEventListener('toggle',adapt,true)
   form.addEventListener('input',adapt)
 }
 function update(){
   const n=fields.filter(x=>choice?x.checked:x.value.trim()).length
   send.disabled=choice?!n:n!==fields.length
   status.textContent=(choice?'已选 '+n+' 项':fields.length>1?'已答 '+n+' / '+fields.length:fields[0].value.length+' / '+fields[0].maxLength+' 字')+(send.disabled?' · 请完成作答':' · Ctrl + Enter 提交')
 }
 form.addEventListener('input',update)
 window.addEventListener('pageshow',update)
 update()
 form.addEventListener('keydown',e=>{
   if(e.isComposing||e.key!=='Enter'||!e.ctrlKey)return
   e.preventDefault()
   if(!e.repeat&&!send.disabled)form.requestSubmit(send)
 })
})
