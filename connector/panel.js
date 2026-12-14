(()=>{
  const host=document.createElement('div');
  host.style.cssText='position:fixed;right:8px;top:66px;z-index:2147483646';
  const ui=host.attachShadow({mode:'closed'});
  ui.innerHTML=`<style>button{border:0;border-radius:12px;background:#205d56;color:white;font:13px/1.6 system-ui;padding:7px 12px;cursor:pointer}section{margin-top:6px;background:white;border:1px solid #ddd;padding:12px;box-shadow:0 6px 24px #193e4722;border-radius:14px;max-width:230px}p{margin:0 0 10px;color:#234;font:14px/1.5 system-ui;overflow-wrap:anywhere}#toggle{display:block;margin-left:auto}#once{background:#345ed6}</style><button id="toggle">SzLLM-Wiki · 收录</button><section hidden><p></p><button id="once">收录当前对话</button> <button id="sync">开启同步</button></section>`;
  document.body.append(host);
  const $=s=>ui.querySelector(s), panel=$('section');
  let target,url;
  $('#toggle').onclick=async e=>{
    if (!e.isTrusted) return;
    panel.hidden=!panel.hidden;
    if(panel.hidden)return;
    url=location.href;target=null;
    $('#once').hidden=$('#sync').hidden=true;
    if(globalThis.studySync){$('p').textContent='正在同步，点击右下角停止。';return;}
    if(!/^\/(share|a\/chat\/s)\/[\w-]+\/?$/.test(location.pathname)){$('p').textContent='先发送问题，收到回复后再点收录。';return;}
    target=await chrome.runtime.sendMessage({op:'target'});
    $('p').textContent=target.error || '保存到 · '+target.name;
    $('#once').hidden=$('#sync').hidden=!target.token;
  };
  async function start(e,sync){
    if(!e.isTrusted || !target?.token)return;
    $('p').textContent=await globalThis.collectStudy(target.token,sync,url);
    if(globalThis.studySync)panel.hidden=true;
  }
  $('#once').onclick=e=>start(e,false);$('#sync').onclick=e=>start(e,true);
})();
