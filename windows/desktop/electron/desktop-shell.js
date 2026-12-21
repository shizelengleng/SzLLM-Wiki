window.addEventListener('DOMContentLoaded',()=>{
 const head=document.querySelector('body > header:has(.logo)')
 const nav=head?.querySelector('nav')
 if(!nav || /[/](home|subject)[/]?$/.test(location.pathname))return
 const brand=head.querySelector('a.logo')
 if(brand){
   brand.href=new URL('home',location.href).href
   brand.title='返回总主页'
   brand.setAttribute('aria-label','SzLLM-Wiki 总主页')
 }
 const root=document.documentElement
 const style=document.createElement('style')
 style.textContent=`
 html.lh{--rail:228px;--left:var(--rail);--paper-lh:#f4f4f1;--fg-lh:#303435;--low-lh:#666d70;--hair-lh:#20252819;--active-lh:#e0e8e5;--on-lh:#185848;scroll-padding-top:62px}
 html.lh[data-reader=night]:has(#content){--paper-lh:#141e2b;--fg-lh:#dee7ee;--low-lh:#a4b5c7;--hair-lh:#cedefa22;--active-lh:#283f49;--on-lh:#abebd7;background:#101925}
 html.lh.fold,html.lh.compact{--left:0px}
 html.lh body{padding-left:var(--left)!important;box-sizing:border-box;transition:none}
 html.lh body>header,#lhbar,#lhshade{font:14px/1.45 "Segoe UI","Microsoft YaHei UI",sans-serif;color:var(--fg-lh);box-sizing:border-box;letter-spacing:normal}
 html.lh body>header{position:fixed!important;inset:0 auto 0 0!important;width:var(--rail)!important;max-width:none;height:100dvh!important;margin:0!important;padding:10px 12px!important;display:flex!important;flex-flow:column nowrap!important;align-items:stretch!important;justify-content:start!important;gap:8px!important;background:var(--paper-lh)!important;border:0;border-right:1px solid var(--hair-lh);box-shadow:none;overflow:auto;z-index:1001;transition:none}
 html.lh.fold body>header,html.lh.compact:not(.drawer) body>header{transform:translateX(-100%);visibility:hidden}
 #lhshade{position:fixed;inset:0;background:#0d182537;z-index:1000;display:none}
 html.drawer #lhshade{display:block}
 html.lh body>header nav{display:contents!important}
 html.lh body>header :is(a,button,summary),#lhbar button{display:flex!important;justify-content:flex-start;align-items:center;gap:11px;min-width:0;min-height:34px;padding:6px 10px!important;border:0!important;border-radius:8px!important;box-shadow:none!important;color:inherit!important;background:transparent!important;font:inherit!important;white-space:nowrap;text-decoration:none;cursor:pointer;box-sizing:border-box}
 html.lh body>header nav>a{margin:-2px 0}
 html.lh body>header :is(a,button,summary):hover,#lhbar button:hover{background:var(--hair-lh)!important}
 html.lh body>header nav a:is([aria-current=true],[aria-current=page]){color:var(--on-lh)!important;background:var(--active-lh)!important;font-weight:600!important}
 html.lh body>header a.logo{font-size:16px!important;font-weight:600!important;letter-spacing:-.4px}
 html.lh .logo img{width:27px;height:27px}
 html.lh body>header svg,#lhbar svg{width:17px;height:17px;flex:none}
 html.lh body>header .quick-course{margin:0;max-width:100%}
 html.lh body>header .quick-course div{position:static;min-width:0;background:inherit;box-shadow:none}
 html.lh body>header .quick-course a{white-space:normal;overflow-wrap:anywhere}
 html.lh body>header .subject-link{font-size:13px!important;color:var(--low-lh)!important}
 html.lh body>header nav a[href$="/settings"]{order:8;margin-top:auto}
 html.lh body>header nav a[href="#agent"]{order:9}
 #lhbar{position:sticky;top:0;z-index:500;display:flex;gap:5px;align-items:center;padding:7px 16px;background:var(--paper-lh);border-bottom:1px solid var(--hair-lh);height:49px}
 #lhbar button{padding:5px!important;min-height:28px}
 #lhbar span,.lhrecent span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
 #lhbar small,.lhcap,#lhfind small{font-size:12px;color:var(--low-lh)}
 #lhbar small{margin:0 8px;white-space:nowrap}
 #lhfind small{margin-left:auto}
 .lhcap{margin:14px 10px 0}
 .lhrecent{overflow:auto;min-height:45px;scrollbar-width:thin}
 html.lh .lhrecent a{font-size:13px!important;gap:7px}
 html.lh .lhrecent a:before{content:"";height:5px;width:5px;border-radius:50%;background:var(--low-lh);flex:none}
 #lhsearch{display:none;margin:0;width:100%;box-sizing:border-box;background:transparent;color:inherit;border:1px solid var(--low-lh);border-radius:8px;padding:9px}
 html.lh body>header.searching #lhsearch{display:block}
 html.lh body>header.searching .miss{display:none!important}
 html.lh .prose>nav.topics{gap:4px;flex-wrap:wrap}
 html.lh .prose>nav.topics :is(a,button){background:transparent!important;color:inherit!important;font:13px/1.5 "Microsoft YaHei UI",sans-serif!important;padding:6px 8px!important;border:0!important;box-shadow:none!important}
 html.lh .prose>nav.topics :is(a,button):hover{background:var(--hair-lh)!important}
 html.lh body{max-width:none!important;padding-right:0!important;margin-left:0!important}
 html.lh body>main{padding-inline:clamp(12px,2vw,32px);max-width:1320px;margin-inline:auto;box-sizing:border-box}
 html.lh[data-reader=night] body:has(#content){background:#101925;color:var(--fg-lh)}
 html.lh[data-reader=night] .reading:has(#content) aside :is(a,small,b){color:var(--low-lh)}
 html.lh[data-reader=night] .reading:has(#content) aside a:hover,html.lh[data-reader=night] .reading:has(#content) aside a[aria-current=true]{background:var(--active-lh);color:var(--on-lh)}
 html.lh .reading aside{top:65px}
 @media(min-width:801px) and (max-width:1500px){
   html.lh:not([data-docked]) body .reading:has(>.lesson-rail){grid-template-columns:minmax(170px,21%) minmax(0,760px)!important;gap:24px;margin-top:22px}
   html.lh body .reading>.lesson-rail{display:none!important}
   html.lh body .reading:has(>.lesson-rail) .lesson-toc{display:block!important}
 }
 @media(prefers-reduced-motion:reduce){html.lh body,html.lh body>header{transition:none}}
 `
 document.head.append(style)
 const glyph=d=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="'+d+'"/></svg>'
 const bar=document.createElement('div')
 bar.id='lhbar'
 bar.innerHTML='<button title="切换侧栏 (Ctrl+B)">'+glyph('M3 4h18v16H3z M9 4v16')+'</button><button title="后退">'+glyph('m15 6-6 6 6 6')+'</button><button title="前进">'+glyph('m9 6 6 6-6 6')+'</button><small></small><span></span>'
 const shade=document.createElement('div')
 shade.id='lhshade'
 head.after(bar,shade)
 const overview=head.querySelector('a[href$="/overview"]')
 if(overview && !overview.querySelector('svg') && overview.textContent.trim()==='学科总览'){
   overview.insertAdjacentHTML('afterbegin',glyph('M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z'))
 }
 const active=nav.querySelector('[aria-current=true],[aria-current=page]')
 bar.querySelector('small').textContent=(active?.textContent||'工作台')+'   /'
 bar.querySelector('span').textContent=document.querySelector('.prose h1,main h1')?.textContent||document.title
 if(location.pathname.endsWith('/overview')||active?.textContent.trim()===bar.querySelector('span').textContent.trim())bar.querySelector('small').remove()
 const [toggle,back,next]=bar.querySelectorAll('button')
 back.onclick=()=>history.back()
 next.onclick=()=>history.forward()
 const find=document.createElement('button')
 find.id='lhfind'
 find.innerHTML=glyph('M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6')+'搜索页面<small>Ctrl K</small>'
 const input=document.createElement('input')
 input.id='lhsearch';input.placeholder='搜索页面和最近阅读'
 const caption=document.createElement('div')
 caption.className='lhcap';caption.textContent='最近阅读'
 const recent=document.createElement('div');recent.className='lhrecent'
 nav.before(find,input)
 head.append(caption,recent)
 const scope=location.pathname.match(/^\/s\/[a-f0-9]{24}\//)?.[0]
 const key='lh-pages-'+scope
 let pages=[]
 try{pages=JSON.parse(localStorage.getItem(key)||'[]').filter(p=>scope&&new URL(p.url).origin===location.origin&&new URL(p.url).pathname.startsWith(scope))}catch{pages=[]}
 if(scope&&document.querySelector('.prose h1,.exam h2')&&!location.hash.startsWith('#discussion-')){
   pages=[{url:location.href,title:document.querySelector('.prose h1,.exam h2').textContent.trim().slice(0,90)},...pages.filter(p=>p.url!==location.href)].slice(0,12)

 }
 const seen=new Set()
 pages=pages.filter(p=>{
   const u=new URL(p.url)
   const id=u.pathname+'|'+(u.searchParams.get('q')||p.title?.trim())
   if(seen.has(id))return false
   seen.add(id);return true
 })
 if(scope)localStorage.setItem(key,JSON.stringify(pages))
 for(const p of pages){
   const link=document.createElement('a'),label=document.createElement('span')
   link.href=p.url;label.textContent=link.title=p.title;link.append(label);recent.append(link)
 }
 caption.hidden=recent.hidden=!pages.length
 const compact=()=>innerWidth-parseFloat(root.style.getPropertyValue('--dock-gap')||0)<SIDEBAR_AUTOCLOSE
 let drawer=false
 function layout(){
   if(!compact())drawer=false
   root.classList.toggle('compact',compact())
   root.classList.toggle('drawer',drawer)
   root.classList.toggle('fold',!compact()&&localStorage.getItem('lh-fold')==='1')
   toggle.setAttribute('aria-expanded',String(compact()?drawer:!root.classList.contains('fold')))
 }
 function close(){
   drawer=false;head.classList.remove('searching');input.value='';input.oninput();layout()
 }
 toggle.onclick=()=>{
   if(compact())drawer=!drawer
   else localStorage.setItem('lh-fold',root.classList.contains('fold')?'0':'1')
   layout()
 }
 shade.onclick=close
 find.onclick=()=>{
   if(compact())drawer=true
   else localStorage.setItem('lh-fold','0')
   layout();head.classList.add('searching');input.focus()
 }
 input.oninput=()=>head.querySelectorAll('nav a,.lhrecent a').forEach(a=>a.classList.toggle('miss',!a.textContent.toLowerCase().includes(input.value.trim().toLowerCase())))
 input.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)head.querySelector('nav a:not(.miss),.lhrecent a:not(.miss)')?.click()}
 window.addEventListener('keydown',e=>{
   if(e.key==='Escape')close()
   if(!e.ctrlKey||e.shiftKey||e.altKey||e.target.closest?.('input,textarea,[contenteditable=true]'))return
   const action={b:toggle,k:find}[e.key.toLowerCase()]
   if(action){e.preventDefault();action.click()}
 })
 window.addEventListener('resize',layout)
 new MutationObserver(layout).observe(root,{attributes:true,attributeFilter:['style']})
 root.classList.add('lh');layout()
})

window.addEventListener('DOMContentLoaded',()=>{
 const css=document.createElement('style')
 css.textContent=`
 html.lh body,html.lh body>header,html.lh body>main,html.lh .reading,html.lh #lhbar{transition:none!important;animation:none!important}
 html.lh #lhbar span{min-width:0}
 html.lh #lhbar button{flex:none}

 html.lh body main.env-tools{width:min(100%,1060px)!important;max-width:none!important;margin-inline:auto!important;box-sizing:border-box;padding:clamp(12px,3vw,32px);display:grid!important;grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr))!important;gap:12px}
 html.lh body main.env-tools>:not(article){grid-column:1/-1!important;width:100%!important;box-sizing:border-box;min-width:0;max-width:none!important;margin-inline:0!important}
 html.lh main.env-tools>article{margin:0!important;padding:16px!important;gap:12px;display:flex;align-items:center;justify-content:space-between;background:var(--ds-card);border:1px solid var(--ds-line);border-radius:14px}
 main.env-tools article div{min-width:0;overflow-wrap:anywhere}
 main.env-tools article :is(a,em){flex:none}
 `
 document.head.append(css)
 if(location.pathname.endsWith('/settings'))document.querySelector('main')?.classList.add('env-tools')
 const nav=document.querySelector('html.lh body>header nav')
 if(!nav)return
 const btn=document.createElement('button')
 btn.id='ask-pins'
 btn.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3" y="3" width="18" height="18" rx="4"/><circle cx="9" cy="9" r="2"/><path d="m4 18 5-5 3 3 5-6 4 5"/></svg>贴图答疑'
 btn.onclick=()=>ipcRenderer.send('wiki:pins')
 nav.append(btn)
 new MutationObserver(()=>ipcRenderer.send('wiki:skin')).observe(document.documentElement,{attributes:true,attributeFilter:['data-skin']})
 document.querySelector('#pins .close')?.click()
 ipcRenderer.on('wiki:crop',async(_,png)=>{
   const d=document.createElement('dialog'),canvas=document.createElement('canvas'),ctx=canvas.getContext('2d')
   let img
   try{img=await createImageBitmap(new Blob([png],{type:'image/png'}))}catch(err){console.log(String(err));ipcRenderer.send('wiki:crop-end');return}
   canvas.width=img.width;canvas.height=img.height
   d.style.cssText='position:fixed;inset:0;padding:0;margin:0;border:0;max-width:none;max-height:none;width:100vw;height:100vh;animation:none'
   canvas.style.cssText='display:block;width:100%;height:100%;cursor:crosshair;touch-action:none'
   d.append(canvas);document.body.append(d);d.showModal()
   ctx.drawImage(img,0,0)
   d.onclose=()=>{d.remove();ipcRenderer.send('wiki:crop-end')}
   canvas.onpointerdown=e=>{
     if(e.button)return
     canvas.setPointerCapture(e.pointerId)
     const rect=ev=>[Math.min(e.clientX,ev.clientX),Math.min(e.clientY,ev.clientY),Math.abs(e.clientX-ev.clientX),Math.abs(e.clientY-ev.clientY)].map((v,i)=>Math.round(v*(i%2?img.height/innerHeight:img.width/innerWidth)))
     canvas.onpointermove=ev=>{
       ctx.drawImage(img,0,0);ctx.fillStyle='#1118';ctx.fillRect(0,0,img.width,img.height)
       const r=rect(ev);if(r[2]&&r[3])ctx.drawImage(img,...r,...r)
     }
     canvas.onpointerup=ev=>{
       canvas.onpointermove=canvas.onpointerup=null
       const r=rect(ev)
       if(r[2]<5||r[3]<5)return
       canvas.width=r[2];canvas.height=r[3];ctx.drawImage(img,...r,0,0,r[2],r[3])
       ipcRenderer.send('wiki:cropped',canvas.toDataURL());d.close()
     }
   }
 })
})

 ;(()=>{
 if(!location.pathname.endsWith('/settings'))return
 window.addEventListener('DOMContentLoaded',async()=>{
 const panel=document.createElement('section')
 panel.id='answer-settings'
 panel.innerHTML=`<style>
 #answer-settings{padding:18px;grid-column:1/-1;border-radius:14px}
 #answer-settings summary{font-weight:600;cursor:pointer}
 #answer-settings label{display:grid;gap:4px;min-width:0;font-size:13px}
 #answer-settings input{width:100%;box-sizing:border-box;padding:8px}
 #answer-settings .model-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin-block:14px}
 #answer-settings .route-choice{display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin-bottom:12px}
 #answer-settings select{background:var(--ds-soft);border:1px solid var(--ds-line);color:var(--ds-fg);padding:8px;border-radius:9px}
 #answer-settings details{padding:10px 0 0;border-top:1px solid var(--ds-line)}
 #answer-settings [role=status]{display:block;font-size:13px;margin-top:8px}
 </style><div class="route-choice"><strong>默认文字答疑</strong><select aria-label="默认文字答疑"><option value="codebuddy">WorkBuddy Code · 可能消耗积分</option><option value="agent">外部 Agent 协作</option><option value="api">API 即时回答</option></select></div><details><summary>模型与密钥</summary>
 <p>支持兼容 Chat Completions 的 HTTPS 服务。所有学科共用，密钥由系统加密。仅点击「问 API」后发送标题、选文、选项及最近 6 条对话，可能产生费用。贴图继续走网页答疑。</p>
 <div class="model-fields"><label>服务地址<input type=url placeholder="https://…/v1"></label><label>模型名称<input autocomplete=off list="answer-models"><datalist id="answer-models"></datalist></label><label>API Key<input type=password autocomplete=new-password></label></div>
 <button type=button>保存设置</button> <button type=button>移除密钥</button> <button type=button>检查已保存的模型</button></details><span role=status></span>`
 document.querySelector('main').prepend(panel)
 const [base,model,key]=panel.querySelectorAll('input'),[save,clear,check]=panel.querySelectorAll('button')
 const route=panel.querySelector('select'),statusLine=panel.querySelector('[role=status]')
 route.onchange=async()=>{
   try{route.value=await ipcRenderer.invoke('study:provider','mode',{mode:route.value})
     statusLine.textContent='已保存，重新打开页面后生效。单独选过的点评方式优先。'
   }catch{route.value='agent';panel.querySelector('details').open=true;statusLine.textContent='请先保存模型和密钥，再切换为即时回答。'}
 }
 check.onclick=async()=>{
   check.disabled=true
   statusLine.textContent='正在查询模型…'
   try{
     const r=await ipcRenderer.invoke('study:provider','models')
     if(r.error){statusLine.textContent=r.error;return}
     panel.querySelector('datalist').replaceChildren(...r.ids.map(id=>new Option(id,id)))
     statusLine.textContent=r.available?'已在服务列表中找到保存的模型':'保存的模型未在列表中。可清空模型名称后从列表选择。'
   }catch{statusLine.textContent='连接失败'}finally{check.disabled=false}
 }
 async function update(op){
   const status=panel.querySelector('[role=status]')
   try{
     const p=await ipcRenderer.invoke('study:provider',op,op==='save'?{base:base.value.trim(),model:model.value,key:key.value}:undefined)
     route.value=await ipcRenderer.invoke('study:provider','default')
     check.disabled=!p
     base.value=p?.base||'https://api.deepseek.com';model.value=p?.model||'deepseek-v4-flash';key.value='';key.placeholder=p?'已保存，留空沿用':'输入密钥'
     clear.disabled=!p;status.textContent=p?'已配置 · '+p.model:'未配置，可使用外部 Agent'
   }catch{status.textContent='保存失败。请填写 HTTPS 地址、模型和密钥。变更服务地址需重新输入密钥。'}
 }
 save.onclick=()=>update('save')
 clear.onclick=()=>{if(confirm('移除所有学科共用的 API 密钥？'))update('clear')}
 await update('read')
 })
})()
