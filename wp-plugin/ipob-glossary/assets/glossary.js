/* Glossary hover/focus/tap card - no library, ~1.3 KB */
(function(){
  var open=null,src=null;
  function defs(id){var d=document.getElementById(id);return d?{t:d.dataset.title||'',x:d.textContent||''}:null;}
  function close(){if(open){open.remove();open=null;}src=null;}
  function show(a){
    close();src=a;
    var id=(a.getAttribute('aria-describedby')||'').trim(),d=defs(id);if(!d)return;
    var c=document.createElement('div');c.className='ipob-card';c.setAttribute('role','dialog');
    var s=document.createElement('strong');s.textContent=d.t;c.appendChild(s);
    c.appendChild(document.createTextNode(d.x));
    var more=document.createElement('a');more.href=a.href;more.textContent='Read more';c.appendChild(more);
    document.body.appendChild(c);
    var r=a.getBoundingClientRect();
    c.style.left=Math.max(8,Math.min(r.left+window.scrollX,window.innerWidth-c.offsetWidth-8))+'px';
    c.style.top=(r.bottom+window.scrollY+8)+'px';
    open=c;
  }
  document.addEventListener('mouseover',function(e){var a=e.target.closest&&e.target.closest('.ipob-term');if(a)show(a);});
  document.addEventListener('mouseout',function(e){if(open&&e.target.closest&&e.target.closest('.ipob-term')===src&&!e.relatedTarget)close();});
  document.addEventListener('focusin',function(e){var a=e.target.closest&&e.target.closest('.ipob-term');if(a)show(a);});
  document.addEventListener('focusout',function(e){if(open&&e.target===src)close();});
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('.ipob-term');
    if(a&&open&&src===a){var inside=open.contains(e.target);if(!inside){e.preventDefault();show(a);return;}}
    if(open&&!open.contains(e.target))close();
  },true);
  document.addEventListener('keydown',function(e){if(e.key==='Escape')close();});
  window.addEventListener('scroll',close,{passive:true});
})();
