"""3차 → 4차 전후 비교 그림 (agent-3rd-vs-4th.png)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TOP = Path(__file__).resolve().parent.parent
B, R = "C:/Windows/Fonts/malgunbd.ttf", "C:/Windows/Fonts/malgun.ttf"
f_t, f_h, f_s, f_l = ImageFont.truetype(B, 46), ImageFont.truetype(B, 34), ImageFont.truetype(R, 26), ImageFont.truetype(B, 28)
rows = [("큰 그림", "상자 안 설명 글 빼고 이름만, 부가 칸 · 단일/복합 칩 뺌", "deck/28.png", "deck4/28.png"),
        ("입구 관문", "위치 장 추가(금색 테두리) · 개편 전후 줄과 실험 숫자 0.836 → 0.940 뺌", "deck/29.png", "deck4/30.png"),
        ("도배 에이전트", "작은 지도 · 개편 줄 · 출처 줄 빼고, 글자 크게, 칸마다 점 2개", "deck/32.png", "deck4/35.png"),
        ("마루 에이전트", "이름을 '마루 에이전트'로 통일, 실제 답은 앞 두 문장만, 반복은 화살표로", "deck/34.png", "deck4/37.png")]
W, H, gap, pad = 840, 473, 120, 60
img = Image.new("RGB", (pad * 2 + W * 2 + gap, 190 + (H + 174) * len(rows)), (250, 249, 246))
d = ImageDraw.Draw(img)
d.text((pad, 40), "에이전트 플로우 3차 → 4차 (25기 방식)", font=f_t, fill=(28, 28, 30))
d.text((pad, 110), "10장 → 12장(위치 장 3장 추가) · 개편 전후 줄 · 실험 숫자 · 출처 줄은 장에서 빼고 노트로 · 노트 5:30 → 4:55", font=f_s, fill=(98, 92, 83))
y = 190
for t, s, a, b in rows:
    d.text((pad, y), t, font=f_h, fill=(28, 28, 30))
    d.text((pad + d.textlength(t, font=f_h) + 24, y + 8), s, font=f_s, fill=(98, 92, 83))
    d.text((pad, y + 60), "3차", font=f_l, fill=(130, 114, 95))
    d.text((pad + W + gap, y + 60), "4차", font=f_l, fill=(97, 84, 66))
    y3 = y + 104
    img.paste(Image.open(TOP / a).convert("RGB").resize((W, H)), (pad, y3))
    d.rectangle([pad - 1, y3 - 1, pad + W, y3 + H], outline=(214, 209, 201), width=2)
    x2 = pad + W + gap
    img.paste(Image.open(TOP / b).convert("RGB").resize((W, H)), (x2, y3))
    d.rectangle([x2 - 3, y3 - 3, x2 + W + 2, y3 + H + 2], outline=(97, 84, 66), width=5)
    cy = y3 + H // 2
    d.line([pad + W + 25, cy, x2 - 30, cy], fill=(97, 84, 66), width=5)
    d.polygon([(x2 - 18, cy), (x2 - 40, cy - 14), (x2 - 40, cy + 14)], fill=(97, 84, 66))
    y = y3 + H + 70
img.save(TOP / "agent-3rd-vs-4th.png")
