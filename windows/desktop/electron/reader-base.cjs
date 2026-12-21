const {ipcRenderer}=require('electron')
window.addEventListener('DOMContentLoaded',()=>{
  const header=document.querySelector('header nav')
  if(header){
    const agent=document.createElement('a')
    agent.href='#agent'
    agent.innerHTML=icon("mark")+" Agent 协作"
    agent.title='查看建课进度与任务  Ctrl+Shift+A'
    agent.onclick=e=>{e.preventDefault();ipcRenderer.send('wiki:agent')}
    header.append(agent)
  }
  const nav=document.querySelector('.prose > nav.topics')
  if(!nav || !document.querySelector('#content')) return
  const topic=new URL(nav.querySelector('a[href*="topic="]')?.href || location.href).searchParams.get('topic')
  if(!topic)return
  const button=nav.querySelector('[data-wiki-practice]') || document.createElement('button')
  button.dataset.wikiPractice=''
  button.textContent||='边读边练'
  button.title='在右侧打开练习，保留阅读位置'
  if(!button.isConnected)nav.append(button)
  window.addEventListener('click',event=>{
    if(!event.composedPath().includes(button))return
    event.preventDefault()
    event.stopImmediatePropagation()
    ipcRenderer.send('wiki:practice',topic)
  },true)
})

// The page receives neither a Node bridge nor the task text.
const paths={
 close:'M6 6l12 12M6 18L18 6',copy:'M9 9h11v12H9zM15 6V3H4v12h2',
 folder:'M2 6a2 2 0 012-2h5l3 3h8a2 2 0 012 2v9a2 2 0 01-2 2H4a2 2 0 01-2-2zM3 10h18',
 refresh:'M20 5v6h-6M20 11a8 8 0 10-2 7',arrow:'M9 6l6 6-6 6',
 check:'M4 12l5 5L20 6', mark:'M2 5q5-2 10 2 5-4 10-2v14q-5-2-10 1-5-3-10-1zM12 7v13'
}
const icon=k=>`<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.65" aria-hidden="true"><path d="${paths[k]}"/></svg>`
function createDesk(){
 const host=document.createElement('div')
 const shadow=host.attachShadow({mode:'closed'})
 shadow.innerHTML=`<style>
 *{box-sizing:border-box}
 dialog{--paper:#fffcf5;--ink:#20334a;--soft:#616977;--accent:#205d71;--sun:#ed9158;--rule:color-mix(in srgb,var(--ink) 13%,transparent);--wash:color-mix(in srgb,var(--accent) 9%,var(--paper));color:var(--ink);background:var(--paper);margin:auto 14px auto auto;border:1px solid var(--rule);border-radius:20px;width:min(408px,calc(100vw - 28px));padding:0;max-width:none;max-height:calc(100dvh - 28px);box-shadow:0 18px 70px #10192826,0 2px 8px #10192810;font:14px/1.65 "Segoe UI","Microsoft YaHei UI",sans-serif;text-align:left;overflow:auto;scrollbar-width:thin}
 dialog[open]{animation:enter .21s ease-out}
 dialog.dark{--paper:#192435;--ink:#eef2fa;--soft:#b3c0d0;--accent:#9fd9d7;--sun:#ffc48c;color-scheme:dark}
 dialog{--paper:var(--ds-card,Canvas);--ink:var(--ds-fg,CanvasText);--soft:var(--ds-low,GrayText);--accent:var(--ds-a,LinkText);--sun:var(--ds-hint,CanvasText)}
 dialog::backdrop{background:#111f3329;backdrop-filter:blur(2px)}
 @keyframes enter{from{opacity:0;transform:translateX(14px)}}
 header,footer,button,.row{display:flex;align-items:center;gap:8px}
 header,footer{justify-content:space-between;padding:13px 20px}
 header{font-weight:600;letter-spacing:.03em;border-bottom:1px solid var(--rule)}
 header svg{color:var(--accent)}
 button,summary{cursor:pointer;color:var(--soft);font:inherit;background:none;border:none;border-radius:8px;padding:7px;transition:background .15s}
 button:hover,summary:hover{background:var(--wash);color:var(--accent)}
 :focus-visible{outline:2px solid var(--accent);outline-offset:2px}
 article{padding:24px 27px 22px}
 .hero{position:relative;isolation:isolate;padding-top:5px}
 .hero>svg{position:absolute;right:-12px;top:0;width:110px;color:var(--accent);z-index:-1}
 small{font-size:12px;color:var(--accent);letter-spacing:.07em}
 h2{font:700 26px/1.4 "Noto Serif SC","Songti SC",serif;margin:6px 85px 22px 0;overflow-wrap:anywhere}
 .stats{display:grid;grid-template-columns:repeat(3,1fr);margin-bottom:24px;padding-bottom:22px;border-bottom:1px solid var(--rule)}
 .stats span{font-size:12px;color:var(--soft);display:grid}
 .stats span+span{border-left:1px solid var(--rule);padding-left:22px}
 b{font:500 23px/1.35 "Segoe UI",sans-serif;font-variant-numeric:tabular-nums;color:var(--ink)}
 strong{font-size:16px}
 p{font-size:13px;color:var(--soft);margin:6px 0 14px}
 summary{list-style:none;display:flex;align-items:center;gap:5px;font-size:13px;width:fit-content;margin-left:-6px}
 details[open] svg{transform:rotate(90deg)}
 pre{font:inherit;font-size:13px;line-height:1.8;white-space:pre-wrap;overflow-wrap:anywhere;max-height:26vh;overflow:auto;padding:12px;background:var(--wash);border-radius:9px;margin:5px 0;scrollbar-width:thin}
 #launch,#batches button,#copy,#retry{background:var(--wash);color:var(--accent);border:1px solid color-mix(in srgb,var(--accent) 20%,transparent);width:100%;justify-content:center;font-weight:600;padding:11px;margin-top:12px;border-radius:12px}
 #copy{font-size:15px;background:linear-gradient(110deg,color-mix(in srgb,var(--accent) 19%,var(--paper)),color-mix(in srgb,var(--accent) 12%,var(--paper)));border-color:color-mix(in srgb,var(--accent) 52%,var(--paper));box-shadow:0 2px 4px #1329390d}
 #copy:hover,#retry:hover{background:color-mix(in srgb,var(--accent) 24%,var(--paper));border-color:var(--accent)}
 #copy:active{transform:translateY(1px)}
 footer{border-top:1px solid var(--rule);font-size:13px}
 [hidden]{display:none}
 #note{color:var(--accent);font-size:12px;text-align:center;margin-top:10px}
 @media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
 @media(max-height:560px){article{padding:14px 20px}header,footer{padding:7px 14px}.stats{margin-bottom:12px;padding-bottom:12px}}
 dialog,dialog.dark{--paper:var(--ds-card,#fffcf5);--ink:var(--ds-fg,#20334a);--soft:var(--ds-low,#616977);--accent:var(--ds-a,#205d71);--sun:var(--ds-hint,#ed9158);color-scheme:var(--ds-mode,light)}
 button{border-radius:var(--ds-radius,8px)}
 </style>
 <dialog aria-labelledby="heading"><header><div class="row" id="heading">${icon('mark')}Agent 协作</div><button id="close" aria-label="关闭" autofocus>${icon('close')}</button></header>
 <article aria-live="polite"><div id="loading">正在读取课程…</div><button hidden id="retry">重新读取</button>
 <div id="course" hidden><div class="hero"><svg viewBox="0 0 120 80" fill="none" aria-hidden="true"><circle fill="var(--sun)" cx="81" cy="29" r="17"/>
 ${Array.from({length:10},(_,i)=>`<path d="M2 ${62+i} Q26 ${61-i} 44 ${39+i*3} T118 ${29+i*5}" stroke="currentColor" opacity="${.85-i*.065}"/>`).join('')}
 <path d="M24 23l5 2 5-5m3-7 4 2 4-4" stroke="currentColor"/></svg>
 <small id="stage"></small><h2></h2></div>
 <div class="stats"><span><b></b>资料</span><span><b></b>知识点</span><span><b></b>题目</span></div>
 <strong></strong><p></p><div id="rounds" style="max-height:26vh;overflow:auto"></div>
 <details id='taskPreview'><summary>${icon('arrow')}查看任务原文</summary><pre tabindex="0"></pre></details>
 <div id="batches"></div><button id="launch">WorkBuddy 分阶段建课 ↗</button><button id="copy"></button><div id="note"></div></div></article>
 <footer hidden><button id="folder">${icon('folder')}打开资料夹</button><button id="progress">检查进度</button><button id="refresh" title="重新加载当前页 · Ctrl+R">${icon('refresh')}刷新课程</button></footer></dialog>`
 document.body.append(host)
 const $=s=>shadow.querySelector(s), d=$('dialog')
 const send=op=>ipcRenderer.send('wiki:agent',op)
 const finish=()=>{send('close');host.remove();desk=null}
 d.onclose=finish
 d.onclick=e=>{if(e.target===d){
   const r=d.getBoundingClientRect()
   if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()
 }}
 $('#close').onclick=()=>d.close()
 for(const id of ['launch','copy','folder','progress','refresh','retry'])$('#'+id).onclick=e=>{if(e.isTrusted)send(id==='retry'?undefined:id)}
 $('#taskPreview').ontoggle=()=>{if($('#taskPreview').open)send('preview')}
 return (event,data)=>{
   if(event==='dismiss')return d.close()
   if(event==='open'){
     const bg=[document.body,document.documentElement].map(el=>getComputedStyle(el).backgroundColor).find(c=>!c.startsWith('rgba(0, 0, 0, 0)'))
     const rgb=bg?.match(/\d+/g)?.map(Number)
     d.classList.toggle('dark',rgb?rgb[0]*.3+rgb[1]*.6+rgb[2]*.1<125:matchMedia('(prefers-color-scheme: dark)').matches)
     $('#retry').hidden=true
     $('#loading').textContent='正在读取课程…'
     if(!d.open)d.showModal()
   }
   if(event==='error'){$('#loading').textContent=data;$('#retry').hidden=false}
   if(event==='course'){
     const existing=data.action==='existing'
     const actions={import:'清点并导入资料',existing:'确定本次修订范围',prepare_proposal:'准备样例',wait_student:'确认本轮方案',resume_build:'继续编写课程',check_titles:'核对同名知识点',compare_sample:'对照样章',check_questions:'核对题目与出处',audit_course:'验收课程'}
     $('#loading').hidden=true
     $('#course').hidden=$('footer').hidden=false
     $('#stage').textContent=existing?'已建课程':({scope:'资料与偏好',wiki:'目录与样章',practice:'题型与样题'}[data.stage]||'课程构建')
     $('h2').textContent=data.name
     const rounds=$('#rounds')
     rounds.replaceChildren()
     const render=(parent,rows)=>{
       for(const r of rows){
         const d=document.createElement('details'),s=document.createElement('summary'),body=document.createElement('pre')
         const title={scope:'资料与偏好',wiki:'目录与样章',practice:'题型与样题'}[r.key]
         s.textContent=title+' · '+(r.reply?'已确认':r.revision?'待确认':'暂无提案')
         body.textContent=[r.revision&&'版本 '+r.revision.slice(0,8),r.detail||'没有记录',r.reply&&'确认意见 '+r.reply].filter(Boolean).join('\n')
         d.append(s,body);parent.append(d)
       }
     }
     if(data.audit){
       render(rounds,data.audit.rounds)
       for(const old of [...data.audit.history].reverse()){
         const d=document.createElement('details'),s=document.createElement('summary')
         s.textContent='历史资料版本 · '+String(old.version).slice(0,8)
         d.append(s);render(d,old.rounds);rounds.append(d)
       }
     }
     shadow.querySelectorAll('b').forEach((el,i)=>el.textContent=[data.sources,data.pages,data.questions][i])
     $('strong').textContent=actions[data.action]||'继续上次任务'
     $('p').textContent=[data.errors&&data.errors+' 份资料导入异常。',data.missing&&'还缺 '+data.missing+' 页。',existing?'先核对已有内容，再选定要改的章节。':'在终端逐步确认资料、样章与样题，也可以复制给其他 Agent。'].filter(Boolean).join('')
     $('#launch').textContent=existing?'用 WorkBuddy 修订 ↗':'WorkBuddy 分阶段建课 ↗'
     $('#batches').replaceChildren()
     for(const task of data.pending||[]){
       const btn=document.createElement('button')
       btn.textContent='WorkBuddy 生成三题 · '+task.title
       btn.onclick=e=>{if(e.isTrusted)send('adaptive:'+task.id)}
       $('#batches').append(btn)
     }
     $('#copy').innerHTML=icon('copy')+(existing?'复制修订任务':'复制建课任务')
     $('#note').textContent='建课将在终端打开课程任务。生成三题会发送本节正文节选、题干和学习策略。WorkBuddy 可能消耗积分。'
   }
   if(event==='preview')$('pre[tabindex]').textContent=data
   if(event==='copied'){$('#copy').innerHTML=icon('check')+'已复制';$('#note').textContent='粘贴到 Agent 对话中，完成后刷新课程'}
   if(event==='notice')$('#note').textContent=data
 }
}
let desk
ipcRenderer.on('agent:state',(_,event,data)=>{
 if(event==='open'&&!desk)desk=createDesk()
 desk?.(event,data)
})
