mkCss(`html,body{overflow:hidden!important;height:100%}
.mk-page{height:calc(100vh - var(--mj-sticky-top,140px))!important;min-height:0!important;overflow:hidden}
.mk-body{height:100%!important;min-height:0!important}
.mk-chat{display:flex!important;flex-direction:column;height:100%!important;min-height:0}
.mk-chat>.mk-msgs{flex:1;overflow-y:auto;min-height:0;padding-left:max(28px,calc((100% - 760px)/2))!important;padding-right:max(28px,calc((100% - 760px)/2))!important}
.mk-chat .mk-bubble{max-width:none!important;flex:1}
.mk-dock{padding-left:max(28px,calc((100% - 760px)/2))!important;padding-right:max(28px,calc((100% - 760px)/2))!important;position:static!important}
.mk-dock .mk-quick,.mk-dock form{padding-left:0!important;padding-right:0!important}
.mk-chips{display:none!important}
.mk-plan{top:0!important;height:100%!important}
.mk-plan .mk-tabs{display:none!important}
.mkbadge{display:inline-block;font-size:12px;font-weight:700;padding:1px 8px;border-radius:999px;background:#e8f0fe;color:#1a5fd0;margin:2px 0}`);
mkText([['정담도배 날짜 고르기','실측 날짜 고르기'],['실측 반나절 고르기','실측 날짜 고르기'],['반나절을 골라 주세요','날짜를 골라 주세요'],['집에 계실 반나절을 골라','실측 날짜를 골라']]);
document.querySelectorAll('.mk-bubble').forEach(b=>{b.innerHTML=b.innerHTML.replace(/\[(도배|목공)\]/g,'<span class="mkbadge">$1</span>')});
const ta=document.querySelector('textarea');if(ta)ta.placeholder='궁금한 걸 물어보세요';
const m=document.querySelector('.mk-chat>.mk-msgs');if(m)m.scrollTop=m.scrollHeight;
