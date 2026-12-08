mkCss(`.mk-item{min-height:84px!important;align-items:center}
.mkpj{font-size:12.5px;color:#5b6470;font-weight:500;margin-left:6px}
.mkempty{color:#98a1ad!important}`);
document.querySelectorAll('.mk-item').forEach(it=>{
  const t=it.querySelector('.mk-itemTitle');
  if(t){const s=document.createElement('span');s.className='mkpj';s.textContent='노원구 아파트 도배';t.appendChild(s)}
  const tx=it.querySelector('.mk-itemText');
  if(tx&&!tx.querySelector('.mk-itemPrev')){
    const ref=document.querySelector('.mk-itemPrev');
    const p=document.createElement('span');p.className=(ref?ref.className:'')+' mkempty';p.textContent='아직 대화 없음';tx.appendChild(p);
  }
});
