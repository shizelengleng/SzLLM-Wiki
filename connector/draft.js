(()=>{
  const prompt=globalThis.studyExplainPrompt;
  const chatPage=()=>/^\/(?:a\/chat(?:\/s\/[\w-]+)?\/?)?$/.test(location.pathname);
  function find(){
    const fields=[...document.querySelectorAll('textarea,[contenteditable=true],[contenteditable=plaintext-only]')]
      .filter(el=>el.getBoundingClientRect().width>40 && el.getBoundingClientRect().height>8 && !el.disabled && !el.readOnly && !el.closest('[role=dialog],aside,[role=search]') && getComputedStyle(el).visibility!=='hidden');
    return fields.find(el=>el.id==='chat-input'||/deepseek|发送消息|输入消息/i.test(el.placeholder||'')) || fields.at(-1);
  }
  const read=el=>el.isContentEditable?el.innerText:el.value;
  function write(el,text){
    el.focus();
    if(el.isContentEditable)el.textContent=text;
    else Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(el,text);
    el.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertText',data:text}));
    if(el.isContentEditable){const range=document.createRange();range.selectNodeContents(el);range.collapse(false);getSelection().removeAllRanges();getSelection().addRange(range);}
  }
  function attach(el,png,paste=false){
    const bytes=Uint8Array.from(atob(png.split(',')[1]),c=>c.charCodeAt(0));
    const transfer=new DataTransfer();
    transfer.items.add(new File([bytes],'SzLLM-Wiki.png',{type:'image/png'}));
    const picker=[...document.querySelectorAll('input[type=file]')].filter(i=>!i.disabled && !i.files.length && !i.closest('[role=dialog]'))
      .find(i=>/image|\.png/i.test(i.accept) || !i.accept);
    if(picker && !paste){
      picker.files=transfer.files;
      picker.dispatchEvent(new Event('input',{bubbles:true}));
      picker.dispatchEvent(new Event('change',{bubbles:true}));
    } else {
      el.focus();
      el.dispatchEvent(new ClipboardEvent('paste',{clipboardData:transfer,bubbles:true,cancelable:true}));
    }
  }
  let used=false;
  chrome.runtime.onMessage.addListener((msg,sender,reply)=>{
    const el=find();
    if(msg.op==='ready')return reply({ok:!!el && chatPage(),login:location.pathname.startsWith('/sign_in'),reason:chatPage()?'未找到聊天输入框':'当前小窗没有进入聊天页面'});
    if(msg.op!=='fill')return;
    if(used)return reply({error:'已尝试填充，请在小窗检查草稿'});
    if(!el || !chatPage())return reply({retry:true});
    if(document.querySelector('.ds-message'))return reply({error:'小窗打开了已有对话。为避免贴错，请新建对话后重试。'});
    used=true;
    let explain=msg.explain;
    const toggle=document.createElement('button');
    toggle.style.cssText='position:fixed;right:8px;top:108px;z-index:2147483645;border:0;border-radius:12px;background:#345ed6;color:white;padding:8px 12px;cursor:pointer';
    document.body.append(toggle);
    function apply(){
      toggle.textContent=explain?'解释模式 · 关掉':'普通模式 · 开启解释';
      const field=find();if(!field)return;
      const text=read(field);
      if(explain && !text.startsWith(prompt))write(field,prompt+text);
      if(!explain && text.startsWith(prompt))write(field,text.slice(prompt.length));
    }
    toggle.onclick=()=>{explain=!explain;apply();};
    const count=()=>document.querySelectorAll('.ds-message').length;
    let previous=count(), pending=false, path=location.pathname;
    const timer=setInterval(()=>{
      if(path!==location.pathname){
        if(path.startsWith('/a/chat/s/') || !chatPage()){clearInterval(timer);toggle.remove();return;}
        path=location.pathname;
      }
      const n=count();if(n>previous)pending=true;
      previous=n;
      const field=find();
      if(pending && field && !read(field).trim()){
        pending=false;if(explain)write(field,prompt);
      }
    },700);
    const retry=document.createElement('button');
    retry.style.cssText=toggle.style.cssText+';top:150px;background:#205d56';
    retry.textContent='未见缩略图？重贴图片';
    const start=location.pathname;
    retry.onclick=e=>{
      if(!e.isTrusted || !find() || start!==location.pathname || count())return;
      attach(find(),msg.png,true);
    };
    const expire=setInterval(()=>{
      if(count() || start!==location.pathname){retry.remove();clearInterval(expire);}
    },500);
    setTimeout(()=>{retry.remove();clearInterval(expire);},60000);
    let edited=false;
    const track=e=>{if(e.isTrusted && e.target===find())edited=true;};
    document.addEventListener('input',track,true);
    try {
      const original=read(el);
      apply();attach(find()||el,msg.png);
      document.body.append(retry);
      setTimeout(()=>{
        document.removeEventListener('input',track,true);
        const current=find();
        if(!edited && current && explain && !count() && start===location.pathname && !read(current).trim())write(current,prompt+original);
        reply({message:'已尝试附图。请检查缩略图，缺图时点小窗内的「重贴图片」。'});
      },950);
      return true;
    }catch{
      document.removeEventListener('input',track,true);
      reply({error:'自动填充失败，请手动复制图片。'});
    }
  });
})();
