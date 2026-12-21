const quickCourse = document.querySelector('header .quick-course')
if (quickCourse) {
  document.addEventListener('click',e => { if (!quickCourse.contains(e.target)) quickCourse.open=false })
  document.addEventListener('keydown',e => {
    if (e.key==='Escape' && quickCourse.open) {
      quickCourse.open=false
      quickCourse.querySelector('summary').focus()
    }
  })
}
const library = document.querySelector('.shelf')
if (library) {
  const looks=library.querySelector('.looks')
  looks.addEventListener('click',async event => {
    const button=event.target.closest('button[data-skin]')
    if (!button || looks.ariaBusy==='true') return
    const theme=button.dataset.skin
    const alert=looks.querySelector('[role=alert]')
    looks.ariaBusy='true'
    alert.textContent=''
    try {
      const result=await fetch('appearance',{method:'POST',body:new URLSearchParams({token:looks.dataset.key,op:'overview',theme})})
      if (!result.ok || await result.text()!=='ok') throw Error()
      library.dataset.look=theme==='inherit'?library.dataset.follow:theme
      for (const item of looks.querySelectorAll('button')) item.setAttribute('aria-pressed',String(item===button))
    } catch {
      alert.textContent='未能保存主题，请重试'
    } finally { looks.ariaBusy='false' }
  })
  const field = library.querySelector('input'), term = library.querySelector('select')
  function filterLibrary() {
    const q = field.value.trim().toLowerCase()
    const accepts = value => !term?.selectedIndex || term.value === value
    let count = 0, shown = 0
    for (const item of library.querySelectorAll('[data-resume]')) {
      item.hidden = !!q || !accepts(item.dataset.resume) || shown++ >= 3
    }
    for (const row of library.querySelectorAll('[data-term]')) {
      const list = row.lastElementChild
      let matches = 0
      if (q) for (const link of list.children) {
        link.hidden = !link.textContent.toLowerCase().includes(q)
        if (!link.hidden) matches++
      }
      list.hidden = !matches
      row.hidden = !accepts(row.dataset.term) || (!matches && !row.dataset.name.toLowerCase().includes(q))
      if (!row.hidden) count++
    }
    library.querySelector('[role=status]').textContent = count ? '' : '没有匹配的内容，试试其他关键词或学期。'
  }
  field.addEventListener('input',filterLibrary)
  term?.addEventListener('change',filterLibrary)
  filterLibrary()
  window.addEventListener('pageshow', e => { if (e.persisted) location.reload() })
}
if (/^\/s\/[a-f0-9]{24}\/study$/.test(location.pathname)) {
  const input = document.querySelector('input[name=topic][type=hidden]')
  const token = input?.form?.elements.namedItem('token')?.value
  if (token && input.value) fetch('visit',{method:'POST',keepalive:true,headers:{'Content-Type':'application/json','X-Study-Key':token},body:JSON.stringify({topic:input.value})}).catch(()=>{})
}
const panel = document.querySelector('#appearance')
if (panel) {
  const form = panel.querySelector('form')
  const buttons = panel.querySelectorAll('[data-preset]')
  const inputs = Array.from(form.querySelectorAll('.choices select'))
  const field = form.elements
  const stage = panel.querySelector('.studio-stage')
  const cover = stage.querySelector('.studio-cover')
  const page = stage.querySelector('.studio-page')
  const targets = panel.querySelectorAll('[data-target]')
  const selected = s => s.selectedOptions[0].textContent
  const initial = inputs.map(s => s.value)
  const actions = form.querySelector('.studio-actions')
  const undo = document.createElement('button')
  undo.type = 'button'
  undo.textContent = '撤销更改'
  const status = document.createElement('small')
  status.setAttribute('aria-live','polite')
  actions.append(undo,status)
  let target='both'
  let last='home'
  const twins = () => field.home.value === field.subject.value
  form.querySelector('[value=reset]').onclick = event => {
    event.preventDefault()
    for(const s of inputs) s.selectedIndex=0
    reflect()
  }
  undo.onclick = () => {
    inputs.forEach((s,i) => s.value=initial[i])
    reflect()
  }
  const animate = el => {
    if (field.motion.value==='off' || matchMedia('(prefers-reduced-motion:reduce)').matches) return
    el.getAnimations().filter(a=>!a.animationName).forEach(a=>a.cancel())
    el.animate([{opacity:.55,transform:'translateY(5px)'},{opacity:1,transform:'none'}],
      {duration:320,easing:'ease-out'})
  }
  // Keep the native controls as the submission model and no-script fallback.
  const syncControls=[]
  function strip(select, parent, title, kind) {
    const bar=document.createElement('div')
    bar.className='studio-strip '+kind
    bar.setAttribute('role','group')
    bar.setAttribute('aria-label',title)
    for(const option of select.options) {
      const chip=document.createElement('button')
      chip.type='button'
      chip.dataset.pick=select.name+'-'+option.value
      chip.title=option.text
      chip.setAttribute('aria-label',option.text)
      chip.textContent=kind==='papers' && option.value!=='inherit'?'文':
        kind==='sizes'?(option.value==='auto'?'默认':option.value):option.text
      chip.onclick=()=>{
        select.value=option.value
        select.dispatchEvent(new Event('change',{bubbles:true}))
      }
      syncControls.push(()=>chip.setAttribute('aria-pressed',String(option.selected)))
      bar.append(chip)
    }
    parent.append(bar)
  }
  const readingTools=document.createElement('div')
  readingTools.className='reading-tools'
  page.append(readingTools)
  strip(field.reader,readingTools,'阅读纸张','papers')
  strip(field.size,readingTools,'正文字号','sizes')
  const dock=document.createElement('div')
  dock.className='studio-dock'
  dock.innerHTML='<span>启动时打开</span>'
  strip(field.startup,dock,'启动时打开','launch')
  const motion=document.createElement('button')
  motion.type='button'
  motion.className='motion-switch'
  motion.onclick=()=>{
    field.motion.value=field.motion.value==='off'?'auto':'off'
    reflect()
  }
  syncControls.push(()=>{
    const on=field.motion.value==='auto'
    motion.setAttribute('aria-pressed',String(on))
    motion.textContent=on?'动效 · 跟随系统':'动效 · 静止'
  })
  dock.append(motion)
  actions.before(dock)
  const local=panel.querySelector('details:last-of-type form')
  const localInputs=Array.from(local.querySelectorAll('.choices select'))
  const localInitial=localInputs.map(s=>s.value)
  const localActions=local.querySelector('.studio-actions')
  const localUndo=undo.cloneNode(true)
  const localStatus=status.cloneNode(false)
  localActions.append(localUndo,localStatus)
  const preview=document.createElement('div')
  preview.className='course-proof'
  preview.innerHTML='<div class="sample"></div><div><strong></strong><small></small></div>'
  local.prepend(preview)
  for(const select of localInputs){
    const label=select.parentElement
    const title=select.name==='reader'?'阅读纸张':'学科主页'
    strip(select,label.parentElement,title,'local-'+select.name)
    label.hidden=true
  }
  local.addEventListener('change',()=>syncControls.forEach(sync=>sync()))
  localUndo.onclick=()=>{
    localInputs.forEach((s,i)=>s.value=localInitial[i])
    reflect()
  }
  const reset=local.querySelector('[value=reset]')
  reset.textContent='全部跟随工作区'
  reset.onclick=e=>{
    e.preventDefault()
    localInputs.forEach(s=>s.value='inherit')
    reflect()
  }
  syncControls.push(()=>{
    const dirty=localInputs.some((s,i)=>s.value!==localInitial[i])
    localUndo.hidden=!dirty
    localStatus.textContent=dirty?'学科设置未保存':'学科设置已同步'
    const labels=localInputs.map(s=>{
      const inherited=s.value==='inherit'
      const value=inherited?initial[inputs.indexOf(field[s.name])]:s.value
      const text=Array.from(s.options).find(o=>o.value===value).text
      if(s.name==='subject') preview.firstElementChild.className='sample '+value
      else preview.dataset.paper=value
      return text+(inherited?'（跟随工作区）':'（学科专用）')
    })
    preview.querySelector('strong').textContent='主页 · '+labels[0]
    preview.querySelector('small').textContent='纸张 · '+labels[1]
  })
  function saveInPlace(owner,controls,baseline,feedback,label){
    const save=owner.querySelector('.studio-actions button')
    save.textContent=label
    owner.addEventListener('submit',async event=>{
      if(event.submitter?.value==='store') return
      event.preventDefault()
      if(save.disabled) return
      const data=new URLSearchParams(new FormData(owner))
      data.set('op','apply')
      save.disabled=true
      feedback.textContent='正在保存…'
      try{
        const response=await fetch(owner.action,{method:'POST',body:data})
        if(!response.ok || await response.text()!=='ok') throw Error()
        controls.forEach((s,i)=>baseline[i]=data.get(s.name))
        reflect()
        if(controls.every((s,i)=>baseline[i]===s.value)) feedback.textContent='已保存'
      }catch{
        feedback.textContent='未能确认保存结果，请重试'
      }finally{save.disabled=false}
    })
  }
  saveInPlace(form,inputs,initial,status,'保存工作区')
  saveInPlace(local,localInputs,localInitial,localStatus,'保存本学科')

  form.querySelector('.choices').hidden=true
  panel.classList.add('visual-editor')

  function renderCover(preview){
    const view=target==='both'?last:target
    const theme=preview || field[view].value
    const print=cover.querySelector('.studio-print')
    const changed=!print.classList.contains(theme)
    print.className='studio-print '+theme
    const label=Array.from(field[view].options).find(o=>o.value===theme).text
    const hint=preview && preview!==field[view].value?'临时预览':view==='home'?'总主页':'学科主页'
    cover.querySelector('small').textContent=hint+'   /   '+label
    cover.querySelector('strong').textContent=view==='home'?'SzLLM-Wiki':'学科 Wiki'
    if(changed) animate(print)
  }
  for(const b of buttons){
    b.addEventListener('pointerenter',e=>{
      if(e.pointerType==='mouse') renderCover(b.dataset.preset)
    })
    b.addEventListener('pointerleave',()=>renderCover())
    b.addEventListener('focus',()=>{if(b.matches(':focus-visible')) renderCover(b.dataset.preset)})
    b.addEventListener('blur',()=>renderCover())
    b.addEventListener('keydown',e=>{if(e.key==='Escape') renderCover()})
  }
  function reflect() {
    syncControls.forEach(sync=>sync())
    const view=target==='both'?last:target
    const theme=field[view].value
    const dirty=inputs.some((s,i)=>s.value!==initial[i])
    undo.hidden=!dirty
    status.textContent=dirty?'有未保存的更改':'已与工作区同步'
    stage.dataset.motion=field.motion.value
    for(const t of targets) t.setAttribute('aria-pressed',String(target===t.dataset.target))
    for(const b of buttons) {
      b.setAttribute('aria-pressed',String((target!=='both'||twins()) && theme===b.dataset.preset))
      b.dataset.mark=twins()?'':field.home.value===b.dataset.preset?'总主页':field.subject.value===b.dataset.preset?'学科主页':''
      b.setAttribute('aria-label',[b.textContent,b.dataset.mark].filter(Boolean).join(' · '))
    }
    renderCover()
    const size=field.size.value
    const paper=field.reader.value
    if(page.dataset.paper!==paper || page.dataset.size!==size) {
      page.dataset.paper=paper
      page.dataset.size=size
      page.querySelector('p').style.fontSize=size==='auto'?'':size+'px'
      page.querySelector('.studio-folio').textContent=selected(field.reader)+'   ·   '+selected(field.size)
      animate(page)
    }
    if(field.motion.value==='off') panel.getAnimations({subtree:true}).forEach(a=>a.cancel())
  }
  const tabs=document.createElement('div')
  tabs.className='studio-nav'
  tabs.setAttribute('role','group')
  tabs.setAttribute('aria-label','个性化设置')
  stage.before(tabs)
  const scenes=panel.querySelector('.swatches')
  const scopeBar=panel.querySelector('.studio-target')
  const heading=panel.querySelector('.studio-heading')
  heading.querySelector('small').replaceWith(status)
  heading.querySelector('h2').textContent='个性化'
  const sections={scene:'主页主题',reading:'阅读',startup:'启动与动效'}
  const card=document.createElement('div')
  card.className='launch-card'
  card.innerHTML='<div class="launch-window"><span></span><strong></strong><small></small></div>'
  dock.before(card)
  syncControls.push(()=>{
    card.querySelector('strong').textContent=selected(field.startup)
    card.querySelector('small').textContent='启动 SzLLM-Wiki 时打开'
    card.className='launch-card '+(field.startup.value==='study'?'classic':field[field.startup.value].value)
  })
  function show(key){
    panel.dataset.view=key
    tabs.style.setProperty('--slot',Object.keys(sections).indexOf(key))
    renderCover()
    for(const item of tabs.children) item.setAttribute('aria-pressed',String(item.dataset.view===key))
    stage.hidden=key==='startup'
    page.hidden=key!=='reading'
    cover.hidden=scenes.hidden=scopeBar.hidden=key!=='scene'
    dock.hidden=card.hidden=key!=='startup'
    animate(key==='startup'?card:stage)
  }
  for(const [key,label] of Object.entries(sections)){
    const tab=document.createElement('button')
    tab.type='button'
    tab.dataset.view=key
    tab.textContent=label
    tab.onclick=()=>show(key)
    tabs.append(tab)
  }
  tabs.addEventListener('keydown',event=>{
    const items=Array.from(tabs.children)
    const i=items.indexOf(event.target)
    const dest={ArrowRight:(i+1)%items.length,ArrowLeft:(i+items.length-1)%items.length,
      Home:0,End:items.length-1}[event.key]
    if(dest===undefined) return
    event.preventDefault()
    items[dest].focus()
    show(items[dest].dataset.view)
  })
  show('scene')

  for(const t of targets) t.onclick=()=>{target=t.dataset.target;reflect()}
  for(const b of buttons) b.onclick=()=>{
    for(const key of ['home','subject']) if(target==='both'||key===target) field[key].value=b.dataset.preset
    reflect()
  }
  form.addEventListener('change',event=>{
    if(['home','subject'].includes(event.target.name)){
      last=event.target.name
      if(target!=='both') target=last
    }
    reflect()
  })
  reflect()
  const report = text => { form.querySelector('[role=status]').textContent = text }
  function apply(values) {
    if (!values || !inputs.every(s => Array.from(s.options).some(o => o.value === values[s.name]))) {
      report('选项不完整或不受支持，已保留原设置。')
      return
    }
    for (const s of inputs) s.value = values[s.name]
    reflect()
    report('已载入选项，保存后生效。')
  }
  const saved = form.querySelector('#saved')
  if (saved) saved.onchange = () => {
    if (saved.value) apply(JSON.parse(form.querySelector('.tools').dataset.saved)[saved.value])
  }
  const rename=form.querySelector('#renameTheme')
  if(saved){
    const name=form.querySelector('[name=name]')
    saved.addEventListener('change',()=>{rename.hidden=!saved.value})
    rename.onclick=async()=>{
      const old=saved.value
      const next=name.value.trim()
      if(!old || !next){ report('请选择预设并输入新名称。'); name.focus(); return }
      const option=saved.selectedOptions[0]
      const tools=form.querySelector('.tools')
      const values=JSON.parse(tools.dataset.saved)
      rename.disabled=saved.disabled=name.disabled=true
      try{
        const response=await fetch(form.action,{method:'POST',body:new URLSearchParams({
          op:'rename',token:field.token.value,old,name:next
        })})
        if(!response.ok) throw Error()
        const result=await response.text()
        if(result!=='ok'){ report(result); return }
        tools.dataset.saved=JSON.stringify(Object.fromEntries(
          Object.entries(values).map(([key,value])=>[key===old?next:key,value])))
        option.textContent=next
        option.value=next
        name.value=''
        report('已改名为「'+next+'」，预设内容保持不变。')
      }catch{ report('暂时无法确认改名结果，请刷新后核对。') }
      finally{ rename.disabled=saved.disabled=name.disabled=false }
    }
  }
  const file = form.querySelector('#themeFile')
  form.querySelector('#importTheme').onclick = () => file.click()
  file.onchange = async () => {
    const item = file.files[0]
    if (!item) return
    file.value = ''
    try {
      if (item.size > 16384) throw Error()
      const data = JSON.parse(await item.text())
      if (data.version !== 1) throw Error()
      apply(data)
    } catch {
      report('请选择 16 KB 以内的版本 1 外观 JSON 文件。')
    }
  }
  form.querySelector('#exportTheme').onclick = () => {
    const data = {version:1}
    for (const s of inputs) data[s.name] = s.value
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
    link.download = 'SzLLM-Wiki-theme.json'
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 1000)
  }
}
{
const scene = document.querySelector('.scene')
const pause = scene?.querySelector('.pause')
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
const ark = scene?.querySelector('.ark')
let paused = false, wake = () => {}
const disabled = () => reduced.matches || document.documentElement.dataset.motion === 'off'
const stopped = () => disabled() || paused || document.hidden
function syncMotion() {
  if (!pause) return
  pause.hidden = disabled()
  pause.textContent = paused ? '恢复动效' : '暂停动效'
  scene.classList.toggle('scene-paused',stopped())
  for (const a of ark?.getAnimations() || []) stopped() ? a.pause() : a.play()
  wake()
}
if (pause) {
  pause.onclick = () => { paused = !paused; syncMotion() }
  reduced.addEventListener('change',syncMotion)
  document.addEventListener('visibilitychange',syncMotion)
  syncMotion()
}
if (ark) ark.onclick = () => {
  if (stopped()) return
  ark.getAnimations().forEach(a=>a.cancel())
  ark.animate([{translate:'0 0'},{translate:'44vw -10vw',opacity:0,offset:.4},
    {translate:'-85vw 20vw',opacity:0,offset:.41},{translate:'0 0',opacity:1}],{duration:2300,easing:'ease-in-out'})
}
const canvas = scene?.querySelector('.planet canvas')
if (canvas) {
 const tex = new Image(), ctx = canvas.getContext('2d')
 let drag=null,shift=0,dirty=true,last=0,frame=0

tex.onload=()=>{
 if(!canvas.isConnected)return
 const n=canvas.width=canvas.height=innerWidth<801?300:480
 const r=n/2,img=ctx.createImageData(n,n),buf=document.createElement('canvas')
 buf.width=1800;buf.height=900
 const b=buf.getContext('2d');b.drawImage(tex,0,0)
 const src=b.getImageData(0,0,1800,900).data,uv=new Int32Array(n*n),light=new Float32Array(n*n),rim=new Float32Array(n*n)
 for(let i=0;i<n*n;i++){
  let x=(i%n-r)/r,y=(Math.floor(i/n)-r)/r,z=Math.sqrt(1-x*x-y*y)
  if(!isFinite(z))continue
  uv[i]=Math.min(899,Math.floor(450+Math.asin(y)*900/Math.PI))*1800+Math.floor(900+Math.atan2(x,z)*900/Math.PI)
  light[i]=.057+1.13*Math.max(0,-x*.72-y*.61+z*.28)**.65
  rim[i]=(1-z)**3*light[i];img.data[i*4+3]=255
 }
 function tick(now){
  frame=0
  if(!stopped() && drag===null) wake()
  const dt=now-last
  if(!dirty&&(stopped()||drag!==null||dt<31))return
  if(!dirty)shift=(shift+Math.min(55,dt)*.013)%1800
  last=now;dirty=false
  const off=Math.floor(shift),mix=shift-off,p=img.data
  for(let i=0;i<n*n;i++){
   let k=i*4;if(!p[k+3])continue
   let u=uv[i]%1800+off,j=4*(uv[i]+off-(u>=1800?1800:0)),l=j+(u%1800===1799?-7196:4),a=light[i],f=rim[i]
   p[k]=(src[j]+mix*(src[l]-src[j]))*a+f*119+3
   p[k+1]=(src[j+1]+mix*(src[l+1]-src[j+1]))*a+f*185+6
   p[k+2]=(src[j+2]+mix*(src[l+2]-src[j+2]))*a+f*234+16
  }
  ctx.putImageData(img,0,0)
 }
 wake=()=>{if(!frame && (dirty || !stopped())) frame=requestAnimationFrame(tick)}
 tick(0)
 scene.classList.add('planet-ready')
 canvas.dataset.ready='1'
 canvas.onkeydown=e=>{
   if(!['ArrowLeft','ArrowRight'].includes(e.key))return
   e.preventDefault()
   shift=(shift+(e.key==='ArrowLeft'?30:-30)+1800)%1800
   dirty=true;wake()
 }
 canvas.onpointerdown=e=>{drag=e.clientX;canvas.setPointerCapture(e.pointerId)}
 canvas.onpointermove=e=>{if(drag!==null){shift=((shift+2*(drag-e.clientX))%1800+1800)%1800;drag=e.clientX;dirty=true;wake()}}
 canvas.onlostpointercapture=()=>{drag=null;wake()}
}
tex.src='themes/surface.webp'
}
}

;(()=>{
  const nav=document.querySelector('.prose > nav.topics')
  if(!nav || !document.querySelector('#content') || nav.querySelector('[data-wiki-practice]')) return
  const items=document.querySelectorAll('.prose article.item')
  const entry=document.createElement('button')
  entry.type='button'
  entry.dataset.wikiPractice=''
  entry.disabled=!items.length
  entry.textContent=items.length?'边读边练 · '+items.length+' 题':'本节暂无练习'
  if(items.length){
    entry.title='跳到本节练习'
    entry.onclick=()=>{
      items[0].scrollIntoView({block:'center'})
      items[0].querySelector('a')?.focus({preventScroll:true})
    }
  }
  nav.append(entry)
})()
