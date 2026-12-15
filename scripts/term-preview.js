(()=>{const box=document.currentScript.previousElementSibling;
    for(const btn of box.parentElement.querySelectorAll('.term-peek')){
      btn.onclick=()=>{
        const link=btn.previousElementSibling;
        box.querySelector('#term-title').textContent=btn.dataset.name;
        box.querySelector('p').textContent=btn.dataset.summary;
        box.querySelector('footer').textContent=btn.dataset.source;
        box.querySelectorAll('a').forEach(a=>a.href=link.href);
        box.showModal();
      };
    }
    box.onclick=e=>{if(e.target===box){const r=box.getBoundingClientRect();
      if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)box.close();}};
    })()
