const {app,BrowserWindow,Menu,dialog}=require('electron')
const path=require('node:path'), fs=require('node:fs')
const {execFile}=require('node:child_process')
const run=require('node:util').promisify(execFile)
const {waitForDevServer}=require('./dev-server-readiness.cjs')
const {attachContextMenu}=require('./context-menu.cjs')
const base=path.resolve(__dirname,'../..')
const workspace=require('./workspace.cjs')
const smoke=!workspace.bundled&&process.argv.includes('--verify-wiki')
app.setPath('userData',workspace.bundled?path.join(app.getPath('appData'),'SzLLM-Wiki'):path.join(base,smoke?'verify-profile':'desktop-profile'))
let primary
async function hub(action){
 if(!smoke)return workspace.serve()
 const r=await run('python',['-B','-X','utf8',path.join(__dirname,'wiki.py'),action,...(smoke?['--verify-wiki']:[])],{windowsHide:true,timeout:30000})
 return r.stdout.trim()
}
async function boot(){
 const address=await hub('serve');if(!address)return
 const url=new URL(address)
 if(url.protocol!=='http:'||url.hostname!=='127.0.0.1'||!/^\/s\/[a-f0-9]{24}\/(study|home|subject)$/.test(url.pathname))throw Error('Hub address')
 await waitForDevServer(url.href)
 const w=primary=new BrowserWindow({width:1380,height:880,show:false,autoHideMenuBar:true,
 icon:path.resolve(workspace.skill,'图标/SzLLM-Wiki.ico'),
 webPreferences:{preload:path.join(__dirname,'wiki-reader.cjs'),offscreen:smoke && process.argv.includes('--check-theme'),sandbox:true,nodeIntegration:false,contextIsolation:true}})
 const c=w.webContents
 w.on('page-title-updated',(e,title)=>{e.preventDefault();w.setTitle('SzLLM-Wiki Desktop · '+title.replace(/^SzLLM-Wiki · /,''))})
 c.on('will-redirect',(e,u)=>{if(new URL(u).origin!==url.origin)e.preventDefault()})
 c.session.setPermissionRequestHandler((wc,p,cb,d)=>cb(wc===c && p==='media' && d.isMainFrame && d.mediaTypes?.length===0 && d.securityOrigin===url.origin+'/'))
 c.on('will-navigate',(e,u)=>{if(new URL(u).origin!==url.origin)e.preventDefault()})
 require('./source-window.cjs')(w,url)
 attachContextMenu(w,{Menu})
 if(!smoke){
   workspace.attach(w,url)
   require('./qa-window.cjs')(w,url,app.getPath('userData'))
   const retry=async()=>{
     const choice=await dialog.showMessageBox(w,{message:'工作台连接中断',buttons:['重新连接','留在当前页'],cancelId:1})
     if(choice.response!==0||w.isDestroyed())return
     try{
       const next=new URL(await hub('serve'))
       if(next.hostname!=='127.0.0.1'||next.protocol!=='http:')throw Error('Hub address')
       url.port=next.port
       await w.loadURL(next.href)
     }catch(err){dialog.showErrorBox('无法恢复工作台',err.message)}
   }
   c.on('did-fail-load',(_,code,desc,href,top)=>{if(top&&code!==-3&&w.isVisible())void retry()})
   c.on('render-process-gone',()=>{if(!w.isDestroyed())void retry()})
   c.on('before-input-event',(event,input)=>{
     if(input.type!=='keyDown')return
     if(input.alt&&input.key==='ArrowLeft'&&c.navigationHistory.canGoBack())c.navigationHistory.goBack()
     if(input.alt&&input.key==='ArrowRight'&&c.navigationHistory.canGoForward())c.navigationHistory.goForward()
     if(input.key==='F11')w.setFullScreen(!w.isFullScreen())
   })
 }
 const panel=require('./wiki-panel.cjs')(w,url,app.getPath('userData'),smoke)
 require('./study-threads.cjs')(w,url,app.getPath('userData'),smoke?'verification':JSON.parse(fs.readFileSync(path.join(app.getPath('userData'),'workspace.json'))).root)
 await w.loadURL(url.href)
 if(!smoke){w.show();return}
 const check=process.argv.includes('--check-panel')?'./panel-check.cjs':process.argv.includes('--check-theme')?'./theme-check.cjs':'./wiki-check.cjs'
 await require(check)(w,url,hub,base,panel)
 app.exit(0)
}
if(!app.requestSingleInstanceLock())app.quit()
else{
 app.on('second-instance',()=>{const w=primary;if(w&&!w.isDestroyed()){if(w.isMinimized())w.restore();w.focus()}})
 app.on('window-all-closed',()=>app.quit())
 app.whenReady().then(boot).catch(e=>{
 if(smoke)fs.writeFileSync(path.join(base,'failure.log'),String(e.stack))
 else dialog.showErrorBox('SzLLM-Wiki',e.message)
 app.exit(1)})
}
