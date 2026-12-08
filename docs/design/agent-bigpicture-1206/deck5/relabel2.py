from PIL import Image, ImageDraw, ImageFont
im=Image.open("s4_183.png").convert("RGBA")
px=im.load(); W,H=im.size
def bar(c): return c[3]>200 and c[0]>40 and max(c[:3])>150
segs=[];inb=False
for x in range(W):
    b=bar(px[x,390])
    if b and not inb: st=x; inb=True
    if not b and inb: segs.append((st,x-1)); inb=False
bars=[]
for a,b in segs:
    cx=(a+b)//2; y=390
    while y>0 and bar(px[cx,y-1]): y-=1
    bars.append((a,b,y))
dark=min((px[x,y] for x in range(66,W) for y in range(30,100) if px[x,y][3]==255), key=lambda c:sum(c[:3]))
print("text color",dark)
for a,b,t in bars:
    for y in range(max(0,t-32),t-1):
        for x in range(max(64,a-56),min(W,b+57)):
            inbar=any(aa-3<=x<=bb+3 and y>=tt-2 for aa,bb,tt in bars)
            if not inbar: px[x,y]=(0,0,0,0)
d=ImageDraw.Draw(im)
f=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",28)
for (a,b,t),v in zip(bars,["4.0","5.0","6.0","8.0","8.0","9.0"]):
    d.text(((a+b)/2,t-7),v,font=f,fill=dark,anchor="ms")
im.save("chart_new.png")
