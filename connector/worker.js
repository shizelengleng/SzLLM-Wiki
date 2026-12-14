const local=/^http:\/\/127\.0\.0\.1:\d+$/;
chrome.runtime.onMessage.addListener((msg,sender,reply)=>{
  if (!sender.tab || sender.frameId!==0) return;
  (async()=>{
    if (msg.op==='draft' && local.test(sender.origin)) {
      if (typeof msg.png!=='string' || !msg.png.startsWith('data:image/png;base64,') || msg.png.length>6100000) return {error:'请缩小选区后重试'};
      const win=await chrome.windows.create({type:'popup',url:'https://chat.deepseek.com/',width:490,height:760,focused:true});
      const tab=win.tabs?.[0]?.id ?? (await chrome.tabs.query({windowId:win.id}))[0]?.id;
      if(!tab)return {error:'无法定位答疑小窗'};
      let last,stable=0;
      for(let i=0;i<45;i++) {
        await new Promise(resolve=>setTimeout(resolve,400));
        const ready=await chrome.tabs.sendMessage(tab,{op:'ready'},{frameId:0}).catch(()=>null);
        last=ready;
        stable=ready?.ok ? stable+1 : 0;
        if(stable<2)continue;
        const result=await chrome.tabs.sendMessage(tab,{op:'fill',png:msg.png,explain:msg.explain},{frameId:0});
        if(!result?.retry)return result;
        stable=0;
      }
      return {error:!last?'小窗未连接扩展，请检查 DeepSeek 站点访问权限':last.login?'请先登录 DeepSeek，再带图打开':last.reason || '未找到可用输入框'};
    }
    if (msg.op==='pair' && local.test(sender.origin)) {
      const target={tab:sender.tab.id,origin:sender.origin,key:msg.key,name:msg.name,token:crypto.randomUUID()};
      await chrome.storage.session.set({target});
      return {ok:true};
    }
    const {target}=await chrome.storage.session.get('target');
    if (!target) return {error:'请先在工作台点「接收小窗问答」'};
    if (msg.op==='check' && local.test(sender.origin)) return {paired:target.tab===sender.tab.id && msg.key===target.key && target.origin===sender.origin};
    if (sender.origin!=='https://chat.deepseek.com') return {error:'来源无效'};
    if (msg.op==='target') return {name:target.name,token:target.token};
    if (target.token!==msg.token) return {error:'接收学科已变化，请重新选择'};
    if (!/^https:\/\/chat\.deepseek\.com\/(share|a\/chat\/s)\/[\w-]+\/?$/.test(msg.source)) return {error:'请打开已有对话'};
    return chrome.tabs.sendMessage(target.tab,{key:target.key,origin:target.origin,data:{op:'collect',source:msg.source,turns:msg.turns}},{frameId:0});
  })().then(reply).catch(()=>reply({error:msg.op==='draft'?'小窗连接中断，请关闭小窗后重试':'请重新配对工作台'}));
  return true;
});

