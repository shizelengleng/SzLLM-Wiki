const {app,dialog,ipcMain,Menu,shell,clipboard}=require('electron')
const fs=require('node:fs'),path=require('node:path')
const run=require('node:util').promisify(require('node:child_process').execFile)
const base=path.resolve(__dirname,'../..')
const bundled=fs.existsSync(path.join(base,'python/python.exe'))
const skill=bundled?path.join(base,'skill'):path.resolve(base,'../SzLLM-Wiki')
const prefs=()=>path.join(app.getPath('userData'),'workspace.json')
let root
async function bridge(...args){
 const py=bundled?path.join(base,'python/python.exe'):'python'
 const params=['-Es','-B','-X','utf8',path.join(__dirname,'course-bridge.py'),...args]
 const options={windowsHide:true,timeout:60000}
 const r=await run(py,params,options).catch(e=>{
   if(!bundled&&e.code==='ENOENT')return run('py',['-3',...params],options)
   throw Error(e.stderr||e.message)
 })
 return JSON.parse(r.stdout)
}
async function choose(){
 const result=await dialog.showOpenDialog({title:'选择已有工作区，或选择空目录建立第一门课程',properties:['openDirectory','createDirectory']})
 if(result.canceled)return null
 const dir=result.filePaths[0]
 if(fs.existsSync(path.join(dir,'subjects'))&&fs.existsSync(path.join(dir,'workspace.json'))&&JSON.parse(fs.readFileSync(path.join(dir,'workspace.json'),'utf8')).active)return dir
 const pick=await dialog.showOpenDialog({title:'选择第一门课的资料文件夹，按文件夹命名并引用原件',properties:['openDirectory']})
 if(pick.canceled)return null
 const name=path.basename(pick.filePaths[0])
 if((await dialog.showMessageBox({message:'创建「'+name+'」并引用该资料夹？',detail:pick.filePaths[0],buttons:['创建','取消'],cancelId:1})).response)return null
 await bridge('create',dir,name,pick.filePaths[0])
 return dir
}
async function serve(){
 if(!root){
   root=fs.existsSync(prefs())?JSON.parse(fs.readFileSync(prefs())).root:await bridge('default')
   if(!root||!fs.existsSync(root))root=await choose()
   if(!root){app.quit();return}
 }
 let url
 try{url=await bridge('serve',root)}
 catch(e){
   if((await dialog.showMessageBox({message:'工作区无法打开',detail:e.message,buttons:['重新选择目录','退出'],cancelId:1})).response){app.quit();return}
   root=await choose()
   if(!root){app.quit();return}
   url=await bridge('serve',root)
 }
 fs.writeFileSync(prefs(),JSON.stringify({root}))
 return url
}
function attach(win,url){
 require('./desktop-theme.cjs').attach(win,url,app.getPath('userData'))
 const c=win.webContents
 async function info(){
   const page=new URL(c.getURL())
   const scope=page.pathname.match(/^\/s\/[a-f0-9]{24}(?=\/)/)?.[0]
   if(!scope||page.origin!==url.origin)throw Error('请先打开学科。')
   const data=await bridge('info',root,scope)
   if(c.isDestroyed()||c.getURL()!==page.href)throw Error('页面已切换，请重新打开。')
   return data
 }
 let generating=false
 let current
 function reset(){
   current=null
   win.emit('agent-overlay',false)
 }
 function send(ticket,event,value){
   if(ticket!==current||c.isDestroyed()||ticket.page!==c.getURL())return
   c.send('agent:state',event,value)
 }
 async function open(){
   if(c.isDestroyed()||!c.getURL()||new URL(c.getURL()).origin!==url.origin)return
   if(current?.page===c.getURL()&&!current.failed)return
   const ticket=current={page:c.getURL()}
   win.emit('agent-overlay',true)
   c.focus()
   send(ticket,'open')
   try{
     const {prompt,raw,...summary}=await info()
     Object.assign(ticket,{prompt,raw,snapshot:JSON.stringify(summary)})
     send(ticket,'course',summary)
   }catch{
     ticket.failed=true
     send(ticket,'error',ticket.page.includes('/s/')?'读取进度失败，请检查课程目录后重试。':'请先进入一门学科，再打开协作。')
   }
 }
 async function listener(e,op){
   if(e.sender!==c||e.senderFrame!==c.mainFrame)return
   if(!op)return open()
   const t=current
   if(!t)return
   if(op==='close')return reset()
   if(t.page!==c.getURL()||!t.prompt)return
   try{
     if(typeof op!=='string')return
     const match=/^adaptive:([a-f0-9]{32})$/.exec(op)
     if(match){
       if(generating)return send(t,'notice','正在生成，请等待。')
       generating=true
       let tmp
       try{
         const args=['adaptive',root,new URL(t.page).pathname.match(/^\/s\/[a-f0-9]{24}/)[0],match[1]]
         const task=await bridge(...args)
         if(current!==t)return
         send(t,'notice','正在生成三题并核对题库格式…')
         const result=await require('./codebuddy.cjs').generate(task,AbortSignal.timeout(150000))
         if(result.error)return send(t,'notice',result.error)
         tmp=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'sz-quiz-'))
         const file=path.join(tmp,'answers.json')
         fs.writeFileSync(file,result.text)
         await bridge(...args,file)
         if(current===t)await listener(e,'progress')
         send(t,'notice','已加入三题，刷新课程后进入练习。')
       }catch{send(t,'notice','任务已变化或题目未通过校验，请刷新进度核对。')}
       finally{generating=false;if(tmp)fs.rmSync(tmp,{recursive:true,force:true})}
       return
     }
     if(['launch','copy','preview','progress'].includes(op)){
       if(t.busy)return
       t.busy=true
       try{
         const {prompt,raw,...summary}=await info()
         if(t!==current||c.isDestroyed()||t.page!==c.getURL())return
         const snapshot=JSON.stringify(summary)
         const changed=t.snapshot!==snapshot||t.prompt!==prompt||t.raw!==raw
         Object.assign(t,{prompt,raw,snapshot})
         if(changed||op==='progress')send(t,'course',summary)
         send(t,'preview',prompt)
         if(changed&&['copy','launch'].includes(op)){
           send(t,'notice','进度已变化。请核对新任务，再点击操作。')
           return
         }
         if(op==='launch'){
           await require('./codebuddy.cjs').launch(prompt,path.dirname(raw))
           send(t,'notice','已请求打开交互终端。请在终端核对权限、样章与样题。')
         }
         if(op==='progress')send(t,'notice',changed?'已读取最新进度':'当前进度没有变化')
       }finally{t.busy=false}
     }
     if(op==='copy'){
       clipboard.writeText(t.prompt)
       send(t,'copied')
     }
     if(op==='folder'&&await shell.openPath(t.raw))send(t,'notice','资料夹无法打开')
     if(op==='refresh')c.reload()
   }catch{send(t,'notice','操作失败，请重试')}
 }
 c.on('did-start-navigation',(_,address,inPlace,main)=>{
   if(main&&current){
     if(inPlace)send(current,'dismiss')
     reset()
   }
 })
 ipcMain.on('wiki:agent',listener)
 win.once('closed',()=>ipcMain.removeListener('wiki:agent',listener))
 win.setMenu(Menu.buildFromTemplate([
   {label:'工作区',submenu:[
     {label:'Agent 协作',accelerator:'Ctrl+Shift+A',click:open},
     {label:'打开 Skill 目录',click:()=>shell.openPath(skill)},
     {label:'切换工作区…',click:async()=>{
       try{
         const dir=await choose()
         if(!dir)return
         const next=await bridge('serve',dir)
         if(new URL(next).hostname!=='127.0.0.1')throw Error('本地服务地址异常')
         fs.writeFileSync(prefs(),JSON.stringify({root:dir}))
         app.relaunch();app.quit()
       }catch(e){dialog.showErrorBox('工作区',e.message)}
     }},{role:'quit',label:'退出'}]},
   {label:'阅读',submenu:[{role:'reload',label:'刷新课程'},{role:'zoomIn',label:'放大'},{role:'zoomOut',label:'缩小'},{role:'resetZoom',label:'重置缩放'}]}
 ]))
}
module.exports={serve,attach,bridge,skill,bundled}
