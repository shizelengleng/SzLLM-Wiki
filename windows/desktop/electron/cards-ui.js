function mountCards({entry,call,init,topic,title,source,currentRevision,scope}){
 const holder=document.createElement('div')
 document.body.append(holder)
 const shadow=holder.attachShadow({mode:'closed'})
 shadow.innerHTML=`<style>
 dialog{font:15px/1.65 "Segoe UI","Microsoft YaHei UI",sans-serif;background:var(--paper-lh,#fafaf7);color:var(--fg-lh,#25343c);border:0;border-radius:20px;padding:clamp(16px,4vw,32px);box-sizing:border-box;width:min(560px,94vw);max-height:88dvh;overflow:auto;box-shadow:0 18px 76px #101b2833;overflow-wrap:anywhere}
 dialog::backdrop{background:#12233255}
 header,footer{display:flex;align-items:center;gap:8px;flex-wrap:wrap}header{justify-content:space-between;margin-bottom:16px}footer{margin-top:16px}
 h2{font-size:20px;margin:0}small,label{display:block;color:var(--low-lh,#516467);font-size:13px;margin:8px 0}
 button,textarea,input{font:inherit;color:inherit;background:transparent;border:1px solid var(--hair-lh,#ced6d4);border-radius:10px;padding:7px 12px}
 button{cursor:pointer;font-size:14px}button:hover,.main{background:var(--active-lh,#dfede6);color:var(--on-lh,#165949)}
 textarea,input,.row{box-sizing:border-box;width:100%;text-align:left;margin:4px 0}textarea{resize:vertical;min-height:88px}
 .row{white-space:nowrap;text-overflow:ellipsis;overflow:hidden}
 article{white-space:pre-wrap;padding:20px 0;font-size:18px;border-block:1px solid var(--hair-lh,#ddd)}
 p{white-space:pre-wrap}aside{font-size:14px;margin-top:10px}
 </style><dialog aria-label="记忆卡"><header><h2>记忆卡</h2><button>关闭</button></header><section></section><footer></footer><aside role="status"></aside></dialog>`
 const dialog=shadow.querySelector('dialog'),body=shadow.querySelector('section'),foot=shadow.querySelector('footer'),msg=shadow.querySelector('aside')
 shadow.querySelector('header button').onclick=()=>dialog.close()
 let state,origin,excerpt='',local=false,busy=false
 function el(tag,text,parent=body){
   const n=document.createElement(tag);n.textContent=text;parent.append(n);return n
 }
 function reset(){body.replaceChildren();foot.replaceChildren();msg.textContent='';dialog.scrollTop=0}
 function safe(fn){return async()=>{
   if(busy)return
   busy=true
   try{await fn()}catch{msg.textContent='操作未完成。请重新打开卡组核对版本，或检查本机存储。'}
   finally{busy=false}
 }}
 function btn(text,fn,cls='',parent=foot){
   const b=el('button',text,parent);b.className=cls;b.onclick=safe(fn);return b
 }
 async function update(action,data={}){
   state=await call('cards',{action,...data})
 }
 const same=c=>c.source?.topic===origin.topic
 const stale=c=>c&&same(c)&&c.source?.version!==origin.version
 function list(){
   reset()
   if(!state.enabled){
     el('p','用选文或笔记制卡，翻面后自己评分。卡片和复习记录只保存在本机，启用后不会自动进入复习。')
     btn('启用本课记忆卡',async()=>{await update('toggle',{enabled:true});excerpt?edit():list()},'main')
     return
   }
   const cards=state.cards.filter(c=>!local||same(c))
   const due=cards.filter(c=>!stale(c)&&c.due<=Date.now())
   el('small',(local?'当前位置':'全部卡组')+'  /  '+cards.length+' 张  ·  '+due.length+' 张待复习')
   if(due.length)btn('开始复习',()=>review(due),'main',body)
   btn('新建卡片',()=>edit(),'',body)
   if(origin.topic)btn(local?'全部卡组':'只看此处',()=>{local=!local;list()},'',body)
   if(!cards.length)el('p','这里还没有卡片。选中一段正文后打开记忆卡，就能把它放在背面。')
   for(const c of cards){
     const row=btn((stale(c)?'待核对 · ':'')+c.deck+'  /  '+c.front,()=>edit(c),'row',body)
     row.title=c.front
   }
   btn('停用并保留卡组',async()=>{await update('toggle',{enabled:false});list()})
 }
 async function picture(parent,mask,editable){
   const canvas=el('canvas','',parent)
   canvas.style.cssText='width:100%;height:auto;display:block;touch-action:none;cursor:'+(editable?'crosshair':'default')
   const ctx=canvas.getContext('2d')
   const bitmap=await createImageBitmap(new Blob([mask.bytes||await call('cards',{action:'image',id:mask.id})],{type:'image/png'}))
   canvas.width=bitmap.width;canvas.height=bitmap.height
   const paint=()=>{
     ctx.clearRect(0,0,canvas.width,canvas.height)
     ctx.drawImage(bitmap,0,0)
     if(mask.rect){
       ctx.fillStyle='#275e60'
       ctx.fillRect(...mask.rect.map((n,i)=>n*(i%2?canvas.height:canvas.width)))
     }
   }
   paint()
   if(editable){
     let start
     const point=e=>{
       const r=canvas.getBoundingClientRect()
       return [(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height].map(n=>Math.min(1,Math.max(0,n)))
     }
     canvas.onpointerdown=e=>{start=point(e);if(e.isTrusted)canvas.setPointerCapture(e.pointerId)}
     canvas.onpointermove=e=>{
       if(!start)return
       const [a,b]=start,[x,y]=point(e)
       mask.rect=[Math.min(a,x),Math.min(b,y),Math.abs(a-x),Math.abs(b-y)]
       paint()
     }
     canvas.onpointerup=canvas.onpointercancel=()=>{start=null}
   }
   return ()=>{ctx.clearRect(0,0,canvas.width,canvas.height);ctx.drawImage(bitmap,0,0);bitmap.close()}
 }
 function edit(c){
   reset()
   const src=c?.source||origin
   el('small',src.title||'本课笔记')
   if(stale(c)){el('p','来源版本已变化，请对照原文。历史调度会保留。');el('small','原选文：'+(src.quote||'无'))}
   function field(name,value,tag='textarea'){
     const label=el('label',name),input=el(tag,'',label);input.value=value||'';return input
   }
   const deck=field('卡组',c?.deck||'随文摘记','input')
   const front=field('正面',c?.front),back=field('背面',c?.back||excerpt)
   btn('选中背面文字挖空',()=>{
     const {value,selectionStart:a,selectionEnd:b}=back
     if(a===b){msg.textContent='先在背面选中要回忆的词句。';return}
     front.value=value.slice(0,a)+'〔　　　　〕'+value.slice(b);msg.textContent=''
   },'',body)
   let mask=c?.mask?structuredClone(c.mask):null
   const preview=el('div','')
   const file=el('input','');file.type='file';file.accept='image/png,image/jpeg,image/webp';file.hidden=true
   const display=async()=>{
     preview.replaceChildren()
     if(!mask)return
     el('small','在图片上拖出遮挡范围，重新拖动即可调整。',preview)
     await picture(preview,mask,true)
     btn('移除图片',()=>{mask=null;preview.replaceChildren()},'',preview)
   }
   if(mask)display().catch(()=>{msg.textContent='图片不可用，请重新选择。'})
   btn('添加遮挡图',()=>file.click(),'',body)
   file.onchange=safe(async()=>{
     const f=file.files[0]
     if(!f)return
     if(f.size>16000000||!['image/png','image/webp','image/jpeg'].includes(f.type)){msg.textContent='请选择 16 MB 内的 PNG、JPEG 或 WebP。';return}
     const bmp=await createImageBitmap(f)
     const scale=Math.min(1,1360/Math.max(bmp.width,bmp.height))
     const canvas=document.createElement('canvas')
     canvas.width=Math.max(1,Math.round(bmp.width*scale));canvas.height=Math.max(1,Math.round(bmp.height*scale))
     canvas.getContext('2d').drawImage(bmp,0,0,canvas.width,canvas.height);bmp.close()
     const blob=await new Promise(resolve=>canvas.toBlob(resolve))
     mask={bytes:new Uint8Array(await blob.arrayBuffer())}
     await display()
   })
   const save=async source=>{
     if(mask&&!(mask.rect?.[2]>.005&&mask.rect?.[3]>.005)){msg.textContent='请拖出要遮挡的区域。';return}
     if(!front.value.trim()||!back.value.trim()||!deck.value.trim()){msg.textContent='请填写卡组和正反面。';return}
     await update('save',{card:{id:c?.id,revision:c?.revision,deck:deck.value.trim(),front:front.value.trim(),back:back.value.trim(),source,mask:mask?{id:mask.id,rect:mask.rect}:null},image:mask?.bytes})
     excerpt='';list()
   }
   btn('保存',()=>save(src),'main')
   if(stale(c))btn('确认使用当前来源',()=>save(origin))
   btn('返回卡组',list)
   if(c){
     let confirm=false
     const del=btn('删除',async()=>{
       if(!confirm){confirm=true;del.textContent='确认删除及复习记录';return}
       await update('delete',{id:c.id,revision:c.revision});list()
     })
   }
   front.focus()
 }
 async function review(queue){
   reset()
   if(!queue.length){list();msg.textContent='本轮已完成。';return}
   const [c,...rest]=queue
   el('small',c.deck+'  /  还剩 '+queue.length+' 张')
   el('article',c.front)
   let reveal
   if(c.mask){
     try{reveal=await picture(body,c.mask,false)}
     catch{msg.textContent='找不到遮挡图，已暂停本卡。';btn('返回卡组',list);return}
   }
   btn('查看背面',()=>{
     reveal?.()
     foot.replaceChildren();el('p',c.back)
     ;['忘记','困难','记得','轻松'].forEach((label,i)=>btn(label,async()=>{
       await update('rate',{id:c.id,revision:c.revision,rating:i+1})
       await review(rest)
     },i===2?'main':''))
     btn('结束',list)
   },'main')
   btn('结束',list)
 }
 const open=(quote='',note)=>safe(async()=>{
   reset();dialog.showModal();msg.textContent='正在读取本课卡组…'
   await init()
   excerpt=quote;local=false
   origin=note||{topic:topic||'',title:title||'课程',version:await currentRevision()||'',quote,type:topic?.startsWith('question-')?'question':topic?.startsWith('pdf:')?'pdf':'wiki'}
   await update('list')
   if(state.enabled&&excerpt)edit();else list()
 })()
 const b=entry.cloneNode(false)
 b.removeAttribute('data-discussion');b.textContent='记忆卡';b.dataset.cards=''
 b.onpointerdown=e=>e.preventDefault()
 b.onclick=()=>open(source?.contains(getSelection().anchorNode)?getSelection().getRangeAt(0).toString().trim():'')
 entry.after(b)
 return (item,note)=>open(note.text,{type:'note',topic:item.id+':'+note.sourceId,title:item.title,version:String(note.version),quote:note.text})
}


