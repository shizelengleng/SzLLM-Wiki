(()=>{const box=document.currentScript.previousElementSibling;
    for(const btn of box.parentElement.querySelectorAll('.term-peek')){
      btn.onclick=()=>{
        const link=btn.previousElementSibling;
        box.querySelector('#term-title').textContent=btn.dataset.name;
        box.querySelector('p').textContent=btn.dataset.summary;
        box.querySelector('.term-body').replaceChildren(document.getElementById(btn.dataset.sources).content.cloneNode(true));
        box.querySelectorAll('#term-title,.term-open').forEach(a=>a.href=link.href);
        box.querySelector('.term-open').textContent=link.hash?'阅读对应小节 →':'阅读完整词条 →';
        box.querySelector('.term-open').hidden=btn.classList.contains('term-self');
        box.showModal();
        box.scrollTop=0;
        box.onclose=()=>btn.focus({preventScroll:true});
        for(const a of box.querySelectorAll('#term-title,.term-open,.term-detail a'))a.onclick=event=>{
          if(event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
          box.close();
          history.replaceState({...history.state,termReturn:{
            href:location.href,index:[...document.querySelectorAll('.term-peek')].indexOf(btn),
            y:window.scrollY
          }},'');
        };
      };
    }
    window.addEventListener('pageshow',()=>{
      const dest=history.state?.termReturn;
      if(!dest||dest.href!==location.href)return;
      const {termReturn,...rest}=history.state;
      history.replaceState(rest,'');
      requestAnimationFrame(()=>{
        window.scrollTo({top:dest.y,behavior:'instant'});
        document.querySelectorAll('.term-peek')[dest.index]?.focus({preventScroll:true});
      });
    });
    box.onclick=e=>{if(e.target===box){const r=box.getBoundingClientRect();
      if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)box.close();}};
    })()
