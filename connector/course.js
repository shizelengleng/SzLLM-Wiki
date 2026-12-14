(()=>{
  function mount(){
  const script=document.querySelector('script[src="/capture.js"]'), deep=document.querySelector('#pins .deep');
  if (!script || !deep) return false;
  const version=document.createElement('small');
  version.textContent='SzLLM-Wiki Connector · '+chrome.runtime.getManifest().version;
  deep.before(version);
  const {key,course:name}=script.dataset;
  const button=document.createElement('button');
  button.style.cssText='width:100%;margin-top:8px';deep.after(button);
  const mode=document.createElement('button');
  mode.style.cssText='width:100%;margin-top:12px';deep.before(mode);
  const card=document.querySelector('#pins .preview'), guide=document.querySelector('#pins .guide');
  let explain=localStorage.getItem('study.explain')!=='off';
  function render(){
    mode.hidden=card.hidden || card.closest('.pin-card').hidden;
    mode.textContent=explain?'解释模式 · 已开启　切换普通':'普通模式　切换解释';
    if(mode.hidden)return;
    deep.textContent='带图打开 DeepSeek ↗';
    guide.textContent='打开后图片会交给 DeepSeek 上传，问题由你确认发送。';
  }
  mode.onclick=()=>{explain=!explain;localStorage.setItem('study.explain',explain?'on':'off');render();};
  new MutationObserver(render).observe(card.closest('.pin-card'),{attributes:true,subtree:true,attributeFilter:['hidden']});
  render();
  deep.addEventListener('click',async e=>{
    if(!e.isTrusted || mode.hidden)return;
    e.preventDefault();e.stopImmediatePropagation();
    const status=document.querySelector('#pins [role=status]');
    deep.disabled=true;status.textContent='正在打开答疑小窗…';
    try {
      const png=card.querySelector('canvas').toDataURL();
      const result=await chrome.runtime.sendMessage({op:'draft',png,explain});
      status.textContent=result.error || result.message;
    } catch {status.textContent='请刷新工作台后重试，或使用「复制图片」。';}
    finally {deep.disabled=false;}
  },true);
  async function check(){
    const result=await chrome.runtime.sendMessage({op:'check',key});
    button.textContent=result.paired?`✓ 小窗问答接收中 · ${name}`:`接收小窗问答 · ${name}`;
  }
  button.onclick=async e=>{
    if (!e.isTrusted) return;
    await chrome.runtime.sendMessage({op:'pair',key,name});await check();
  };
  check();window.addEventListener('focus',check);
  chrome.runtime.onMessage.addListener((msg,sender,reply)=>{
    if (msg.key!==key || location.origin!==msg.origin || msg.data?.op!=='collect') {reply({error:'请重新配对学科'});return;}
    fetch('/conversation',{method:'POST',headers:{'X-Study-Key':key,'Content-Type':'application/json'},body:JSON.stringify(msg.data)})
      .then(res=>res.json()).then(result=>{
        if(!result.error)window.dispatchEvent(new Event('study-collected'));
        reply(result);
      }).catch(()=>reply({error:'请刷新工作台并重新配对'}));
    return true;
  });
  return true;
  }
  if(!mount()){
    const observer=new MutationObserver(()=>{if(mount())observer.disconnect();});
    observer.observe(document.body,{subtree:true,childList:true});
    setTimeout(()=>observer.disconnect(),15000);
  }
})();
