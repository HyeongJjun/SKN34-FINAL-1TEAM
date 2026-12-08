from PIL import Image, ImageDraw, ImageFont
fp="C:/Windows/Fonts/NotoSansKR-VF.ttf"
src=Image.open("s42_1406.png").convert("RGBA"); W,H=src.size
NH=H+20
im=Image.new("RGBA",(W,NH),(255,255,255,255)); im.paste(src,(0,0))
px=im.load()
for y in range(NH):
    for x in range(W):
        c=px[x,y]
        if c[0]>140 and c[1]<110 and c[2]<110: px[x,y]=(255,255,255,255)
# 둘째 줄 지우고 다시 쓰기
d=ImageDraw.Draw(im)
d.rectangle((100,252,W-1,NH-1),fill=(255,255,255,255))
best=None
for s in [x/2 for x in range(68,76)]:
    f=ImageFont.truetype(fp,s); f.set_variation_by_axes([400])
    b=f.getbbox("되도록 한다."); w=b[2]-b[0]
    if best is None or abs(w-181)<abs(best[1]-181): best=(s,w)
s=best[0]; print("size",best)
f=ImageFont.truetype(fp,s); f.set_variation_by_axes([400])
b=f.getbbox("되도록 한다.")
# 원래 왼쪽 112, 아래 293에 맞춤
d.text((112-b[0],293-b[3]),"되도록 한다.",font=f,fill=(0,0,0,255))
RED=(180,35,24,255)
d.rectangle((67,140,1802,311),outline=RED,width=6)
im.save("spec_new.png")
im.crop((40,120,700,NH)).save("spec_zoom.png")
