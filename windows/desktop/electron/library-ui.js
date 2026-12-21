 ;(()=>{
 if(typeof SIDEBAR_BOOT!=='undefined'&&location.pathname.endsWith('/study')){
   window.addEventListener('click',e=>{
     const link=e.target.closest?.('a[href]')
     if(!link||link.origin!==location.origin||!link.pathname.startsWith(new URL('read/',location.href).pathname)||!/^\d+$/.test(link.pathname.split('/').pop()))return
     e.preventDefault();e.stopImmediatePropagation()
     ipcRenderer.send('source:open',link.href)
   },true)
 }
 const make=(tag,cls,text)=>{const n=document.createElement(tag);n.className=cls;if(text)n.textContent=text;return n}
 const css=`
 html[data-skin] body main .reading .prose:has(#content){
 background:var(--ds-card)!important;color:var(--ds-fg)!important;--sheet:var(--ds-card);--text:var(--ds-fg);--heading:var(--ds-fg)}
 html[data-skin] body main .reading .prose :is(h1,#content,#content .paragraph,#content li,#content strong,#content h2,#content h3){color:var(--ds-fg)!important}
 html[data-skin] body main .reading .prose #content a{color:var(--ds-a)!important}
 html[data-skin] body main .regionSheet button.regionNote{padding:0!important;min-height:0!important;min-width:0!important;border:1.5px solid #c27e0c!important;border-radius:2px!important;background:transparent!important;box-shadow:none!important}
 html[data-skin] body main .regionSheet button.regionNote:is(:hover,:focus-visible,.pending){outline:2px solid #f6ad28;outline-offset:1px}
 html[data-skin] body main.reader-page{max-width:1100px!important;padding:14px clamp(10px,2vw,28px)!important;margin-inline:auto!important;box-sizing:border-box}
 .reader-page .book-tools{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin-bottom:12px;padding-bottom:10px;border-bottom:1px solid var(--ds-line)}
 html body main.reader-page .book-tools h1{font:600 17px/1.45 system-ui!important;letter-spacing:0;text-align:left;margin:0!important;flex:1 1 240px;min-width:0;text-overflow:ellipsis;overflow:hidden;white-space:nowrap;color:var(--ds-fg)!important}
 html body main.reader-page .book-tools :is(nav,form){display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:13px;padding:0;margin:0;justify-content:start}
 
 html body main.reader-page .book-tools{display:grid;grid-template-columns:minmax(0,1fr);gap:10px;position:relative;z-index:5}
 .book-head,.book-controls{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
 
 html body main.reader-page .page-scroll:has(.page-strip[data-mode=flow]){padding-right:78px}
 html body main.reader-page .page-strip[data-mode=flow]{gap:6px}
 html body main.reader-page .page-strip[data-mode=flow] figure{position:relative}
 html body main.reader-page .page-strip[data-mode=flow] figure>figcaption{position:absolute;left:calc(100% + 5px);top:8px;display:grid;gap:6px;width:70px;padding:0;font-size:12px;text-align:center;line-height:1.5;z-index:2}
 html body main.reader-page .page-strip[data-mode=flow] figcaption :is(a,button){width:70px!important;min-width:0!important;margin:0!important;padding:5px 2px!important;font-size:12px!important;white-space:nowrap!important;box-sizing:border-box}
 .book-controls{justify-content:center;gap:10px 22px;background:var(--ds-soft);border-radius:12px;padding:8px}
 html body main.reader-page .book-tools .book-head h1{flex:1 1 160px}
 .book-head>details[open]{position:absolute;top:40px;right:0;z-index:10;max-height:55vh;overflow:auto;width:min(420px,95%);padding:14px!important;background:var(--ds-card)!important;box-shadow:0 6px 28px #0003;border-radius:12px}
 .book-head>details>*{display:block;margin:6px}
 .book-head>details:not([open])>:not(summary){display:none}
 .book-controls .page-layout{flex-wrap:wrap}
 .book-tools input[type=number]{width:68px}
 .book-tools details{font-size:13px;cursor:pointer}
 .book-tools details[open]{flex:1 0 100%}
 html body main.reader-page :is(.copyEditor,.backlinks,.book-tools details){margin:0;padding:5px;background:transparent;color:var(--ds-low);border:0}
 html body main.reader-page .book-tools a{color:var(--ds-a)!important}
 html body main.reader-page .regionSheet{display:block;width:100%;margin:auto;box-shadow:0 5px 24px #0002}
 .reader-page .regionSheet img.original{width:100%;display:block;margin:0}
 body .marginPanel{background:var(--ds-card);color:var(--ds-fg)}
 body .marginPanel textarea{color:var(--ds-fg);background:var(--ds-base)}
 html[data-source-window] body>header{display:none!important}
 html[data-source-window] body{padding:0;margin:0}
 .book-switch{display:flex;gap:6px;margin:12px 0;flex-wrap:wrap}
 html[data-skin] body main .library .book-switch button[aria-pressed=true]{background:var(--ds-soft)!important;color:var(--ds-a)!important;border-color:var(--ds-a)!important}
 .book-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(168px,1fr));gap:24px 18px;margin-top:18px}
 html body main .library .book-grid article{display:block;margin:0;padding:0;border:0;min-width:0;overflow-wrap:anywhere}
 .book-grid article:has(.book-cover) b{display:none}
 html body main .library .book-grid article:has(.hit) b{display:block}
 html body main .library a.book-cover{position:relative;isolation:isolate;display:flex;flex-direction:column;align-items:start;justify-content:space-between;aspect-ratio: .75;box-sizing:border-box;padding:11% 9% 9% 13%;background:var(--cover);color:#fffaf0!important;border-radius:3px 9px 9px 3px;box-shadow:inset 5px 0 #0002,inset 7px 0 #fff2,0 6px 12px #0002;text-decoration:none;overflow:hidden;margin:0 0 12px}
 .book-cover:after{content:'';position:absolute;width:97%;aspect-ratio:1;right:-36%;bottom:-22%;background:repeating-radial-gradient(circle,transparent 0 7%,#fff5 7.4% 8%);border-radius:var(--cut);transform:rotate(28deg);z-index:-1}
 html[data-skin] body main .library a.book-cover :is(span,em){color:#fffaf0!important}.book-cover span{font:600 20px/1.42 'Songti SC',SimSun,serif;overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:5;-webkit-box-orient:vertical;overflow:hidden}
 .book-cover em{font:600 11px/1.5 system-ui;letter-spacing:.16em}
 .book-cover:hover{outline:2px solid var(--ds-a);outline-offset:3px}
 .library .book-desk{display:grid;grid-template-columns:minmax(215px,31%) minmax(0,1fr);gap:20px;margin-top:14px;align-items:start}
 .book-list{max-height:65vh;overflow:auto}
 html body main .library .book-list article{display:flex;align-items:center;gap:10px;padding:10px 4px;margin:0;cursor:pointer;overflow-wrap:anywhere}
 html body main .library .book-list article[aria-current=true]{box-shadow:inset 3px 0 var(--ds-a)}
 .book-list article small{display:none}
 html body main .library .book-list a.book-cover{width:44px;flex:none;padding:5px;margin:0}
 .book-list .book-cover span{display:none}
 .book-stage{min-width:0;overflow-wrap:anywhere}
 .book-stage img{width:100%;display:block}
 .book-stage .preview-body{max-height:60vh;overflow:auto;margin:12px 0;white-space:pre-wrap;line-height:1.9}
 .book-stage a{margin-right:12px}
 @media(max-width:820px){.library .book-desk{display:block}.book-list{max-height:24vh;margin-bottom:16px}}
 `
 window.addEventListener('DOMContentLoaded',()=>{
 const style=make('style','',css);document.head.append(style)
 const main=document.querySelector('main')
 if(!main)return
 if(/\/read\/\d+$/.test(location.pathname)){
   const h=main.querySelector('h1'),nav=main.querySelector('nav.pager')
   if(!nav||!h)return
   main.classList.add('reader-page')
   const img=main.querySelector('img.original')
   if(img){
     const fail=()=>{
       if(main.querySelector('.preview-error'))return
       const msg=make('p','preview-error','原页加载失败。')
       const retry=make('button','','重试')
       retry.onclick=()=>{msg.remove();img.hidden=false;img.src=img.src}
       msg.append(retry)
       const alt=nav.querySelector('a[href*="view=text"]')
       if(alt){const a=alt.cloneNode(true);a.textContent='阅读文字版';msg.append(a)}
       img.hidden=true;main.append(msg)
     }
     img.addEventListener('error',fail)
     if(img.complete&&!img.naturalWidth)fail()
   }
   const bar=make('div','book-tools')
   const head=make('div','book-head'),controls=make('div','book-controls')
   h.before(bar);h.title=h.textContent;bar.append(head,controls);head.append(h)
   if(typeof SIDEBAR_BOOT==='undefined'){
     document.documentElement.dataset.sourceWindow=''
     const full=make('button','','在主窗口阅读')
     full.onclick=()=>ipcRenderer.send('source:full');head.append(full)
   }
   const more=make('details','');more.append(make('summary','','更多阅读工具'))
   for(const a of nav.querySelectorAll('a'))if(/关联文本|转换文本/.test(a.textContent))more.append(a)
   for(const item of main.querySelectorAll(':scope>nav.pager,:scope>.regionToggle,:scope>.copyEditor'))(item.matches('nav')?controls:item.matches('.copyEditor')?more:head).append(item)
   const back=main.querySelector('.backlinks')
   if(back){const d=make('details','');d.append(make('summary','','关联 Wiki · '+back.querySelectorAll('a').length),back);more.append(d)}
   if(more.children.length>1)head.append(more)
   const align=()=>{
     const layout=main.querySelector('.page-layout')
     if(layout&&layout.parentElement!==controls)controls.append(layout)
     const ask=controls.querySelector('[data-discussion]')
     if(ask)head.insertBefore(ask,more)
   }
   align()
   new MutationObserver(align).observe(main,{childList:true,subtree:true})
 }
 const lib=main.querySelector('.library')
 if(!lib)return
 const rows=[...lib.querySelectorAll(':scope>article')]
 if(!rows.length)return
 const key='sz.library.mode',controls=make('div','book-switch'),area=make('div','')
 lib.append(controls,area)
 const books=rows.map(row=>{
   const a=row.querySelector('b a')
   if(!a)return {row}
   const title=a.textContent.replace(/(\.\w{2,5}){1,2}$/,'').replaceAll('_',' ')
   const cover=make('a','book-cover');cover.href=a.href;cover.title=a.textContent
   const seed=Array.from(title).reduce((x,c)=>(31*x+c.codePointAt(0))>>>0,0)
   cover.style.setProperty('--cover',['#36466c','#863e30','#265b54','#594471','#84521e','#24516a'][seed%6])
   cover.style.setProperty('--cut',['50%','5%','45% 0'][seed%3])
   cover.append(make('span','',title),make('em','',row.querySelector('.filetype')?.textContent||'原文'))
   return {row,a,cover,title}
 })
 let pending
 async function preview(book,stage){
   pending?.abort();const task=pending=new AbortController()
   for(const b of books)b.row.setAttribute('aria-current',String(b===book))
   const link=book.a.cloneNode(true);link.textContent='打开阅读页 ↗'
   const body=make('div','preview-body','正在读取原页…')
   stage.replaceChildren(make('h3','',book.title),link,body)
   try{
     const response=await fetch(book.a.href,{signal:task.signal})
     if(!response.ok)throw Error()
     const doc=new DOMParser().parseFromString(await response.text(),'text/html')
     if(task!==pending)return
     const img=doc.querySelector('img.original')
     if(img){const page=make('img','');page.alt=book.title;page.src=new URL(img.getAttribute('src'),response.url);body.replaceChildren(page)}
     else{
       const text=doc.querySelector('.folioBody')||doc.querySelector('main').cloneNode(true);text.querySelectorAll('.backlinks,.folioBar').forEach(n=>n.remove())
       text.querySelectorAll('script,style,h1,nav,.copyEditor').forEach(n=>n.remove())
       body.textContent=text.textContent.trim().slice(0,12000)||'请打开阅读页查看。'
     }
     const refs=make('details','');refs.append(make('summary','','关联 Wiki'));if(doc.querySelector('.backlinks a'))stage.append(refs);for(const a of doc.querySelectorAll('.backlinks a')){const dest=make('a','',a.textContent);dest.href=a.href;refs.append(dest)}
   }catch{if(task===pending)body.textContent='预览不可用，请打开阅读页。'}
 }
 function render(mode){
   pending?.abort();area.replaceChildren()
   const desk=mode==='desk',plain=mode==='list'
   area.className=desk?'book-desk':''
   const list=make('div',desk?'book-list':plain?'':'book-grid'),stage=make('div','book-stage')
   area.append(list);if(desk)area.append(stage)
   for(const b of books){
     const {row,a,cover}=b
     const paired=a&&/\.txt$/i.test(a.textContent)&&books.some(other=>other.a&&other!==b&&/\.(pdf|pptx?|docx?)$/i.test(other.a.textContent)&&other.a.textContent.replace(/\.(pdf|pptx?|docx?)$/i,'')===a.textContent.slice(0,-4))
     if(!plain&&paired){row.remove();continue}
     row.removeAttribute('aria-current');row.onclick=null
     if(a){
       row.querySelector('.filetype').style.display=plain?'':'none'
       cover.remove();if(!plain)row.prepend(cover)
       if(desk)row.onclick=e=>{
         if(e.ctrlKey||e.metaKey||e.target.closest('a:not(.book-cover)')&&e.target.closest('a')!==a)return
         e.preventDefault();preview(b,stage)
       }
     }
     list.append(row)
   }
   const first=books.find(b=>b.a&&b.row.isConnected)
   if(desk&&first)preview(first,stage)
   for(const btn of controls.children)btn.setAttribute('aria-pressed',String(btn.dataset.mode===mode))
 }
 for(const [mode,title] of [['grid','藏书架'],['desk','文献台'],['list','列表']]){
   const btn=make('button','',title);btn.dataset.mode=mode
   btn.onclick=()=>{render(mode);localStorage.setItem(key,mode)}
   controls.append(btn)
 }
 render(location.search.includes('q=')?'list':localStorage.getItem(key)||'grid')
 })
})()
