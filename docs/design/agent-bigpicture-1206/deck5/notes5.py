import sys
from pptx import Presentation
F=sys.argv[1]
p=Presentation(F)
R={
13:[("실측은 담은 업체를 한 표에서 맞추고","실측은 요청한 업체를 한 표에서 맞추고")],
14:[("· 한 줄 문장 → 재재가 이어서","· 집 정보는 재재가 카드로 이어서 물음"),
    ("첫 화면에서는 하고 싶은 공사를 고르거나 한 줄로 쓰면 됩니다. 목공, 마루, 도배 가운데 여러 개를 고를 수 있고, 쓴 문장은 다음 단계로 그대로 이어집니다.",
     "첫 화면에서는 하고 싶은 공사만 고릅니다. 목공, 마루, 도배 가운데 여러 개를 고를 수 있고, 전용면적 같은 집 정보는 재재가 카드로 차례로 묻습니다.")],
17:[("· 재재에게 부탁하면 골라 두기만, 담기는 고객","· 정렬 · 필터: 가견적 낮은 순 · 평점 · 리뷰 · 답 빠른 순"),
    ("업체는 공정마다 세 곳까지 담습니다.","업체는 공정마다 세 곳까지 실측을 요청합니다."),
    ("재재에게 '싼 데 세 곳' 같은 부탁을 하면 카드에 골라 두기만 하고, 담고 보내는 건 고객이 누릅니다.",
     "처음에는 가견적 낮은 순으로 보이고, 평점 · 리뷰 · 답 빠른 순으로 바꾸거나 조건으로 걸러 볼 수 있습니다. 실측 요청은 고객이 누릅니다.")],
18:[("· 담은 업체 영업일을 한 표에","· 실측 요청한 업체 영업일을 한 표에"),
    ("실측 날짜는 담은 업체들의 영업일을","실측 날짜는 실측을 요청한 업체들의 영업일을")],
44:[("· 관문 의도 0.881 · macro-F1 0.889","· 관문 정확도 0.881 · macro-F1 0.889 (세부 라벨 67문장)"),
    ("· 검색 hit@5 0.636, 공종 맞음@5 0.911","· 검색 hit@5 0.636 (키워드 검색 99문항), 공종 맞음@5 0.911\n· 53쪽 0.970은 보낼 곳 5개 라벨, 55쪽 0.741은 의미 검색 90문항 세트 → 세트가 달라 숫자가 다름"),
    ("입구 관문의 의도 분류는 held-out에서 0.881,","입구 관문은 공종 · 복합까지 나눈 세부 라벨 held-out에서 0.881,")],
50:[("· LR(≥0.7) → 규칙 held-out 0.970 ≥ KcELECTRA 0.966","· LR(≥0.7) → 규칙 held-out 0.970 ≥ KcELECTRA 0.966 (보낼 곳 5개 라벨, 67문장)")],
57:[("같은 구조로 바닥, 욕실, 전기까지 공정을 넓히고","같은 구조로 욕실, 전기 같은 공정까지 넓히고")],
59:[("· 지금 2개 공정: 기본 · 검증 가능 · 순서 중요","· 지금 3개 공정: 기본 · 검증 가능 · 순서 중요")],
}
n=0
for i,pairs in R.items():
    tf=p.slides[i-1].notes_slide.notes_text_frame
    for old,new in pairs:
        hit=[pp for pp in tf.paragraphs if old in pp.text]
        assert len(hit)==1,(i,old,len(hit))
        pp=hit[0]; t=pp.text.replace(old,new)
        lines=t.split("\n")
        rs=pp.runs; rs[0].text=lines[0]
        for r in rs[1:]: r._r.getparent().remove(r._r)
        prev=pp
        import copy
        for extra in lines[1:]:
            el=copy.deepcopy(pp._p); prev._p.addnext(el)
            from pptx.text.text import _Paragraph
            np_=_Paragraph(el,pp._parent); np_.runs[0].text=extra; prev=np_
        n+=1
p.save(F); print("notes", n)
