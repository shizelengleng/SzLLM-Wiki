// Local history budget, not a claim about the provider's token capacity.
// Never shorten the current question or mutate the stored conversation.
function recentContext(row){
 const turns=row.turns.slice(-6).map(t=>({text:t.text,reply:!!t.reply}))
 const size=()=>JSON.stringify({title:row.title,quote:row.selector.text,options:row.options,
   turns:turns.map(t=>({role:t.reply?'assistant':'student',text:t.text}))}).length
 while(turns.length>1&&(turns[0].reply||size()>14000))turns.shift()
 return turns
}
// Only fields already present in the text task may enter the external packet.
function taskContext(row){
 const turns=recentContext(row)
 const current=turns.at(-1)?.reply===false?turns.pop().text:null
 return {
   version:1,
   source:{title:row.title,quote:row.selector.text,options:[...(row.options||[])]},
   history:turns,
   question:current,
   omitted:row.turns.length-turns.length-Number(current!==null)
 }
}

// Recompute from the active course. Drafts, edits and queue retries are not events.
function learningActivity(rows,topic){
 const totals={threads:0,questions:0,replies:0,lastActivity:null}
 for(const row of rows){
   if(topic!==undefined&&row.topic!==topic)continue
   let counted=false
   for(const turn of row.turns){
     if(typeof turn?.text!=='string'||!turn.text.trim())continue
     if(!counted){totals.threads++;counted=true}
     if(turn.reply)totals.replies++
     else totals.questions++
     if(Number.isSafeInteger(turn.time)&&turn.time>(totals.lastActivity??0))totals.lastActivity=turn.time
   }
 }
 return totals
}
module.exports={recentContext,taskContext,learningActivity}
