const {BrowserWindow}=require('electron')
const path=require('node:path')
module.exports=function attach(main,hub){
 const wc=main.webContents
 const windows=new Map()
 function local(raw){
   try{
     const u=new URL(raw)
     return u.origin===hub.origin && /^\/s\/[a-f0-9]{24}\/read\/\d+$/.test(u.pathname) &&
       new URL(wc.getURL()).pathname.startsWith(new URL('../',u).pathname)
   }catch{return false}
 }
 function show(raw){
   if(!local(raw))return false
   const key=new URL(raw).href
   const existing=windows.get(key)
   if(existing&&existing.webContents.getURL()===key){existing.restore();existing.show();existing.focus();return true}
   const win=new BrowserWindow({parent:main,width:790,height:850,minWidth:420,minHeight:360,show:false,autoHideMenuBar:true,webPreferences:{sandbox:true,contextIsolation:true,nodeIntegration:false,preload:path.join(__dirname,'source-reader.cjs')}})
   windows.set(key,win)
   const c=win.webContents
   const sync=()=>{if(main.desktopTheme&&!c.isDestroyed())c.send('desktop-theme',main.desktopTheme)}
   main.on('desktop-theme',sync)
   win.once('closed',()=>{main.off('desktop-theme',sync);if(windows.get(key)===win)windows.delete(key)})
   c.on('dom-ready',sync)
   c.setWindowOpenHandler(()=>({action:'deny'}))
   for(const event of ['will-navigate','will-redirect'])c.on(event,(e,url)=>{
     if(local(url))return
     e.preventDefault()
     const dest=new URL(url)
     if(event==='will-navigate'&&local(c.getURL())&&dest.origin===hub.origin&&dest.pathname===new URL('../study',c.getURL()).pathname)wc.loadURL(url).then(()=>main.focus()).catch(()=>{})
   })
   c.ipc.on('source:full',e=>{
     if(e.senderFrame===c.mainFrame&&local(c.getURL()))wc.loadURL(c.getURL()).then(()=>{if(!win.isDestroyed())win.close();main.focus()}).catch(()=>{})
   })
   win.once('ready-to-show',()=>win.show())
   win.loadURL(key).catch(()=>{if(!win.isDestroyed())win.close()})
   return true
 }
 main.openSource=show
 wc.ipc.on('source:open',(event,url)=>{
   if(event.senderFrame===wc.mainFrame&&new URL(wc.getURL()).pathname.endsWith('/study')&&typeof url==='string')show(url)
 })
 wc.on('will-navigate',(e,u)=>{if(new URL(wc.getURL()).pathname.endsWith('/study')&&show(u))e.preventDefault()})
 wc.setWindowOpenHandler(({url})=>{
   if(!show(url)&&new URL(url).origin===hub.origin)void main.loadURL(url)
   return {action:'deny'}
 })
}
