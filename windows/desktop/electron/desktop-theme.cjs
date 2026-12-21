const fs=require('node:fs'),path=require('node:path')
const options={palette:['auto','linen','mist','iris','dusk','ink','system'],accent:['auto','jade','blue','rose','amber'],shape:['soft','square','round'],density:['regular','compact'],motion:['system','off']}
function normalize(input){
 return Object.fromEntries(Object.entries(options).map(([k,v])=>[k,v.includes(input?.[k])?input[k]:v[0]]))
}
function attach(win,url,profile){
 const c=win.webContents,file=path.join(profile,'desktop-theme.json')
 let saved=normalize()
 try{saved=normalize(JSON.parse(fs.readFileSync(file,'utf8')))}catch(e){if(e.code!=='ENOENT')console.warn('主题配置读取失败',e.message)}
 win.desktopTheme=saved
 c.ipc.handle('wiki:appearance',(e,op,data)=>{
   if(e.sender!==c||e.senderFrame!==c.mainFrame||new URL(e.senderFrame.url).origin!==url.origin)throw Error('frame')
   if(op==='read')return saved
   if(op!=='save'||Object.entries(options).some(([k,v])=>!v.includes(data?.[k])))throw Error('theme')
   const next=normalize(data)
   fs.writeFileSync(file+'.tmp',JSON.stringify(next,null,2))
   fs.renameSync(file+'.tmp',file)
   saved=win.desktopTheme=next
   win.emit('desktop-theme',next)
   return next
 })
}
module.exports={attach,normalize}
