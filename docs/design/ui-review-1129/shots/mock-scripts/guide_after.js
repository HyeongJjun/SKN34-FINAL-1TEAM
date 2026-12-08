const h=[...document.querySelectorAll('h2')].find(x=>x.textContent.includes('찾아볼래요'));
if(h){const sec=h.closest('section')||h.parentElement;[...sec.querySelectorAll('*')].filter(e=>getComputedStyle(e).display==='grid').forEach(g=>{g.style.gridTemplateColumns='1fr'})}
window.scrollTo(0,520);
