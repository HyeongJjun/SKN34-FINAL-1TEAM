"""3100 실측 티키타카 캡처 → HTML (Edge로 PDF 출력)"""
import html, os
HERE = os.path.dirname(os.path.abspath(__file__))
C, V, N = "c", "v", "n"
# (누가, 시각, 제목, 설명, 이미지)
PARTS = [
 ("① 무탈하게 흘러가는 경우 · 우리집벽지", "요청 → 수락 → 채팅 → 실측 → 견적서 → 업체 확정", [
  (C, "14:28", "업체마다 반나절 하나씩 고르기", "업체가 등록한 영업일만 보여요. 우리집벽지 11.30(월) 오전 · 푸른숲도배 12.2(수) 오후 · 옛집도배 12.2(수) 오전. 이미 찬 칸은 '마감'.", "03b_visit_picked_top.png"),
  (C, "14:29", "3곳에 실측 요청 보냄", "보내자마자 업체마다 '업체 수락 기다림'. 고른 반나절은 업체가 답할 때까지 잡아 둬요. 업체별 채팅도 이때 열려요.", "05_requested_board.png"),
  (V, "14:30", "업체 작업함에 새 요청", "기한 가까운 순. 고객 이름 · 연락처 · 동 · 호는 안 보이고 구 · 면적만.", "10_v_inbox.png"),
  (V, "14:30", "고객이 고른 날 · 답 기한", "'11.28(토) 14:29까지 답해요 · 그때까지 이 반나절을 잡아 둬요' (요청 + 48시간). 못 받아요 / 다른 날 제안 / 수락.", "11b_v_request_full.png"),
  (V, "14:30", "수락 → 바로 채팅", "실측 확정. 업체가 먼저 도착 시각 · 주차를 물어요.", "13_v_chat.png"),
  (C, "14:33", "고객이 채팅으로 답", "동 · 호수 · 연락처는 고객이 채팅에서 직접 알려 줘요.", "45_c_chat.png"),
  (C, "14:33", "세 업체 소식이 알림으로", "확정 · 다른 날 제안 · 못 받아요가 종 알림으로 와요. 문자 · 메일은 없어요.", "41_c_notifications.png"),
  (V, "⏩ 실측 날", "실측 날 아침부터 '실측 견적서 올리기'", "시연을 위해 이 요청의 실측 날짜만 오늘로 당겼어요(DB). 실측 견적서 기한은 실측일 + 3일 18:00.", "81_v_visit_day.png"),
  (V, "14:47", "실측 견적서 보내기", "업체 양식 파일 + 말로 적으면 금액 · 부가세 · 기간 · 유효기간 칸이 채워져요. 합계는 계산 엔진이 만들어요.", "82_v_quote_form.png"),
  (C, "14:48", "견적서 도착 → 비교", "표준견적서와 견줘 보고 '우리집벽지로 확정'은 고객이 직접 눌러요.", "84_c_compare.png"),
  (C, "14:48", "업체 확정", "확정하면 다른 업체 실측은 닫히고, 업체가 공사 날짜를 올릴 차례(6 일정)로 넘어가요.", "86_c_chosen.png"),
  (V, "14:48", "업체: 확정 알림", "'고객이 확정했어요 · 공사 날짜를 올려 주세요'.", "87_v_chosen_noti.png"),
 ]),
 ("② 날짜가 바뀌는 경우 · 푸른숲도배", "확정 전: 업체가 다른 날 제안 → 고객이 고름 / 확정 뒤: 고객이 바꾸기 요청 → 업체 수락", [
  (V, "14:31", "고객이 고른 12.2(수) 오후가 안 돼요 → 다른 날 제안", "이유(다른 현장이 있어요) + 반나절 3개까지. 고객 희망 기간(11.27~12.16) 안에서만.", "21_v_propose_filled.png"),
  (C, "14:31", "재재가 먼저 알려 줘요", "'푸른숲도배가 다른 실측 날을 제안했어요' · 지금 할 일 '푸른숲도배 제안한 날 고르기'.", "40_c_board_after.png"),
  (C, "14:33", "제안한 날 고르기", "'11.28(토) 14:31까지 골라요' (제안 + 48시간). 12.3(목) 오후를 고르면…", "42_c_proposal_page.png"),
  (C, "14:33", "바로 확정", "업체가 낸 날을 고르면 업체가 다시 수락하지 않아도 확정돼요. 캘린더 파일도 받을 수 있어요.", "43_c_proposal_booked.png"),
  (C, "14:36", "확정 뒤 '일정 바꾸기 요청'", "채팅 위 버튼. 업체 가능 날 달력에서 12.5(토) 오전을 골라요.", "51_c_change_sheet.png"),
  (C, "14:36", "요청 카드 · 원래 날짜 유지", "'수락하기 전까지는 12.3(목) 오후 그대로예요'.", "52_c_change_sent.png"),
  (V, "14:36", "업체가 받은 바꾸기 요청", "'11.28(토) 14:36까지 답해요' (요청 + 48시간). 다른 날 제안 / 수락.", "53_v_change_card.png"),
  (V, "14:36", "⚠ '다른 날 제안'을 누르면", "제안 칸 없이 요청 화면만 나와요. 바꾸기 요청에 다른 날을 내는 화면이 아직 없어요(API는 있음). 그래서 채팅으로 말했어요.", "54_v_counter_form.png"),
  (C, "14:37", "채팅으로 온 업체 답", "'토요일 오전은 다른 현장이 있어서요. 같은 날 오후나 월요일 오전은 어떠세요?'", "55_c_sees_vendor_msg.png"),
  (C, "14:37", "요청 거두고 12.5(토) 오후로 다시", "앞 요청은 '요청 취소'로 거두고 새 바꾸기 요청.", "58_c_change2_sent.png"),
  (V, "14:38", "업체 수락", "12.3(목) 오후 → 12.5(토) 오후. 수락하고 도착 시각을 채팅으로.", "60_v_change2_accepted.png"),
  (C, "14:38", "고객: '실측 일정이 바뀌었어요'", "채팅 위 줄도 '실측 12.5(토) 오후'로 바뀌어요.", "61_c_change2_done.png"),
 ]),
 ("③ 못 받음 · 취소 · 닫힘", "옛집도배 못 받아요 / 정담도배 고객 취소 / 확정 뒤 푸른숲도배 닫힘", [
  (V, "14:32", "옛집도배: 못 받아요", "이유 고르기(일정이 꽉 찼어요 · 지역 밖이에요 · 그 밖). 고객은 다른 업체를 담을 수 있어요.", "30_v_decline_dialog.png"),
  (V, "14:32", "작업함 '끝남'으로", "못 받음 처리 · 고객에게 알림 '이번 요청을 받지 못해요 · 다른 업체를 담아 주세요'.", "31_v_declined.png"),
  (C, "14:42", "정담도배를 새로 담아 요청", "빈 칸(3곳까지)에 하나 더. 12.1(화) 오전.", "70_c_4th_pick.png"),
  (C, "14:43", "고객이 요청 취소", "이유: 일정이 바뀌었어요 · 다른 업체로 할래요 · 그 밖. 같은 업체에 한 번 더 요청할 수 있어요.", "72_c_cancel_dialog.png"),
  (V, "14:43", "업체: 취소 알림", "'고객이 실측 요청을 취소했어요'. 잡아 둔 반나절이 풀려요.", "74_v_cancel_noti.png"),
  (V, "14:48", "푸른숲도배: 다른 업체 확정으로 닫힘", "고객이 우리집벽지로 확정하자 '고객이 다른 업체로 정했어요'.", "88_v_closed_noti.png"),
 ]),
]
WHO = {C: ("고객", "cust"), V: ("업체", "vend")}

def card(s):
    who, t, title, desc, img = s
    w, cls = WHO[who]
    return f"""<div class="shot {cls}"><div class="cap"><span class="who">{w}</span><span class="t">{html.escape(t)}</span><b>{html.escape(title)}</b></div>
<div class="desc">{html.escape(desc)}</div><div class="img"><img src="{img}"></div></div>"""

out = []
for title, sub, steps in PARTS:
    for i in range(0, len(steps), 1):
        pair = steps[i:i + 1]
        head = f'<h2>{html.escape(title)}</h2><div class="sub">{html.escape(sub)}</div>' if i == 0 else f'<h2 class="cont">{html.escape(title)} · {i + 1}/{len(steps)} </h2>'
        out.append(f'<section class="page">{head}<div class="row">{"".join(card(s) for s in pair)}</div></section>')

page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>믿집 3100 실측 주고받기 화면 (2026-11-26)</title>
<style>
@page {{ size: A4 landscape; margin: 9mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Malgun Gothic", sans-serif; color: #1f2328; margin: 0; font-size: 10pt; }}
.page {{ break-after: page; height: 190mm; display: flex; flex-direction: column; }}
.page:last-child {{ break-after: auto; }}
h1 {{ font-size: 22pt; margin: 0 0 3mm; }}
h2 {{ font-size: 15pt; margin: 0 0 1mm; }} h2.cont {{ font-size: 12pt; color: #59636e; margin-bottom: 3mm; }}
.sub {{ color: #59636e; margin-bottom: 3mm; }}
.row {{ display: grid; grid-template-columns: 1fr; gap: 5mm; flex: 1; min-height: 0; }}
.shot {{ border: 1px solid #d0d7de; border-radius: 3mm; padding: 2.5mm; display: flex; flex-direction: column; min-height: 0; }}
.shot.cust {{ border-top: 2mm solid #2f7de1; }} .shot.vend {{ border-top: 2mm solid #e07b1a; }}
.cap {{ font-size: 13pt; display: flex; gap: 2mm; align-items: center; }}
.who {{ font-size: 8.5pt; font-weight: 700; padding: .3mm 2mm; border-radius: 3mm; }}
.cust .who {{ background: #e3effd; color: #0b4f9c; }} .vend .who {{ background: #fdebd9; color: #8a4300; }}
.t {{ font-size: 9pt; color: #59636e; font-weight: 700; }}
.desc {{ font-size: 10.5pt; color: #3b434b; margin: 1.2mm 0 2mm; min-height: 9mm; }}
.img {{ flex: 1; min-height: 0; display: flex; align-items: flex-start; justify-content: center; background: #f6f8fa; border-radius: 2mm; overflow: hidden; }}
.img img {{ max-width: 100%; max-height: 100%; object-fit: contain; border: 1px solid #e1e4e8; }}
table {{ border-collapse: collapse; width: 100%; font-size: 9.5pt; }} th, td {{ border: 1px solid #d0d7de; padding: 1.4mm 2mm; text-align: left; vertical-align: top; }} th {{ background: #f3f5f7; }}
.note {{ background: #f6f8fa; border-left: 1.2mm solid #8c959f; padding: 2mm 3mm; font-size: 9.5pt; margin-top: 3mm; }}
</style></head><body>
<section class="page">
<h1>믿집 3100에서 고객 · 업체가 실측 날짜를 주고받는 화면</h1>
<div class="sub">2026-11-26 14:28~14:48 · localhost:3100(로컬 스택 mitjip-flow, qa-1125-all)에서 새 고객 계정 하나 + 데모 업체 4곳으로 직접 눌러 찍음 · 실서버 아님</div>
<table>
<tr><th>업체</th><th>고객이 고른 날</th><th>업체 답</th><th>그 뒤</th><th>결과</th></tr>
<tr><td><b>우리집벽지</b></td><td>11.30(월) 오전</td><td>수락 (1분 뒤)</td><td>채팅 · 실측 · 견적서</td><td>업체 확정</td></tr>
<tr><td><b>푸른숲도배</b></td><td>12.2(수) 오후</td><td>다른 날 제안: 12.3(목) 오후 · 12.4(금) 오전</td><td>고객이 12.3 오후 고름 → 확정 뒤 고객이 바꾸기 요청 → 12.5(토) 오후로 바뀜</td><td>다른 업체 확정으로 닫힘</td></tr>
<tr><td><b>옛집도배</b></td><td>12.2(수) 오전</td><td>못 받아요(일정이 꽉 찼어요)</td><td>고객에게 알림, 담기 칸 빔</td><td>못 받음</td></tr>
<tr><td><b>정담도배</b></td><td>12.1(화) 오전</td><td>(답 전)</td><td>고객이 요청 취소(다른 업체로 할래요)</td><td>취소</td></tr>
</table>
<div class="note"><b>화면에 보인 기한</b> · 업체 수락: 요청 + 48시간(그 반나절 시작 전까지) → <b>11.28(토) 14:29까지 답해요</b> · 업체가 낸 다른 날 고르기: 제안 + 48시간 → <b>11.28(토) 14:31까지 골라요</b> · 바꾸기 요청 답: 요청 + 48시간 → <b>11.28(토) 14:36까지 답해요</b> · 실측 견적서: 실측일 + 3일 18:00 · 실측 전날 18:00 알림</div>
<div class="note"><b>찍다가 찾은 것</b><br>
1. 업체가 고객의 바꾸기 요청 카드에서 '다른 날 제안'을 누르면 제안 칸이 없는 요청 화면으로 가요. 바꾸기 요청에 다른 날을 내는 API(POST /vendor/visits/{{id}}/changes/{{id}}/propose)는 있는데 부르는 화면이 없어요.<br>
2. 고객 플랜 4 실측 칸은 업체가 다른 날을 제안해도 전체 달력을 보여 줘요. 제안한 두 날은 '제안한 날' 화면(지금 할 일 버튼)에서만 보여요.<br>
3. 일부 버튼 글자가 잘려요: 바꾸기 시트 '요청 …', 취소 창 '보내…'.<br>
4. 견적서 단계는 실측 날이 미래라 이 요청 하나만 DB에서 실측 날짜를 오늘로 당겼어요(⏩ 표시).</div>
<div class="note">파란 띠 = 고객 화면, 주황 띠 = 업체 화면. 시각은 실제로 누른 시각이에요.</div>
</section>
{''.join(out)}
</body></html>"""
open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(page)
print("ok")

