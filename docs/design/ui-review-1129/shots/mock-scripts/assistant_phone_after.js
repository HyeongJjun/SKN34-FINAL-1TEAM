mkCss(`.mk-page{height:calc(100dvh - 52px)!important}
.mk-planBar{position:sticky;top:0;z-index:5}
.mk-chat{padding-top:0}`);
const pb=document.querySelector('.mk-planBar');const pg=document.querySelector('.mk-page');if(pb&&pg){pg.prepend(pb)}
