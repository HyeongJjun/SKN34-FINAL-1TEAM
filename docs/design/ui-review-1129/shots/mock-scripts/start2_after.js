mkCss(`.mk-crumb{display:none!important}
.mkrooms{display:flex;flex-direction:column;gap:10px;border:0;padding:0;margin:0}
.mkrooms .lg{font-size:14px;font-weight:700;color:#1b1f24}
.mkrooms .cnt{display:grid;grid-template-columns:repeat(5,1fr);gap:4px;background:#f2f4f7;border-radius:14px;padding:4px}
.mkrooms .cnt span{display:grid;place-items:center;min-height:48px;border-radius:11px;font-weight:600;border:1.5px solid transparent}
.mkrooms .cnt span.on{background:#fff;border-color:#1a5fd0}
.mkrooms .help{font-size:13px;color:#5b6470}
.mkrooms .ex{display:flex;gap:8px}.mkrooms .ex span{display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:0 16px;border-radius:999px;background:#f2f4f7;font-weight:600}
.mkrooms .ex span.on{background:#e8f0fe;color:#1a5fd0}`);
const sp=document.querySelector('.mk-part fieldset');
if(sp){const d=document.createElement('div');d.className='mkrooms';d.innerHTML='<div class="lg">도배할 방 개수</div><div class="cnt"><span>1</span><span class="on">2</span><span>3</span><span>4</span><span>5</span></div><div class="help">거실 · 주방은 아래에서 따로 골라요. 어느 방인지는 실측 때 업체와 정해요.</div><div class="ex"><span class="on">✓ 거실</span><span>주방</span><span>복도 · 현관</span></div>';sp.replaceWith(d)}
document.querySelectorAll('.mkopen a').forEach(a=>{a.textContent='백과 칸에서 보기 ›'});
