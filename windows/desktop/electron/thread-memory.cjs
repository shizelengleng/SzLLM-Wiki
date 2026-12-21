const {randomUUID}=require('node:crypto')

// Notes belong to a specific source turn. Removing the thread removes its notes.
function editMemory(row,input){
 const {sourceId,text,version}=input
 if(typeof sourceId!=='string'||!row.turns.some(t=>t.requestId===sourceId))throw Error('source')
 const notes=row.notes||[]
 const previous=notes.find(n=>n.sourceId===sourceId)
 if(previous?.version!==version)throw Error('stale note')
 const rest=notes.filter(n=>n!==previous)
 if(text===null&&previous)return {...row,notes:rest}
 if(typeof text!=='string'||!text.trim()||text.length>1200)throw Error('note')
 const now=Date.now()
 rest.push({sourceId,text:text.trim(),created:previous?.created??now,updated:now,version:randomUUID()})
 return {...row,notes:rest}
}

// Never inherit an attachment from a saved row or a retry.
function outbound(row,input,channel,rows){
 const {notes,...task}=row
 if(input.attach===undefined)return task
 const {version,recipient,questionId}=input.attach
 const question=row.turns.at(-1)
 const source=input.attach.sourceThread
 const pool=source?rows?.get(source)?.notes:notes
 const note=pool?.find(n=>n.version===version)
 if(!note||recipient!==channel||!question||question.reply||question.requestId!==questionId)throw Error('stale attachment')
 return {...task,selector:{...row.selector,text:row.selector.text+'\n\n个人笔记（仅供参考）：\n'+note.text}}
}
module.exports={editMemory,outbound}
