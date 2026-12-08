(()=>{document.querySelectorAll('[class]').forEach(e=>{for(const c of [...e.classList]){const m=c.match(/__([A-Za-z0-9]+)$/);if(m)e.classList.add('mk-'+m[1])}});
window.mkCss=t=>{const s=document.createElement('style');s.textContent=t;document.head.appendChild(s)};
window.mkText=(pairs,root=document.body)=>{const tw=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);let n;while(n=tw.nextNode()){for(const [a,b] of pairs)if(n.data.includes(a))n.data=n.data.split(a).join(b)}};
mkCss('nextjs-portal{display:none!important}');})();
