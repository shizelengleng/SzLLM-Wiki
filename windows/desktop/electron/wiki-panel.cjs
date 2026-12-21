const {BrowserWindow,ipcMain,WebContentsView,Menu}=require('electron')
const {contextMenuTemplate}=require('./context-menu.cjs')
const codec=require('./right-panel-layout-codec.cjs')
const fs=require('node:fs')
const path=require('node:path')

module.exports=function companion(main,hub,profile,testing){
  const file=path.join(profile,'wiki-panel.json')
  const key=['draft','practice'], id=['plugin','szllm-wiki','practice']
  let width=490, child, active
  try {
    const saved=codec.readViews(fs.readFileSync(file,'utf8'))?.get(JSON.stringify(key))
    if(saved?.layout.active?.join('/')===id.join('/')) width=saved.layout.width||width
  } catch {} // Optional preference.
  let visible=false, overlay=false, threadGap=0
  main.on('thread-gap',width=>{threadGap=width;layout()})
  main.on('agent-overlay',open=>{overlay=open;layout()})
  let pins, pinURL, pinOpen=false, cropping=false
  function syncSkin(c){
    const theme=main.desktopTheme
    if(!theme||c.isDestroyed())return
    if(theme.palette!=='auto')return c.send('desktop-theme',theme)
    main.webContents.executeJavaScript('document.documentElement.dataset.skin').then(palette=>{
      if(!c.isDestroyed()&&theme===main.desktopTheme)c.send('desktop-theme',['linen','mist','iris','dusk','ink'].includes(palette)?{...theme,palette}:theme)
    }).catch(()=>{})
  }
  wcTheme()
  function wcTheme(){
    main.webContents.ipc.on('wiki:skin',e=>{
      if(e.senderFrame===main.webContents.mainFrame)for(const v of [pins,child])if(v)syncSkin(v.webContents)
    })
  }
  const windows=new Map()
  function undock(view){
    if(windows.has(view))return windows.get(view).focus()
    const win=new BrowserWindow({width,height:720,minWidth:360,minHeight:380,autoHideMenuBar:true,title:view===pins?'贴图答疑':'随文练习'})
    windows.set(view,win)
    main.contentView.removeChildView(view)
    win.contentView.addChildView(view)
    const fit=()=>{const [width,height]=win.getContentSize();view.setBounds({x:0,y:0,width,height})}
    win.on('resize',fit);fit();view.setVisible(true)
    win.on('close',()=>{if(windows.has(view))dock(view)})
    view.webContents.send('wiki:mode',true)
    layout()
  }
  function dock(view){
    const win=windows.get(view)
    if(!win)return
    windows.delete(view)
    win.contentView.removeChildView(view)
    main.contentView.addChildView(view)
    view.webContents.send('wiki:mode',false)
    if(view===pins){pinOpen=true;if(!windows.has(child))visible=false}
    else{visible=true;if(!windows.has(pins))pinOpen=false}
    main.webContents.send('study:hide')
    layout()
  }
  function drop(view){
    const win=windows.get(view)
    if(win){windows.delete(view);win.contentView.removeChildView(view);win.destroy()}
    else if(!main.isDestroyed())main.contentView.removeChildView(view)
    if(!view.webContents.isDestroyed())view.webContents.close()
  }
  const wc=main.webContents
  wc.ipc.on('wiki:pins',event=>{
    const u=new URL(wc.getURL())
    if(event.senderFrame!==wc.mainFrame||u.origin!==hub.origin||!/^\/s\/[a-f0-9]{24}\//.test(u.pathname))return
    if(windows.has(pins))return windows.get(pins).focus()
    if(pinOpen&&!threadGap){pinOpen=false;layout();return}
    main.webContents.send('study:hide')
    if(!windows.has(child))visible=false
    pinOpen=true
    if(!pins){
      pinURL=new URL('./',u).href
      const v=pins=new WebContentsView({webPreferences:{preload:path.join(__dirname,'pin-view.cjs'),sandbox:true,contextIsolation:true,nodeIntegration:false}})
      main.contentView.addChildView(v)
      const c=v.webContents
      let running=false
      c.ipc.handle('wiki:vision',async(e,png,question)=>{
        if(e.senderFrame!==c.mainFrame||v!==pins||c.getURL()!==pinURL||running||
           typeof png!=='string'||png.length>8000000||typeof question!=='string'||question.length>1200)
          return {error:'请等待上一条完成，或缩小截图后重试。'}
        running=true
        const abort=new AbortController()
        const stop=()=>abort.abort()
        c.once('destroyed',stop)
        try{return await require('./codebuddy.cjs').answer({title:'截图答疑',selector:{},turns:[{text:question.trim()||'请识别图中题目，说明关键条件和解题思路。看不清的地方请指出。'}]},AbortSignal.any([abort.signal,AbortSignal.timeout(120000)]),null,png)}
        finally{running=false;c.off('destroyed',stop)}
      })
      main.emit('pin-created',c)
      const theme=()=>syncSkin(c)
      main.on('desktop-theme',theme)
      c.once('destroyed',()=>main.off('desktop-theme',theme))
      c.on('dom-ready',theme)
      c.setWindowOpenHandler(()=>({action:'deny'}))
      c.on('will-navigate',(e,url)=>{
        e.preventDefault()
        const to=new URL(url)
        if(to.origin===hub.origin&&to.pathname===new URL('journal',pinURL).pathname){pinOpen=false;layout();wc.loadURL(url)}
      })
      c.ipc.on('wiki:snap',async e=>{
        if(e.senderFrame!==c.mainFrame||cropping||v!==pins)return
        cropping=true;layout();main.show();main.focus()
        try{
          await new Promise(r=>setTimeout(r,180))
          const img=await wc.capturePage()
          if(v===pins)wc.send('wiki:crop',img.toPNG())
        }catch(err){console.error(err);cropping=false;layout()}
      })
      c.loadURL(pinURL).catch(()=>{if(v===pins){drop(v);pins=null;pinOpen=false;layout()}})
    }
    layout()
  })
  wc.ipc.on('wiki:cropped',(e,png)=>{
    if(e.senderFrame===wc.mainFrame&&pins&&typeof png==='string'&&png.startsWith('data:image/png;base64,')&&png.length<33554432){
      pins.webContents.send('wiki:image',png);windows.get(pins)?.focus()
    }
  })
  wc.ipc.on('wiki:crop-end',()=>{cropping=false;layout()})
  function layout(){
    if(main.isDestroyed())return
    const [w,h]=main.getContentSize()
    const size=w<850?w:Math.min(width,w-480)
    const current=cropping||overlay||threadGap?null:pinOpen&&!windows.has(pins)?pins:visible&&!windows.has(child)?child:null
    for(const view of [child,pins]){
      if(!view||windows.has(view))continue
      view.setBounds({x:w-size,y:0,width:size,height:h})
      view.setVisible(view===current)
    }
    const gap=threadGap ? (threadGap>0&&w/main.webContents.getZoomFactor()>=900?threadGap:0) : current && size<w ? Math.round(size/main.webContents.getZoomFactor()) : 0
    main.webContents.executeJavaScript('document.documentElement.toggleAttribute("data-docked",'+gap+'>0);document.documentElement.style.setProperty("--dock-gap","'+gap+'px")').catch(()=>{})
  }
  function clear(){
    if(!child)return
    const view=child
    child=active=undefined
    visible=false
    drop(view)
    layout()
  }
  function controls(event,action){
    const view=[child,pins].find(v=>v&&v.webContents===event.sender)
    if(!view||event.senderFrame!==event.sender.mainFrame)return
    if(action==='float'){
      const win=windows.get(view)
      if(win)win.close()
      else undock(view)
      return
    }
    if(action==='hide'){
      windows.get(view)?.close()
      if(view===pins)pinOpen=false
      else visible=false
      main.webContents.focus()
    }else if(action==='less'||action==='more'){
      width=Math.max(360,Math.min(760,width+(action==='less'?-50:50)))
      const state=codec.parseLayout({entries:[{id}],active:id,recent:[id],visible:false,width},key,1)
      if(state)try{fs.writeFileSync(file,codec.writeViews(new Map([[JSON.stringify(key),codec.savedView(key,state)]])))}catch{}
    }
    layout()
  }
  main.on('resize',layout)
  main.webContents.on('dom-ready',()=>{
    main.webContents.insertCSS('html[data-docked] body{margin-right:var(--dock-gap)!important;max-width:calc(100% - var(--dock-gap))!important}html[data-docked] .reading{display:block!important}html[data-docked] .reading :is(aside,.lesson-rail){display:none!important}html[data-docked] .reading .prose{width:100%!important;max-width:760px!important;margin:auto!important;box-sizing:border-box}html[data-docked] #pins{right:var(--dock-gap)!important}').catch(()=>{})
    layout()
  })
  ipcMain.on('wiki:dock',controls)
  function context(hint){
    const url=new URL(main.webContents.getURL())
    const topic=url.searchParams.get('topic') || hint
    if(url.origin!==hub.origin || !/^\/s\/[a-f0-9]{24}\/study$/.test(url.pathname) || typeof topic!=='string'||!topic||topic.length>256)return
    url.search=new URLSearchParams({topic})
    url.hash=''
    return url.href
  }
  function open(event,hint){
    if(event.sender!==main.webContents || event.senderFrame!==event.sender.mainFrame)return
    const target=context(hint)
    if(!target)return
    if(child && active!==target && require('electron').dialog.showMessageBoxSync(main,{
      message:'切换到本节练习会清除上一节未提交的内容。',buttons:['继续原题','切换到本节'],cancelId:0
    })===1)clear()
    if(threadGap)main.webContents.send('study:hide')
    visible=true
    if(windows.has(child))return windows.get(child).focus()
    if(!windows.has(pins))pinOpen=false
    if(child){layout();child.webContents.focus();return}
    active=target
    const panel=child=new WebContentsView({webPreferences:{
      preload:path.join(__dirname,'wiki-controls.cjs'),sandbox:true,contextIsolation:true,nodeIntegration:false}})
    main.contentView.addChildView(panel)
    layout()
    const c=panel.webContents
    const syncTheme=()=>syncSkin(c)
    main.on('desktop-theme',syncTheme)
    c.on('dom-ready',syncTheme)
    c.once('destroyed',()=>main.removeListener('desktop-theme',syncTheme))
    const permitted=raw=>{
      const url=new URL(raw)
      return url.origin===hub.origin && (url.pathname===new URL(target).pathname ||
        ['answer','followup'].some(route=>url.pathname===new URL(route,target).pathname))
    }
    c.on('will-navigate',(e,u)=>{if(!permitted(u))e.preventDefault()})
    c.on('will-redirect',(e,u)=>{if(!permitted(u))e.preventDefault()})
    c.setWindowOpenHandler(({url})=>{
      const ref=new URL(url)
      const prefix=new URL('read/',target).pathname
      if(ref.origin===hub.origin && ref.pathname.startsWith(prefix) && /^\d+$/.test(ref.pathname.slice(prefix.length))){
        main.openSource?.(url)
      }
      return {action:'deny'}
    })
    c.on('context-menu',(_,params)=>{
      const items=contextMenuTemplate(params,c)
      if(items)Menu.buildFromTemplate(items).popup({window:main,frame:params.frame})
    })
    function failed(){
      if(child!==panel)return
      clear()
      if(!testing)require('electron').dialog.showErrorBox('边读边练','未能载入练习，请检查本地工作台服务后重试。')
    }
    c.on('render-process-gone',failed)
    c.on('did-finish-load',async()=>{
      if(!permitted(c.getURL()))return failed()
      try{
        await c.insertCSS('body>header,#pins,.reading aside,.lesson-rail,.reading .prose>:not(.item):not(h1){display:none!important}body .reading{display:block!important;margin-top:10px}.reading .prose h1{font-size:21px!important}.reading .prose article.item{background:transparent;color:inherit;padding:14px;margin:10px 0;border:1px solid var(--line);border-radius:12px}.reading .prose article.item a{color:var(--title)}.reading .prose article.item small{color:var(--muted)}')
        await c.insertCSS(`
          #dock-controls{display:flex;justify-content:flex-end;gap:6px;position:sticky;top:0;background:inherit;z-index:100;padding:8px}
          #dock-controls button{width:auto;margin:0;padding:6px 12px;background:transparent;color:inherit;border:1px solid var(--line);border-radius:9px}
          body{border-left:1px solid var(--line);min-height:100vh}
          .practice>.learn:first-child{display:none}
          #practice-back{display:inline-block;margin:14px 0}








        `)
        if(c.getURL()===target)await c.executeJavaScript(`(()=>{
          const heading=document.querySelector('.prose h1')
          if(!heading)return
          const count=document.querySelectorAll('.prose article.item').length
          heading.textContent=heading.textContent.trim()+' · '+count+' 题'
        })()`)
        else await c.executeJavaScript(`(()=>{
          const back=document.createElement('a')
          back.href=${JSON.stringify(target)}
          back.textContent='← 本节练习'
          back.id='practice-back'
          document.querySelector('#dock-controls').after(back)
        })()`)
      }catch{if(!c.isDestroyed()&&!c.isLoading())failed()}
    })
    panel.webContents.loadURL(target).catch(failed)
  }
  ipcMain.on('wiki:practice',open)
  function sync(){
    cropping=false
    if(pins&&!main.webContents.getURL().startsWith(pinURL)){drop(pins);pins=null;pinOpen=false;layout()}
    if(!child)return
    const current=new URL(main.webContents.getURL())
    if(current.origin!==hub.origin||!current.pathname.startsWith(new URL('./',active).pathname))clear()
    else if(current.pathname!==new URL(active).pathname&&!windows.has(child)){visible=false;layout()}
  }
  main.webContents.on('did-navigate',sync)
  main.webContents.on('did-navigate-in-page',sync)
  main.on('closed',()=>{
    if(pins){drop(pins);pins=null}
    ipcMain.removeListener('wiki:practice',open)
    ipcMain.removeListener('wiki:dock',controls)
    clear()
  })
  return ()=>child
}
