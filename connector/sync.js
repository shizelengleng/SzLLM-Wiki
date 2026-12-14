globalThis.collectStudy=async(token,sync,url)=>{
  if (globalThis.studySync || location.href!==url) return '页面已变化，请重试';
  const badge=document.createElement('button');
  const session={stop(){clearInterval(timer);badge.remove();if(globalThis.studySync===session) delete globalThis.studySync;}};
  let timer,busy=false,saved='',observed='';
  function report(text){badge.textContent=text+' · 停止同步';return text;}
  async function update(){
    if (location.href!==url) {session.stop();return '已切换对话';}
    if (busy) return;
    busy=true;
    try {
      const turns=readStudyTurns(), current=JSON.stringify(turns);
      if (!turns.length) return report('等待完整问答');
      if (sync && observed!==current) {observed=current;return report('等待回答完成');}
      if (current===saved) return report('已同步 '+turns.length+' 轮');
      const result=await chrome.runtime.sendMessage({token,source:url,turns});
      if (result.error) return report(result.error);
      saved=current;
      return report('已收录 '+turns.length+' 轮，新增 '+result.added+' 轮');
    } catch(e) { return report(e.message||'读取失败'); }
    finally {busy=false;}
  }
  if (sync) {
    globalThis.studySync=session;
    badge.style.cssText='position:fixed;bottom:12px;right:12px;z-index:2147483647;background:#205d56;color:white;padding:10px;border:0;border-radius:10px;cursor:pointer';
    badge.onclick=session.stop;document.body.append(badge);
    timer=setInterval(update,2200);
    addEventListener('pagehide',session.stop,{once:true});
  }
  return update();
};
