const dlg=[...document.querySelectorAll('dialog[open]')].pop();
dlg.querySelectorAll('.mk-totalRow button').forEach(b=>b.remove());
const fig=dlg.querySelector('.mk-fig');
if(fig){const p=document.createElement('p');p.style.cssText='margin:8px 0 0;font-size:13px;color:#5b6470';p.textContent='실측 요청 뒤라 조건이 잠겼어요';fig.appendChild(p)}
dlg.querySelectorAll('.mk-sub').forEach(s=>{for(const [k,v] of [['white-space','normal'],['overflow','visible'],['text-overflow','clip']])s.style.setProperty(k,v,'important')});
mkText([['25.7평형','84.9㎡(25.7평)'],['도배 413만 5,200원','도배 4,135,200원'],['자재 · 86평 ×','자재 · 벽면 86평 ×']],dlg);
dlg.querySelectorAll('td').forEach(t=>{if(t.textContent==='86평')t.textContent='벽면 86평'});
dlg.querySelectorAll('h3').forEach(h=>{
  const sm=h.querySelector('small');
  if(sm&&sm.textContent.includes('180만'))sm.textContent='자재 1,804,000원 · 인건비 1,800,000원 · 경비 531,200원';
  const b=h.querySelector(':scope > b');
  if(b){const I=(e,k,v)=>e.style.setProperty(k,v,'important');I(h,'display','flex');I(h,'flex-direction','row');I(h,'justify-content','space-between');I(h,'align-items','flex-start');I(h,'gap','12px');I(b,'text-align','right');I(b,'white-space','nowrap');I(b,'margin','0');I(b,'order','2');const sp=h.querySelector(':scope > span');if(sp){I(sp,'display','flex');I(sp,'flex-direction','column');I(sp,'min-width','0');I(sp,'flex','1')}}
});
