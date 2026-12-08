mkCss(`.mklink{font-size:13px;font-weight:600;color:#1a5fd0;text-decoration:underline;white-space:nowrap}`);
document.querySelectorAll('.mk-card').forEach((c,i)=>{
  const s=c.querySelector('.mk-small');
  if(s)s.textContent=(i===0?'11.26':'11.25')+' 시작 · '+s.textContent.replace(/ · 마지막 소식.*/,'');
  const now=c.querySelector('.mk-nowT');
  const tt=c.querySelector('.mk-todoText');
  if(tt&&now&&now.textContent.includes('실측')){
    tt.textContent='실측 날짜를 고를 차례예요 · 도배';
    const lb=c.querySelector('.mk-todoBtn .mk-label');if(lb)lb.textContent='실측 날짜 고르기';
  }
  const rv=c.querySelector('.mk-row .mk-rowValue');if(rv)rv.innerHTML='<span class="mklink">연락처 보기</span>';
});
