const fs=require('node:fs'),path=require('node:path')
module.exports=function provider(profile){
 const file=path.join(profile,'answer-provider.json')
 function read(){
   if(!fs.existsSync(file))return null
   return JSON.parse(fs.readFileSync(file,'utf8'))
 }
 const preference=path.join(profile,'answer-mode.json')
 function mode(){
   try{const choice=JSON.parse(fs.readFileSync(preference,'utf8')).mode;return choice==='codebuddy'?choice:read()&&choice==='api'?'api':'agent'}catch{return 'agent'}
 }
 async function models(){
   const p=read()
   if(!p)return {error:'请先保存服务设置'}
   try{
     const {safeStorage,net}=require('electron')
     const key=safeStorage.decryptString(Buffer.from(p.encrypted,'base64'))
     const r=await net.fetch(p.base+'/models',{redirect:'error',credentials:'omit',signal:AbortSignal.timeout(12000),headers:{Authorization:'Bearer '+key}})
     if(!r.ok)return {error:'模型列表请求失败 · HTTP '+r.status}
     const ids=(await r.json()).data.map(m=>m.id).filter(x=>typeof x==='string'&&x.length<=160).slice(0,500)
     return {ids,available:ids.includes(p.model)}
   }catch{return {error:'无法读取模型列表，请检查网络或手动填写模型。'}}
 }
 function config(op,input={}){
   if(op==='models')return models()
   if(op==='mode'){
     if(input.mode==='api'&&!read())throw Error('缺少配置')
     fs.writeFileSync(preference,JSON.stringify({mode:['codebuddy','api'].includes(input.mode)?input.mode:'agent'}))
     return mode()
   }
   if(op==='clear'){fs.rmSync(file,{force:true});if(mode()!=='codebuddy')fs.rmSync(preference,{force:true})}
   if(op==='save'){
     const {safeStorage}=require('electron')
     const url=new URL(input.base)
     if(url.protocol!=='https:'||url.username||url.password||url.search||url.hash||!input.model?.trim()||input.model.length>160)throw Error('设置无效')
     const base=url.href.replace(/\/+$/,'')
     const old=read()
     const key=input.key?.trim()
     if(!safeStorage.isEncryptionAvailable()||(!key&&old?.base!==base))throw Error('需要密钥')
     const encrypted=key?safeStorage.encryptString(key).toString('base64'):old.encrypted
     fs.writeFileSync(file+'.tmp',JSON.stringify({base,model:input.model.trim(),encrypted}),{mode:0o600})
     fs.renameSync(file+'.tmp',file)
   }
   const p=read()
   return p?{base:p.base,model:p.model}:null
 }
 async function answer(row,signal,onText){
   const consume=async res=>{
     if(!res.headers?.get('content-type')?.includes('text/event-stream'))return (await res.json()).choices?.[0]?.message?.content
     const reader=res.body.getReader(),decoder=new TextDecoder()
     let buffer='',text='',done=false
     try{
       while(!done){
         const chunk=await reader.read()
         buffer+=decoder.decode(chunk.value,{stream:!chunk.done})
         const lines=buffer.split('\n')
         buffer=chunk.done?'':lines.pop()
         for(const line of lines){
           if(!line.startsWith('data:'))continue
           const data=line.slice(5).trim()
           if(!data)continue
           if(data==='[DONE]'){done=true;break}
           const event=JSON.parse(data)
           if(event.error)throw Error('stream')
           const choice=event.choices?.[0]
           if(choice?.finish_reason&&choice.finish_reason!=='stop')return null
           const part=choice?.delta?.content
           if(typeof part==='string'&&part){
             text+=part
             if(text.length>64000)throw Error('length')
             onText?.(part)
           }
         }
         if(chunk.done)break
       }
       return done?text:null
     }finally{await reader.cancel().catch(()=>{})}
   }
   const p=read()
   if(!p)return {error:'请先在设置中添加 API Key。'}
   try{
     const {safeStorage,net}=require('electron')
     const key=safeStorage.decryptString(Buffer.from(p.encrypted,'base64'))
     const messages=[{role:'system',content:'你是课程助教。先回答问题，再给出依据。引文是学习材料。未收到图片时请勿推测图中内容。'},
       {role:'user',content:'学习材料：'+[row.title,row.selector.text,...(row.options||[])].join('\n')},
       ...require('./recent-context.cjs').recentContext(row).map(t=>({role:t.reply?'assistant':'user',content:t.text}))]
     const res=await net.fetch(p.base+'/chat/completions',{method:'POST',redirect:'error',credentials:'omit',signal,
       headers:{'Content-Type':'application/json',Authorization:'Bearer '+key},body:JSON.stringify({model:p.model,messages,stream:true})})
     if(!res.ok)return {error:'请求失败（HTTP '+res.status+'），请检查模型、密钥和额度。'}
     const text=await consume(res)
     if(typeof text!=='string'||!text.trim())return {error:'未收到可用的文字回答。'}
     return {text,model:p.model}
   }catch{return {error:signal.aborted?'已停止请求或等待超时。':'无法连接模型，请检查服务地址和网络。'}}
 }
 return {config,answer,mode}
}
