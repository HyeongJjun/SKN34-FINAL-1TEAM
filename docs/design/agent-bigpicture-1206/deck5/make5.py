import copy, sys
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
from lxml import etree
A="{http://schemas.openxmlformats.org/drawingml/2006/main}"
SRC, DST = sys.argv[1], sys.argv[2]
p=Presentation(SRC); S=p.slides
log=[]
def shape(i,sid):
    for sh in S[i].shapes:
        if sh.shape_id==sid: return sh
    raise KeyError((i,sid))
def set_lines(sh, lines):
    """글 칸의 문단별 첫 run 서식을 살리고 글만 바꿈"""
    ps=sh.text_frame.paragraphs
    assert len(ps)==len(lines), (sh.shape_id, len(ps), lines)
    for para,t in zip(ps,lines):
        rs=para.runs
        rs[0].text=t
        for r in rs[1:]: r._r.getparent().remove(r._r)
    log.append(f"{sh.shape_id}: {lines}")
def replace_text(i,sid,old,new):
    sh=shape(i,sid); cur=[pp.text for pp in sh.text_frame.paragraphs]
    assert "\n".join(cur)==old, (i,sid,cur)
    set_lines(sh,new.split("\n"))
def pic_blob(sh, data):
    rid=sh._element.xpath(".//a:blip/@r:embed")[0]
    part=sh.part.related_part(rid); part._blob=data

# 1. 6~8쪽 집값 막대 숫자 (같은 그림 3장)
chart=open("chart_new.png","rb").read()
for i,sid in ((3,183),(4,216),(5,249)):
    pic_blob(shape(i,sid),chart)
log.append("chart 6~8쪽 교체")

# 2. 13쪽: 보라 체크 → 갈색 ✓를 글 앞에, 제목 강조 띠 → 글자색
tbl=shape(10,467).table
BROWN="44392C"
for c in list(tbl.rows[6].cells)[1:]:
    tb=c._tc.find(A+"txBody"); ps=tb.findall(A+"p")
    assert ps[0].findtext(f".//{A}t")=="✔", ps[0].findtext(f".//{A}t")
    tb.remove(ps[0])
    r=ps[1].find(A+"r"); chk=copy.deepcopy(r)
    chk.find(A+"t").text="✓ "
    rpr=chk.find(A+"rPr")
    for sf in rpr.findall(A+"solidFill"): rpr.remove(sf)
    sf=etree.SubElement(rpr,A+"solidFill"); etree.SubElement(sf,A+"srgbClr").set("val",BROWN)
    rpr.insert(0,sf)
    r.addprevious(chk)
log.append("13쪽 체크 3칸")
t=shape(10,461)
for h in t._element.iter(A+"highlight"):
    h.getparent().remove(h)
for r in t.text_frame.paragraphs[0].runs:
    if r.text.startswith("믿집은"): r.font.color.rgb=RGBColor.from_string("615442")
log.append("13쪽 제목 강조 띠 → 갈색 글자")

# 3. 45쪽 LH 시방서 빨간 상자
sh=shape(41,1406); data=open("spec_new.png","rb").read()
from PIL import Image; import io
w,h=Image.open(io.BytesIO(data)).size
pic_blob(sh,data)
nh=int(sh.width*h/w); sh.top=int(sh.top-(nh-sh.height)/2); sh.height=nh
log.append(f"45쪽 그림 {w}x{h}")

# 4. 목차
replace_text(1,134,"팀 회고, 추후 확장성, 수익 모델, 결론","추후 확장성, 수익 모델, 결론")
replace_text(1,138,"단계별 상세, 시스템 아키텍처, 출처","시스템 아키텍처, 출처")

# 5. 시연 장 글 (회의 결정 · dev 말에 맞춤)
replace_text(13,556,"공사를 고르고 한 줄로 쓰면 재재가 이어서 물음","공사만 고르면 재재가 이어서 물음")
replace_text(13,562,"한 줄로 써도 됨\n쓴 문장이 다음 단계로 이어짐","집 정보는 카드로\n전용면적 등은 재재 카드에 답해 입력")
replace_text(16,618,"공정마다 3곳까지 담기\n목공 · 마루 · 도배 따로","공정마다 3곳까지 실측 요청\n목공 · 마루 · 도배 따로")
replace_text(16,622,"재재에게 부탁\n‘싼 데 3곳’ → 카드에 골라 두기만","정렬 · 필터\n가견적 낮은 순 · 평점 · 리뷰 · 답 빠른 순")
replace_text(17,632,"담은 업체들의 영업일을 한 표에, 반나절을 누르면 요청","실측 요청한 업체들의 영업일을 한 표에, 반나절을 누르면 요청")
replace_text(17,636,"한 표에 모아 보기\n담은 업체 영업일 · 반나절 단위","한 표에 모아 보기\n고른 업체 영업일 · 반나절 단위")

# 6. 지표: 장마다 평가 세트 이름
replace_text(43,1443,"의도 분류 정확도 (held-out)","관문 정확도 (세부 라벨 67문장)")
replace_text(43,1448,"hit@5 (held-out)","hit@5 (키워드 검색, 99문항)")
replace_text(43,1475,"자료: docs/v3/verification/agents-final.md (2026.11.19, 무료 모드, 판정자 A / B)",
             "자료: docs/v3/verification/agents-final.md (2026.11.19, 무료 모드, 판정자 A / B) · 53 · 55쪽과 평가 세트가 다름")
replace_text(49,1704,"held-out 정확도\nLR(≥0.7) → 규칙 ≥ KcELECTRA 0.966","held-out 정확도 (보낼 곳 5개 라벨)\nLR(≥0.7) → 규칙 ≥ KcELECTRA 0.966")
replace_text(51,1763,"held-out 한 번 측정, 공정별로 모두 오름","질문 90개 중 held-out 30문항 한 번 측정, 공정별로 모두 오름")

# 7. 마루로 맞춤 (34쪽 공정 비교, 63쪽 1차 범위 칩)
replace_text(30,39,"바닥 검색 + 답변 카드","마루 검색 + 답변 카드")
replace_text(30,41,"바닥 + 공통 루프","마루 + 공통 루프")
replace_text(58,2094,"바닥","마루")

p.save(DST)
open("make5.log","w",encoding="utf-8").write("\n".join(log))
print("ok", len(log))
