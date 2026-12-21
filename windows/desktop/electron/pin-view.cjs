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

