for(let i=0;i<30&&!document.querySelector('dialog[open] h3');i++)await new Promise(r=>setTimeout(r,300));
await new Promise(r=>setTimeout(r,500));
document.querySelectorAll('[class]').forEach(e=>{for(const c of [...e.classList]){const m=c.match(/__([A-Za-z0-9]+)$/);if(m)e.classList.add('mk-'+m[1])}});
