const {BrowserWindow,shell}=require('electron')
const fs=require('node:fs'),path=require('node:path')
const home='https://chat.deepseek.com/'
function valid(raw){
 try{const u=new URL(raw);return u.origin===new URL(home).origin&&!u.username&&!u.password}catch{return false}
}
module.exports=function attach(main,hub,profile){

 const c=main.webContents
 c.session.setDisplayMediaRequestHandler((request,done)=>{
   if(request.frame===c.mainFrame && request.userGesture && request.videoRequested && !request.audioRequested && new URL(c.getURL()).origin===hub.origin){
     done({video:request.frame})
   }else done({})
 })
 let pending='',owner
 function bind(c){
 c.ipc.handle('wiki:copy-pin',async(event,data)=>{
   if(event.senderFrame!==c.mainFrame||new URL(c.getURL()).origin!==hub.origin||typeof data!=='string'||data.length>33554432||!data.startsWith('data:image/png;base64,'))throw Error('image')
   const {ClipboardItem,clipboard}=require('electron')
   const png=Buffer.from(data.slice(22),'base64')
   await clipboard.write([new ClipboardItem({'image/png':new Blob([png],{type:'image/png'})})])
 })

 c.ipc.handle('wiki:ask',async(e,action,png)=>{
   if(e.senderFrame!==c.mainFrame||new URL(e.senderFrame.url).origin!==hub.origin)throw Error('origin')
   if(action==='browser')return shell.openExternal(home)
   if(png&&(typeof png!=='string'||!png.startsWith('data:image/png;base64,')||png.length>33554432))throw Error('image')
   owner=c;pending=png||''
   if(!win||win.isDestroyed()){
     win=new BrowserWindow({width:510,height:780,minWidth:360,minHeight:440,show:false,autoHideMenuBar:true,title:'DeepSeek · 答疑',webPreferences:{preload:path.join(__dirname,'qa-bridge.cjs'),partition:'persist:sz-wiki-qa',sandbox:true,nodeIntegration:false,contextIsolation:true}})
     const c=win.webContents
     const trusted=e=>e.senderFrame===c.mainFrame&&valid(c.getURL())&&owner&&!owner.isDestroyed()
     c.ipc.handle('wiki:pending',e=>trusted(e)&&!!pending)
     c.ipc.handle('wiki:take',e=>{if(!trusted(e))return '';const png=pending;pending='';return png})
     c.ipc.on('wiki:reply',(e,text)=>{if(trusted(e)&&typeof text==='string')owner.send('wiki:reply',text.slice(0,32000))})
     c.setWindowOpenHandler(()=>({action:'deny'}))
     for(const event of ['will-navigate','will-redirect'])c.on(event,(e,u)=>{if(!valid(u))e.preventDefault()})
     c.on('did-navigate',remember)
     c.on('did-navigate-in-page',(e,u,top)=>{if(top)remember(e,u)})
     c.on('render-process-gone',()=>{failed=true})
     win.on('close',e=>{if(!closing){e.preventDefault();win.hide()}})
     load()
   }else if(failed)load()
   if(win.isMinimized())win.restore()
   win.show();win.focus()
   win.webContents.send('wiki:fill')
   return png?'请在 DeepSeek 空白对话核对图片与提示词。':'小窗已打开'
 })
 }
 bind(c)
 main.on('pin-created',bind)
 let win,closing=false,failed=false

 const file=path.join(profile,'deepseek-view.json')
 function restore(){
   try{const u=JSON.parse(fs.readFileSync(file,'utf8')).url
     if(valid(u)&&/^\/a\/chat\/s\/[\w-]+$/.test(new URL(u).pathname))return u
   }catch{}
   return home
 }
 function remember(_,raw){
   if(!valid(raw))return
   const u=new URL(raw)
   if(u.pathname!=='/'&&!/^\/a\/chat\/s\/[\w-]+$/.test(u.pathname))return
   try{fs.writeFileSync(file,JSON.stringify({url:u.origin+u.pathname}))}catch{}
 }
 function fallback(current,message='无法连接 DeepSeek。请检查网络，然后重试。'){
   const html=`<!doctype html><meta charset="utf-8"><title>SzLLM-Wiki 答疑</title><style>body{margin:0;background:#202126;color:#f4f1ed;font:15px/1.7 system-ui,"Microsoft YaHei",sans-serif;display:grid;place-items:center;min-height:100vh}.card{width:min(430px,calc(100vw - 48px));padding:28px;border:1px solid #ffffff24;border-radius:18px;background:#292a31;box-shadow:0 16px 50px #0005}h1{font-size:20px;margin:0 0 12px}p{color:#bdb8c7}button{border:1px solid #a78bfa88;background:#8b6ee8;color:#fff;border-radius:10px;padding:9px 16px;cursor:pointer}</style><main class="card"><h1>答疑窗口正在等待连接</h1><p>${String(message).replace(/[&<>]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[m]))}</p><button id="retry">重新连接 DeepSeek</button></main><script>retry.onclick=()=>location.href=${JSON.stringify(home)}</script>`
   current.loadURL('data:text/html;charset=utf-8,'+encodeURIComponent(html)).catch(()=>{})
 }
 function load(){
   const current=win
   failed=false
   current.loadURL('data:text/html;charset=utf-8,'+encodeURIComponent('<meta charset=utf-8><body style="margin:0;background:#202126;color:#ddd;font:15px system-ui;padding:28px">正在连接 DeepSeek…</body>')).catch(()=>{})
   setTimeout(()=>{if(!current.isDestroyed()&&current.getURL().startsWith('data:'))fallback(current,'连接 DeepSeek 超时。可点击下方按钮重试，或先检查网络。')},9000)
   current.loadURL(restore()).catch(err=>{
     if(current.isDestroyed()||err.code==='ERR_ABORTED')return
     failed=true
     fallback(current,err.message)
   })
 }

 function stop(){closing=true;if(win&&!win.isDestroyed())win.destroy()}
 main.once('closed',stop)
 require('electron').app.once('before-quit',stop)
 return ()=>win
}

