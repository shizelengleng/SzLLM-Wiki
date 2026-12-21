const {ipcRenderer}=require('electron')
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

;(()=>{
 if(/[/](home|subject)[/]?$/.test(location.pathname))return
 const palettes={
 linen:['暖瓷','#f6f4ee','#fffefa','#302f2c','#6c665f','#87522c','#97453b'],
 mist:['松石','#edf3f0','#fafffc','#203a36','#526962','#126857','#a1512b'],
 iris:['藤雾','#f1f0f7','#fdfcff','#34314b','#67647c','#594d99','#934967'],
 dusk:['暮蓝','#101925','#182435','#e4ecf3','#afbed1','#98dacc','#ffcb8d'],
 ink:['墨岩','#1b1b1e','#262629','#f0ebea','#bcb8b8','#d6b7ff','#ffbb91']
 }
 const accents={auto:['随主题'],jade:['湖绿','#136653','#91e1cb'],blue:['靛蓝','#3855a1','#afc7ff'],rose:['蔷薇','#9e3758','#ffb2c6'],amber:['琥珀','#884707','#ffd099']}
 const system=matchMedia('(prefers-color-scheme:dark)')
 let root
 window.addEventListener('DOMContentLoaded',()=>{
   const aside=document.querySelector('.reading:not(.wiki-overview)>aside:has(>form.search)')
   if(!aside||new URLSearchParams(location.search).get('find'))return
   const toggle=document.createElement('button')
   toggle.type='button'
   toggle.className='wiki-index-toggle'
   aside.id ||= 'wiki-course-index'
   toggle.setAttribute('aria-controls',aside.id)
   const show=open=>{
     aside.classList.toggle('wiki-index-folded',!open)
     toggle.setAttribute('aria-expanded',String(open))
     toggle.textContent=open?'收起目录':'搜索与知识点目录'
   }
   toggle.onclick=()=>show(toggle.getAttribute('aria-expanded')!=='true')
   show(false)
   aside.before(toggle)
 })
 let current,render
 function apply(p){
   current=p;root=document.documentElement;if(!root)return
   const name=p.palette==='system'?(system.matches?'dusk':'linen'):p.palette==='auto'?(({night:'dusk',mist:'mist'})[root.dataset.reader]&&(document.querySelector('#content,#dock-controls')?({night:'dusk',mist:'mist'})[root.dataset.reader]:null)||'linen'):p.palette
   const [,base,card,fg,low,primary,hint]=palettes[name]
   const dark=['dusk','ink'].includes(name)
   const a=accents[p.accent][dark?2:1]||primary
   for(const [key,value] of Object.entries({base,card,fg,low,a,hint,mode:dark?'dark':'light',radius:{soft:'9px',square:'4px',round:'22px'}[p.shape],height:p.density==='compact'?'30px':'36px'}))root.style.setProperty('--ds-'+key,value)
   root.dataset.skin=name;root.dataset.scheme=p.palette
   root.dataset.density=p.density
   root.dataset.motionDesktop=p.motion
   render?.()
 }
 const cacheKey='wiki.desktop.paint.v1'
 const mainView=typeof SIDEBAR_BOOT!=='undefined'
 let first
 try{first=JSON.parse(sessionStorage.getItem(cacheKey))}catch{}
 const initial=mainView?ipcRenderer.invoke('wiki:appearance','read').catch(()=>null):null
 function prepare(){
   const html=document.documentElement
   if(!html)return false
   if(first&&accents[first.accent]&&['auto','system',...Object.keys(palettes)].includes(first.palette)){
     apply(first)
     html.style.backgroundColor='var(--ds-base)'
   }
   html.style.visibility='hidden'
   const show=()=>html.style.removeProperty('visibility')
   const timer=setTimeout(show,1200)
   window.addEventListener('DOMContentLoaded',async()=>{
     if(initial)await initial
     requestAnimationFrame(()=>{clearTimeout(timer);show()})
   },{once:true})
   return true
 }
 if(!prepare()){
   const obs=new MutationObserver(()=>{if(prepare())obs.disconnect()})
   obs.observe(document,{childList:true})
 }
 system.addEventListener('change',()=>{if(current)apply(current)})
 ipcRenderer.on('desktop-theme',(_,p)=>apply(p))
 window.addEventListener('DOMContentLoaded',async()=>{
 if(current)apply(current)
 const style=document.createElement('style')
 style.textContent=`
 html[data-skin]{--ds-soft:color-mix(in srgb,var(--ds-a) 12%,var(--ds-card));--ds-line:color-mix(in srgb,var(--ds-fg) 16%,var(--ds-card));--ds-hover:color-mix(in srgb,var(--ds-a) 18%,var(--ds-card));scrollbar-color:var(--ds-line) transparent}
 html[data-skin],html[data-skin].lh[data-reader]:has(#content){--paper-lh:var(--ds-base);--fg-lh:var(--ds-fg);--low-lh:var(--ds-low);--on-lh:var(--ds-a);--active-lh:var(--ds-soft);--hair-lh:var(--ds-line);background:var(--ds-base)}
 html[data-skin] body,html[data-skin].lh[data-reader] body:has(#content){--fg:var(--ds-fg);--ink:var(--ds-fg);--line:var(--ds-line);--muted:var(--ds-low);--tint:var(--ds-soft);color:var(--ds-fg);background:var(--ds-base);accent-color:var(--ds-a)}
 html[data-skin] body>header nav a,html[data-skin] #lhbar button{border-radius:var(--ds-radius)!important;min-height:var(--ds-height)!important}
 html[data-skin] body>header nav a[aria-current=true]{box-shadow:inset 0 0 0 1px var(--ds-line)!important}

 html[data-skin] #lhbar{gap:3px;background:var(--ds-card);border-color:transparent}
 html.lh[data-skin] body>header nav a[aria-current=true]{box-shadow:none!important;background:color-mix(in srgb,var(--ds-fg) 8%,transparent)!important;color:var(--ds-fg)!important}
 html.lh[data-skin] #lhfind small{font:11px "Segoe UI";padding:2px 5px;border-radius:5px;border:1px solid var(--ds-line)}
 html.lh[data-skin] .lhcap{font-size:12px;font-weight:500;letter-spacing:.04em}
 html.lh[data-skin] #lhbar #ds-open:before{background:none;border:1.5px solid currentColor;box-shadow:inset 6px 0 currentColor;width:12px;height:12px}
 html.lh[data-skin] #lhbar #ds-open{color:var(--ds-low)!important}
 
 html[data-skin] #lhbar #ds-open{margin-left:auto;flex:none;gap:6px;padding:4px 10px!important;color:var(--ds-a)!important}
 html[data-skin] #ds-open:before{content:'';width:14px;height:14px;background:linear-gradient(130deg,var(--ds-a) 50%,var(--ds-hint) 50%);border-radius:50%}
 html[data-skin] body main:not(:has(#appearance,.shelf,.cosmos,.edition,.traverse,.tides)) :is(button:not([class*=note i]):not([data-pick]):not([data-look]),a.pill,input[type=submit]),html[data-skin] #dock-controls button{border:1px solid var(--ds-line)!important;box-shadow:none!important;background:var(--ds-card)!important;color:var(--ds-fg)!important;padding:5px 12px!important;border-radius:var(--ds-radius)!important;font:500 14px/1.45 "Segoe UI","Microsoft YaHei UI",sans-serif!important;min-height:var(--ds-height);transition:background .14s,border-color .14s}
 html[data-skin] body main:not(:has(#appearance,.shelf,.cosmos,.edition,.traverse,.tides)) :is(button[type=submit],button[data-discussion],button[data-wiki-practice],.search button,.exam button[type=submit]){color:var(--ds-a)!important;background:var(--ds-soft)!important}
 html[data-skin] body main:not(:has(#appearance,.shelf,.cosmos,.edition,.traverse,.tides)) :is(button:not(.regionNote):not(:disabled),.pill):hover,html[data-skin] #dock-controls button:hover{color:var(--ds-a)!important;background:var(--ds-hover)!important;border-color:var(--ds-a)!important}
 html[data-skin] button:disabled{opacity:.56;cursor:not-allowed}
 html[data-skin] :focus-visible{outline:2px solid var(--ds-a);outline-offset:3px}
 html[data-skin] .reading aside :is(input,button){background:var(--ds-card);color:var(--ds-fg);border-color:var(--ds-line)}
 html[data-skin] .reading aside a[aria-current=true]{background:var(--ds-soft);color:var(--ds-a)}
 html[data-skin] .reading aside a[aria-current=false]:hover{background:var(--ds-soft);color:var(--ds-a)}
 html[data-skin] .reading aside .search{gap:5px}
 html[data-skin] .reading aside .search input{min-width:0}
 html[data-skin] .reading aside .search button{white-space:nowrap}
 html[data-skin]:not([data-scheme=auto]) .reading .prose:has(#content){--sheet:var(--ds-card);--text:var(--ds-fg);--heading:var(--ds-hint);--reader-link:var(--ds-a);--ink:var(--ds-fg);--muted:var(--ds-low);--line:var(--ds-line);--tint:var(--ds-soft);background:var(--ds-card);color:var(--ds-fg)}
 html[data-skin] .prose>nav.topics :is(a,button){color:var(--ds-low)!important;display:inline-flex;align-items:center;gap:6px}
 html[data-skin] .prose>nav.topics a:hover{color:var(--ds-a)!important;background:var(--ds-soft)!important}
 html[data-skin] .prose>nav.topics button[data-discussion],html[data-skin] .prose>nav.topics button[data-wiki-practice]{color:var(--ds-a)!important;background:var(--ds-soft)!important;padding:5px 11px!important}
 html[data-skin] button[data-discussion]:before{content:' ';display:inline-block;width:14px;height:14px;margin-right:4px;vertical-align:-2px;background:currentColor;clip-path:polygon(0 0,100% 0,100% 78%,45% 78%,14% 100%,14% 78%,0 78%,0 0,10% 10%,10% 68%,24% 68%,24% 81%,42% 68%,90% 68%,90% 10%,10% 10%)}
 html[data-skin] body main:not(:has(.shelf,.cosmos,.traverse,.tides,.edition)) :is(section,article,.source,.deskhead,.exam,.practice,.journal,.progressbox,.question-meta,.journal-filter,.journal-entry,textarea,input:not([type=radio],[type=checkbox]),select):not(#content *,[data-pick],.prose *){background:var(--ds-card);color:var(--ds-fg);border-color:var(--ds-line)}
 html[data-skin] body main :is(.exam,.practice,.journal) :is(label,summary,h2,small){color:var(--ds-fg)}
 html[data-skin] body main :is(.exam,.practice) label{background:var(--ds-card);border-color:var(--ds-line)}
 html[data-skin] body main :is(.exam,.practice) label:has(:checked){background:var(--ds-soft);border-color:var(--ds-a)}
 html[data-density=compact] body>header{gap:5px!important}
 html[data-skin] #appearance{--ink:#25354a;--fg:#252e38;--line:#d8dce0;--muted:#565f6c;color:#25354a;background:#fff}
 html[data-skin] body main #appearance button:is([aria-selected=true],[aria-pressed=true]){box-shadow:inset 0 0 0 2px #287567}

 .wiki-index-toggle{display:none!important}
 @media(max-width:640px){
  html[data-skin] .reading>aside.wiki-index-folded{display:none!important}
  html[data-skin] .reading>.wiki-index-toggle{display:block!important;margin:8px 0;padding:8px 12px;background:var(--ds-soft)!important;color:var(--ds-a)!important;border:1px solid var(--ds-line);border-radius:var(--ds-radius)}
  html[data-skin] body main .prose>nav.topics{display:flex!important;flex-direction:row!important;flex-wrap:wrap!important;gap:4px!important}
  html[data-skin] body main .prose>nav.topics :is(a,button){width:auto!important;flex:0 1 auto!important}
 }
 html[data-skin] body main .practice:has(> #changes){
  box-sizing:border-box;max-width:820px;margin:clamp(12px,4vw,48px) auto;
  padding:clamp(16px,4vw,44px);border:1px solid var(--ds-line);
  border-radius:var(--ds-radius);overflow-wrap:anywhere;line-height:1.75
 }
 html[data-skin] body main .practice:has(> #changes) :is(h1,h2,h3,summary,p,pre){color:var(--ds-fg)!important}
 html[data-skin] body main .practice:has(> #changes) a{color:var(--ds-a)!important}
 html[data-skin] body main .practice:has(> #changes) h1{text-align:left;margin:18px 0;font-size:clamp(24px,3vw,32px)}
 html[data-skin] body main .practice:has(> #changes) section{padding:12px 0;border:0;border-block:1px solid var(--ds-line);box-shadow:none}
 html[data-skin] body main .practice:has(> #changes) pre{background:var(--ds-soft)!important;padding:12px}
 html[data-skin] body main .practice:has(> #changes) form{display:flex;gap:8px;flex-wrap:wrap}
 html[data-skin] body main .practice:has(> #changes) button{color:var(--ds-a)!important;background:var(--ds-soft)!important}
 html[data-skin] body main .practice .deskhead{border-radius:18px;overflow:hidden;background:var(--ds-card)!important}
 html[data-skin] body main .practice .deskhead :is(h1,b),html[data-skin] body main .practice .deskgrid :is(h2,.chapter a,.route){color:var(--ds-fg)!important}
 html[data-skin] body main .practice :is(.deskhead,.deskgrid,.layout-link) :is(small,.mini,a:not(.pill,.route)){color:var(--ds-a)!important}
 html[data-skin] body main .practice .deskgrid :is(aside,.route,.chapter,.rule,.index-tools,.index-filters){background:var(--ds-card)!important;border-color:var(--ds-line)!important}
 html[data-skin] body main .practice .deskgrid :is(.chapter,.route):hover{background:var(--ds-soft)!important}
 html[data-skin] body main .practice .deskhead .progressbox{border-radius:12px;padding:10px 14px;min-width:230px;box-shadow:0 3px 15px #0001}
 html[data-skin] body main .practice .deskhead .actions a:first-child,html[data-skin] body main .index-filters button[aria-pressed=true]{background:var(--ds-soft)!important;color:var(--ds-a)!important;border-color:var(--ds-a)!important}
 html[data-skin] body main .practice:has(.deskhead){padding:12px;border-radius:16px}
 html[data-skin] body main .practice .deskgrid aside:before{background:none!important}
 html[data-skin] body main .practice .deskgrid :is(.route small,.index-filters span,.index-query){color:var(--ds-low)!important}
 html[data-skin] body main .practice .deskgrid input{color:var(--ds-fg)!important}
 html[data-skin] body main .practice .deskgrid :is(input,select){border-color:var(--ds-line)!important}
 html[data-skin] .prose>nav.topics button[data-discussion],html[data-skin] .prose>nav.topics button[data-wiki-practice]{border-radius:var(--ds-radius)!important}
 html[data-skin] body main .practice .deskgrid .route svg:first-child{background:var(--ds-soft)!important;color:var(--ds-a)!important}
 html[data-skin] body main .practice .deskhead .progressbox{display:flex!important;flex-flow:column;align-items:flex-start;gap:4px;width:fit-content}
 html[data-skin] body main .practice .deskhead .progressbox[hidden]{display:none!important}
 html[data-skin] body main .practice .deskhead .progressbox div{white-space:nowrap}
 html[data-skin] body main .practice .deskhead .progressbox b{display:inline;font-size:20px}
 html[data-skin] body main .practice .deskhead .progressbox small{line-height:1.45}
 html[data-skin] body main .practice .deskgrid input::placeholder{color:var(--ds-low)}

 html.lh body>header .quick-course,html.lh body>header .quick-course>div{position:static!important;inset:auto!important;transform:none!important;box-sizing:border-box;width:100%!important;min-width:0!important;max-width:100%!important;margin:0!important}
 html.lh body>header .quick-course>div{padding:4px;background:var(--ds-card);max-height:32vh;overflow:auto;box-shadow:none}
 html.lh body>header .quick-course>div a{white-space:normal!important;overflow-wrap:anywhere}
 html.lh body>header nav{min-height:0;overflow:auto;scrollbar-width:thin}
 html.lh #pins .pin-tab{display:none!important}
 html.lh #lhbar #ask-pins{margin-left:auto;flex:none;padding:5px 9px!important;color:var(--ds-a)!important}
 html.lh[data-skin] #lhbar #ask-pins+#ds-open{margin-left:0}
 html.lh body main .library{max-width:1040px!important;width:100%;margin:24px auto!important}
 html.lh body main .journal{min-height:calc(100vh - 108px)}
 html.lh #lhbar #ask-pins[aria-expanded=true]{background:var(--ds-soft)!important}
 html.lh #pin-panel,html.lh #pin-panel .pin-head{background:var(--ds-card)!important;color:var(--ds-fg)!important;border-color:var(--ds-line)!important}
 html.lh #pin-panel :is(button,a){background:var(--ds-soft)!important;color:var(--ds-a)!important;border-radius:var(--ds-radius)!important}
 html.lh #pin-panel :is(small,textarea,select){color:var(--ds-low)!important;background:var(--ds-card)!important}
 html.lh body:has(.shelf){background:var(--paper)!important;min-height:100vh}
 html.lh body:has(.shelf) main{background:transparent!important;color:inherit!important}
 html.lh body:has(.shelf) :is(header,#lhbar){color-scheme:var(--ds-mode)}
 html.lh body main :is(.library,.journal,.reading,.practice:has(.deskhead)){padding:clamp(16px,2vw,30px)!important;box-sizing:border-box;border-radius:16px;background:var(--ds-card)}
 html.lh body main .journal{width:100%;max-width:1040px!important;margin-inline:auto}
 html.lh body main .library .source{padding:16px 12px!important;overflow-wrap:anywhere}
 html.lh body main .reading aside{padding-right:10px;scrollbar-width:thin;scrollbar-gutter:stable;box-sizing:border-box}
 html.lh body main .reading aside .search{padding:3px 0 12px;align-items:stretch}
 html.lh body main .reading aside .search :is(input,button){height:36px;box-sizing:border-box}
 html.lh body main .prose>nav.topics{align-items:center;gap:6px;row-gap:8px;margin-bottom:18px}
 html.lh[data-skin] body main .prose>nav.topics :is(button,a){margin:0!important;padding:5px 9px!important;line-height:20px!important;text-decoration:none!important;border-radius:8px!important}
 html.lh[data-skin] body main .prose>nav.topics button{background:var(--ds-soft)!important;color:var(--ds-a)!important;border:1px solid transparent!important}
 html.lh body main .practice .deskhead .progressbox div{white-space:normal}
 html.lh body main .practice .deskhead .progressbox{max-width:100%;box-sizing:border-box}
 html[data-skin]{color-scheme:var(--ds-mode);--paper:var(--ds-card);--title:var(--ds-fg);--accent:var(--ds-a);--rule:var(--ds-line);--wash:var(--ds-soft)}
 html[data-skin] body main:not(:has(.shelf)){--paper:var(--ds-card);--title:var(--ds-fg);--accent:var(--ds-a);--soft:var(--ds-low);--rule:var(--ds-line);--wash:var(--ds-soft)}
 html[data-skin] body main :is(.exam,.journal,.library,.deskgrid,.deskhead,.reading aside,.prose>article.item,.call,.progressbox,.question-meta,.share-box,.source,.lesson-rail,.journal-entry,.journal-filter){
   background:var(--ds-card)!important;color:var(--ds-fg)!important;border-color:var(--ds-line)!important}
 html[data-skin] body main :is(.exam,.journal,.library,.deskgrid,.reading aside,.prose>article.item,.lesson-rail,.progressbox,.env-tools) :is(h1,h2,h3,summary,strong,b,label,.response-text){color:var(--ds-fg)!important}
 html[data-skin] body main :is(.exam,.journal,.library,.deskgrid,.reading aside,.lesson-rail,.prose>article.item) :is(small,time,.question-meta span,.meta,output){color:var(--ds-low)!important}
 html[data-skin] body main :is(.exam,.journal,.library,.reading aside,.lesson-rail,.prose>article.item) a:not(.pill),html[data-skin] body #practice-back{color:var(--ds-a)!important}
 html[data-skin] body main .reading .prose article.item a{color:var(--ds-fg)!important}
 html[data-skin] body main :is(.exam label,.exam details,.exam form,.exam .send,input:not([type=radio],[type=checkbox],[type=range]),select,textarea){color:var(--ds-fg)!important;background:var(--ds-card)!important;border-color:var(--ds-line)!important}
 html[data-skin] body main :is(.exam .letter,.exam label:has(:checked),.item .tag,.reading aside a[aria-current=true]){color:var(--ds-a)!important;background:var(--ds-soft)!important;border-color:var(--ds-line)!important}
 html[data-skin] body main :is(input,textarea)::placeholder{color:var(--ds-low);opacity:1}
 html[data-skin] body main.env-tools>article :is(b,small,em),html[data-skin] #pins #pin-panel [role=status],html[data-skin] #pins #pin-panel .share-status{color:var(--ds-fg)!important}
 html[data-skin] #pins #pin-panel :is(.history div,.share-box,.notes,.sample){background:var(--ds-card)!important;color:var(--ds-fg)!important;border-color:var(--ds-line)!important}
 html[data-skin] body main #appearance{--ink:var(--ds-fg);--fg:var(--ds-fg);--line:var(--ds-line);--muted:var(--ds-low);color:var(--ds-fg);background:var(--ds-card)}
 html[data-skin] body main #appearance :is(h1,h2,h3,summary,legend){color:var(--ds-fg)!important}
 html[data-skin] body main #appearance button:is([aria-selected=true],[aria-pressed=true]){box-shadow:inset 0 0 0 2px var(--ds-a)}
 html[data-skin] body main .reading .prose:has(#content){--heading:var(--ds-fg);--reader-link:var(--ds-a)}
 html[data-skin] body main .reading .prose #content :is(h1,h2,h3,h4){color:var(--ds-fg)}
 html[data-skin] body main .reading .prose :is(.refs,.study-slot){background:var(--ds-soft)!important;color:var(--ds-fg)!important;border-color:var(--ds-line)!important}
 html[data-skin] body main .reading .prose :is(.refs,.study-slot) :is(small,b,summary,div),html[data-skin] body main .reading .prose .lesson-source{color:var(--ds-fg)!important}
 html[data-skin] body main .reading .prose .refs a,html[data-skin] body main .practice .deskgrid .chapter i{color:var(--ds-a)!important}
 html[data-skin] body main.env-tools .visual-editor :is(.studio-heading small,.studio-target span,.presets small,.studio-actions small),html[data-skin] body main.env-tools>section:not(.visual-editor) small{color:var(--ds-low)!important}
 html[data-skin] body main.env-tools .visual-editor :is(.studio-nav,.studio-target,.swatches,.studio-actions,.tools,.studio-strip) button{color:var(--ds-fg)!important;background-color:var(--ds-card)!important;border-color:var(--ds-line)!important}
 html[data-skin] body main.env-tools .visual-editor :is(.studio-nav,.studio-target,.swatches,.studio-actions,.tools,.studio-strip) button:is(:hover,[aria-pressed=true],[aria-selected=true],.active){color:var(--ds-a)!important;background-color:var(--ds-soft)!important;box-shadow:inset 0 0 0 1px var(--ds-a)!important}
 html[data-skin] body main.env-tools>section:not(.visual-editor) :is(h2,h3,p,label,small,legend){color:var(--ds-fg)!important}
 html[data-skin] body main.env-tools>section:not(.visual-editor) a{color:var(--ds-a)!important}
 html[data-skin] body main.env-tools>section:not(.visual-editor) button,html[data-skin] body main.env-tools>article a.pill{color:var(--ds-a)!important;background:var(--ds-soft)!important;border-color:var(--ds-line)!important}
 html[data-skin] body main.env-tools .studio-title :is(small,strong){color:#fff!important;background:#122238;border-radius:6px;padding:2px 6px;box-decoration-break:clone}
 html[data-skin] body main.env-tools>section:not(.visual-editor){background:var(--ds-card)!important;color:var(--ds-fg)!important;border-color:var(--ds-line)!important}
 @media(prefers-reduced-motion:reduce){html[data-skin] :is(body,header,button,nav,a,#lhbar){transition:none!important}}
 html[data-motion-desktop=off] :is(body,header,button,nav,a,#lhbar){animation:none!important;transition:none!important}
 `
 document.head.append(style)
 if(document.querySelector('#dock-controls'))return
 const bar=document.getElementById('lhbar')
 if(!bar)return
 let saved
 saved=await initial
 if(!saved)return
 try{sessionStorage.setItem(cacheKey,JSON.stringify(saved))}catch{}
 apply(saved)
 new MutationObserver(()=>apply(current)).observe(root,{attributes:true,attributeFilter:['data-reader']})
 const open=document.createElement('button')
 open.id='ds-open';open.textContent='外观';open.title='自定义桌面外观'
 bar.append(open)
 const dialog=document.createElement('dialog')
 dialog.id='ds-panel'
 document.body.append(dialog)
 dialog.innerHTML=`<style>
 #ds-panel{width:min(470px,94vw);max-height:90vh;margin:auto 18px auto auto;padding:22px 24px;border-radius:19px;border:1px solid var(--ds-line);background:var(--ds-card);color:var(--ds-fg);font:14px/1.6 "Microsoft YaHei UI",sans-serif;box-shadow:0 14px 52px #0f19262a;scrollbar-width:thin}
 #ds-panel::backdrop{background:#10121a20}
 #ds-panel strong{font-size:19px}
 #ds-panel .row{display:flex;gap:7px;align-items:center;flex-wrap:wrap}
 #ds-panel .space{margin-left:auto}
 #ds-panel button{font:inherit;color:inherit;min-height:32px;padding:5px 10px;border-radius:var(--ds-radius);border:1px solid transparent;background:transparent;cursor:pointer;box-shadow:none}
 #ds-panel button:hover{background:var(--ds-soft)}
 #ds-panel button[aria-pressed=true],#ds-panel #ds-save{background:var(--ds-soft);color:var(--ds-a);border-color:var(--ds-a)}
 #ds-panel .caption{color:var(--ds-low);font-size:13px;margin:11px 0 4px}
 #ds-panel button:has(.swatch){display:block;line-height:1.25;font-size:13px;padding:4px!important}
 #ds-panel .swatch{height:38px;display:block;background:var(--sw);border-radius:6px;margin-bottom:3px;padding:6px 8px 6px 23%;box-shadow:inset 0 0 0 1px #7773}
 #ds-panel .swatch i{display:block;background:var(--page);height:100%;padding:7px;border-radius:4px}
 #ds-panel .swatch i:before{content:'';display:block;width:55%;border-top:3px solid var(--mark);box-shadow:0 7px var(--sw)}
 #ds-panel button:has(.swatch){flex:1 1 calc(25% - 6px);min-width:78px;padding:5px;border-radius:10px}
 #ds-panel button:has(.dot){padding-inline:6px}
 #ds-panel .dot{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:5px;background:var(--dot)}
 #ds-panel .bottom{border-top:1px solid var(--ds-line);margin-top:18px;padding-top:14px}
 #ds-panel a{color:var(--ds-a);font-size:13px}

 #ds-panel .row.segment{display:inline-flex;background:var(--ds-base);padding:3px;gap:2px;border-radius:calc(var(--ds-radius) + 3px)}
 #ds-panel .segment button{min-width:60px;font-size:13px;padding:4px 12px}
 #ds-panel .segment button[aria-pressed=true]{border-color:var(--ds-line);background:var(--ds-card);box-shadow:0 1px 3px #10152012;font-weight:600}
 #ds-panel button:has(.swatch){position:relative}
 #ds-panel button[aria-pressed=true]:has(.swatch)::after{content:'✓';position:absolute;right:9px;top:8px;background:var(--ds-card);color:var(--ds-a);border-radius:50%;width:18px;line-height:18px;font-weight:bold}
 #ds-panel button:focus-visible,html.lh #lhbar button:focus-visible,html.lh header a:focus-visible{outline:2px solid var(--ds-a)!important;outline-offset:2px}
 html.lh[data-skin] #lhbar button:not(#ds-open):has(svg){width:30px;min-height:30px!important;border:0!important;border-radius:min(10px,var(--ds-radius))!important;box-shadow:none!important}
 html.lh[data-skin] #lhbar button:hover,html.lh header a.logo:hover{background:var(--ds-soft)!important}
 #ds-panel button:active,html.lh #lhbar button:active{background:var(--ds-soft)!important;box-shadow:inset 0 0 0 1px var(--ds-line)!important}
 #ds-panel [role=status]{color:var(--ds-hint)}
 </style><div class="row"><strong>桌面外观</strong><button class="space" aria-label="关闭">✕</button></div><div id="ds-options"></div><div class="row bottom"><button id="ds-reset">还原默认</button><button class="space" id="ds-cancel">取消</button><button id="ds-save">保存外观</button></div><div role="status"></div>`
 const options=dialog.querySelector('#ds-options')
 const choices=[]
 function group(key,title,values){
   const caption=document.createElement('div')
   caption.className='caption';caption.textContent=title
   const row=document.createElement('div')
   row.className='row';row.setAttribute('role','group');row.setAttribute('aria-label',title)
   if(['shape','density','motion'].includes(key))row.classList.add('segment')
   options.append(caption,row)
   for(const [value,[label,b,c,, ,mark]] of Object.entries(values)){
     const button=document.createElement('button')
     button.dataset.option=key+'-'+value
     if(key==='palette'&&b)button.innerHTML='<span class="swatch" style="--sw:'+b+';--page:'+c+';--mark:'+mark+'"><i></i></span>'
     if(key==='accent'&&b)button.innerHTML='<span class="dot" style="--dot:'+b+'"></span>'
     button.append(label)
     button.onclick=()=>apply({...current,[key]:value})
     row.append(button);choices.push([button,key,value])
   }
 }
 group('palette','配色 · 点击预览',{...palettes,auto:['跟随纸张','#eadfcc','#fff9ef',0,0,'#75572e'],system:['跟随系统','#abafba','#edf1fa',0,0,'#425067']})
 group('accent','强调色',accents)
 group('shape','按钮轮廓',{soft:['柔角'],square:['直角'],round:['圆润']})
 group('density','界面间距',{regular:['舒展'],compact:['紧凑']})
 group('motion','控件动效',{system:['跟随系统','#abafba','#edf1fa',0,0,'#425067'],off:['关闭']})
 render=()=>{for(const [button,key,value] of choices)button.setAttribute('aria-pressed',current[key]===value)}
 open.onclick=()=>{render();dialog.showModal()}
 dialog.onclose=()=>apply(saved)
 dialog.querySelector('button').onclick=dialog.querySelector('#ds-cancel').onclick=()=>dialog.close()
 dialog.querySelector('#ds-reset').onclick=()=>apply({palette:'auto',accent:'auto',motion:'system',density:'regular',shape:'soft'})
 dialog.querySelector('#ds-save').onclick=async e=>{
   const button=e.currentTarget
   button.disabled=true
   try{saved=await ipcRenderer.invoke('wiki:appearance','save',current);apply(saved);try{sessionStorage.setItem(cacheKey,JSON.stringify(saved))}catch{};dialog.close()}
   catch{dialog.querySelector('[role=status]').textContent='未保存，请检查本机配置目录是否可写。'}
   finally{button.disabled=false}
 }
 })
})()

