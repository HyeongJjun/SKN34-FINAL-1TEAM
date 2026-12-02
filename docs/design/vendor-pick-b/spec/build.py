"""화면설계서 · 유스케이스 명세서 만들기: img/rects.json(.claude/rec/snap_spec.py로 찍음) + 아래 내용 → 01 · 02 html.
  python build.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "img", "rects.json"), encoding="utf-8"))
CAP = 56
BASE = "full.html(웹 전체 흐름 · ?t=로 공종 조합) · 기준 upstream/dev · 2026-12-02 12/2 피드백 · 결정 반영판"

# (그림 키, 화면 ID, 제목, 경로, 액터, 유스케이스, 설명, 번호 설명)
SC = [
 ("H01", "01", "메인", "/", "손님", ["UC-01"],
  "공사 타일 먼저(멘토 11/30 '홈에서 여러 개 고르기') + 말 한 줄은 '또는 말로'. 기본 체크 없음",
  ["위 메뉴: 인테리어 시작 · 시장견적서 · 백과 ↗(새 탭) · 자주 묻는 질문", "질문 제목 '어떤 공사를 하세요?'", "공사 타일(누르면 진한 테두리 + ✓)", "준비 중 공사는 꺼짐", "또는 말로 · 시작하기(늘 켜짐)", "시장견적서 견본(고른 공사와 같은 모양)", "진행 3단계"]),
 ("H00", "02", "메인 · 고른 뒤", "/", "손님", ["UC-01"],
  "타일 n개를 고르면 버튼이 '시작하기 · n개'. 말을 쓰면 재재가 읽은 것을 바로 보여 줌",
  ["고른 타일", "말 한 줄(안 써도 됨)", "'재재가 읽었어요: 서대문구 · 아파트 · 살면서 공사'", "시작하기 · n개", "믿을 만한 점 3줄"]),
 ("H05", "03", "손님 채팅 틀 · 첫 질문", "/start(채팅 틀)", "손님 · 재재", ["UC-01", "UC-02"],
  "시작하면 가입 전에도 재재 대화 화면. 공사 확인 카드는 건너뜀(홈에서 고름). 진행은 오른쪽 재재 노트 한 곳",
  ["왼쪽 손님 칸 '가입하면 저장돼요'(내 공사 목록 대신)", "내 첫 말(고른 공사 + 문장)", "재재: 읽은 것 확인 + 첫 질문", "공사 이름 칸(흐린 글씨 '내 집 공사')", "재재 노트: 적은 답 · 단계 · 진행 막대", "지금 묻는 줄"]),
 ("H03", "04", "우리 집 · 넓이 · '!' 백과", "/start(채팅 틀)", "손님", ["UC-02"],
  "질문은 문장 · '!'를 누르면 질문 아래에 쉬운 말이 펼쳐짐(보기를 가리지 않음)",
  ["'!' 용어 단추", "쉬운 말(백과 용어 사전)", "'그림으로 보기 ›'", "공급 · 전용", "㎡ · 평(평은 표시만)", "노트 지금 묻는 줄"]),
 ("H07", "05", "공종 카드 · 탭 · 순서 자유", "/start(채팅 틀)", "손님", ["UC-02"],
  "고른 공사만 탭. 아무 공사부터 적어도 됨. 공종 질문을 카드 하나에 묶음",
  ["공종 탭(적은 공종은 ✓)", "'순서는 상관없어요'", "보기마다 한 줄 설명", "'!' 단추", "다음 · 다음 공종", "재재 노트"]),
 ("H08", "06", "백과 그림 칸", "/start(채팅 틀) · 오른쪽 칸", "손님", ["UC-02"],
  "'그림으로 보기'를 누르면 오른쪽 칸이 백과로 바뀜. '백과에서 더 보기'는 새 탭",
  ["질문 아래 쉬운 말", "용어 이름", "백과 그림 1장(dev 그림)", "'백과에서 더 보기 ↗'(새 탭 guide.html)", "← 재재 노트로"]),
 ("H04", "07", "시장견적서 · 가입 전", "/start(채팅 틀)", "손님", ["UC-03"],
  "채팅 카드로 나옴. 공종 합계 + 줄 2개는 보이고 나머지는 흐림. 가입해도 화면이 안 바뀜",
  ["합계(부가세 포함 · 계산 엔진)", "공종별 금액", "줄 2개 미리 보기", "나머지 줄 흐림 · 가입 안내", "'가입하고 업체 보기'", "재재 노트 다 적음"]),
 ("F01", "08", "가입 뒤 · 공사 순서", "/projects/{id}", "고객 · 재재", ["UC-03", "UC-04"],
  "같은 화면에서 흐림만 풀림. 왼쪽 손님 칸 → 내 공사, 오른쪽 노트 → 공사 플랜. 공사 순서 막대(마루는 안 겹치게)",
  ["공사 순서 막대(일 = 순서)", "공종 줄(금액)", "지금 할 일 띠", "내 공사(재재 대화)", "백과 ↗ · 자주 묻는 질문 · 알림", "위 단계 띠"]),
 ("S01", "09", "업체 고르기 · 정렬 · 필터", "/projects/{id} · 공종 카드", "고객", ["UC-05"],
  "처음엔 필터 없이 다 보임(가견적 낮은 순). 칩으로 줄 세우고 거름. 걸린 업체는 흐리게 맨 뒤(담은 곳은 그대로)",
  ["고를 때 볼 3가지(체크리스트)", "정렬 칩 4개", "필터 칩(켜짐)", "'4곳 중 3곳'", "필터에 걸린 업체(흐림)", "업체마다 ✓ 3가지"]),
 ("F02", "10", "업체 고르기 · 업체 정보", "/projects/{id} · 공종 카드", "고객 · 재재", ["UC-05", "UC-06"],
  "채팅 카드엔 이름 · 별점 · 가견적만. 배지 · 답 속도 · 설명 · 리뷰는 '자세히'를 누르면 오른쪽 칸",
  ["단계 칩 '공종 1/n'", "업체 카드(누르면 고름)", "'자세히 ›'", "오른쪽 업체 정보", "배지 · 답 속도", "탭: 소개 · 리뷰 · 시공 사례 · 자주 묻는 것", "다음 공종"]),
 ("F03", "11", "확인 · 한 번에 요청", "/projects/{id} · 공종 카드 마지막", "고객 · 재재", ["UC-07"],
  "공정별 고른 업체와 가견적 범위를 한 장에서 확인. 보내기는 사람이 한 번",
  ["공정 · 고른 업체 · 가견적 범위", "'n곳에 실측 요청 보내기'(사람)", "지금 할 일", "플랜 공정 줄 n/3"]),
 ("N01", "12", "업체 무응답 → 재재가 먼저", "/projects/{id}", "고객 · 재재 · 시스템", ["UC-08"],
  "답 기한이 지나면 재재가 먼저 말하고 다음 수를 단추로",
  ["재재 알림(기한 · 남은 곳)", "'바른목공으로 할게요' / 다른 업체에도 요청", "답 기다림 업체"]),
 ("F04", "13", "실측 날짜 · 업체 × 날짜 표", "/projects/{id} · 일정 카드", "고객 · 업체 · 재재", ["UC-09"],
  "12/2 피드백 레이아웃 A. 고른 시간은 파란 칸, 겹치는 날은 빨강, 월 · 화 회사는 칸 색. 하루에 몰기 제안 한 줄",
  ["업체 × 날짜 표", "고른 시간", "시간 겹침", "안 되는 요일(월 · 화)", "범례", "'n곳 날짜 수락'(사람)", "하루에 몰기 제안 · '지금대로 둘게요'"]),
 ("V00", "14", "업체 채팅 · 실측 확정 때 열림", "/projects/{id} · 업체 채팅", "고객 · 업체", ["UC-10"],
  "(공사, 업체) 대화 하나. 실측이 확정되면 열림. 재재 대화와 섞이지 않음",
  ["왼쪽 업체 채팅 목록", "머리: 업체 이름", "공종 · 실측 날짜 · 연락처 보내기", "밖 거래 주의", "시스템 카드(실측 확정)", "업체 글(데이터로만)"]),
 ("V01", "15", "업체 채팅 · 견적서 도착", "/projects/{id} · 업체 채팅", "고객 · 업체", ["UC-11"],
  "업체는 업체 화면에서 자기 양식 파일 + 칸 4개 + 포함 체크 4개를 올림",
  ["견적서 파일", "포함 체크(철거 · 폐기물 · 짐 옮기기 · 걸레받이)", "칸 4개(낼 금액 · 부가세 · 기간 · 유효기간)", "업체 글"]),
 ("Q01", "16", "견적서 확인 = 실측 완료", "/projects/{id}", "고객 · 재재", ["UC-11"],
  "도착한 견적서를 고객이 확인해야 실측 완료 · 비교 표에 들어감(멘토 12/1 G)",
  ["'확인했어요 · 비교에 넣기'", "도착한 견적서 표", "포함 체크", "지금 할 일 '견적서 확인'"]),
 ("F05", "17", "견적 비교 · 공종별 카드 · 확정", "/projects/{id} · 일정 카드", "고객 · 재재", ["UC-12"],
  "공종마다 따로 표(팀 그림 3). 업체 · 별점 · 가견적 · 실측 견적 · 차이 · 견적서 파일",
  ["공종 업체 카드", "공종 제목", "고른 줄", "포함 체크", "견적서 파일", "'n곳 확정'(사람)"]),
 ("F07", "18", "공사 날짜 · 순서 점검", "/projects/{id} · 일정 카드", "고객 · 업체 · 재재", ["UC-13"],
  "공정 순서대로 막대. 마루는 다른 공사와 같은 날 안 됨 → 다른 날 칩을 고름",
  ["날짜 눈금", "공정 막대", "겹치는 날", "업체가 된다고 한 다른 날", "마루 규칙", "'공사 날짜 n곳 수락'(사람)"]),
 ("C01", "19", "업체 일정 변경 카드", "/projects/{id}", "고객 · 업체 · 재재", ["UC-14"],
  "업체가 날짜를 바꾸자고 하면 재재 대화에 카드 · 다른 공정과 겹침 점검까지",
  ["지금 날짜", "바꾸자는 날 · 점검 · 업체가 적은 이유", "수락(사람) · 거절 · 업체에 묻기", "지금 할 일"]),
 ("F06", "20", "최종견적서로 끝 · 지난 카드 접힘", "/projects/{id}", "고객 · 업체", ["UC-15"],
  "업체가 최종견적서를 올리면 재재가 공정별로 모음. 날이 바뀐 지난 카드는 한 줄로 접힘",
  ["공정 · 업체 · 실측 견적 · 변경 · 최종(계산 엔진)", "접힌 지난 카드 '✓ 제목 · 펼치기'", "플랜: 공정 모두 끝", "위 단계 띠 '끝'"]),
]

UC = [
 ("UC-01", "공사 고르고 시작하기", "손님", "-", "원하는 공사를 고르고(말 한 줄은 선택) 채팅 틀로 들어감", "없음(비로그인)",
  ["메인에서 공사 타일을 고름(여러 개)", "원하면 '또는 말로'에 한 줄", "'시작하기 · n개'", "채팅 틀로 넘어가 재재가 읽은 것을 확인"],
  ["타일을 안 고르고 말만 쓰면 읽은 공사로 시작 · 못 읽으면 공사 고르기 카드", "빈칸으로 시작해도 오류 없음", "준비 중 공사는 못 고름"],
  "손님 정보(브라우저)", ["01", "02", "03"], "POST /guest/standard(기존) · 말 읽기는 화면 규칙(dev readLine)"),
 ("UC-02", "우리 집 정보 넣기", "손님", "재재", "공사 이름 · 넓이 · 공종 질문 · 시작 희망을 카드로 답함", "UC-01",
  ["공사 이름(비우면 '내 집 공사')", "넓이(공급 · 전용, ㎡로 저장)", "공종 카드: 탭으로 아무 공종부터", "'!' → 쉬운 말 → 그림으로 보기 → 백과 새 탭", "시작 희망"],
  ["재재 노트에서 답을 눌러 고침", "공종 입력 순서 자유는 12/4 멘토 확인"],
  "손님 정보(브라우저)", ["03", "04", "05", "06"], "백과 용어(frontend lib/guide) · POST /guest/standard"),
 ("UC-03", "시장견적서 보고 가입", "손님", "-", "합계와 줄 2개로 셈법을 보고 가입", "UC-02",
  ["채팅 카드로 시장견적서(계산 엔진)", "줄 2개 열림 · 나머지 흐림", "'가입하고 업체 보기' → 같은 화면에서 흐림만 풀림"],
  ["가입을 그만두면 브라우저에만 남음"],
  "공사 · 공정 생성", ["07", "08"], "POST /guest/standard · 가입 · 공사 만들기(기존)"),
 ("UC-04", "공사 순서 · 지금 할 일 보기", "고객", "재재", "공사 순서와 지금 할 일 하나를 봄", "로그인 · 공사",
  ["공사 순서 막대(공정 1개면 순서 이야기 생략)", "플랜 맨 위 '지금 할 일' 띠(단계마다 바뀜)"],
  ["LLM 실패면 '설명을 만들지 못했어요' + 계산 결과만"],
  "변경 없음", ["08"], "GET /projects/{id}/plan(지금 할 일 필드 추가 제안)"),
 ("UC-05", "업체 고르기 · 정렬 · 필터", "고객", "재재", "공정마다 3곳까지 직접 고름(추천만 고르는 게 아님)", "공사 있음",
  ["처음엔 필터 없이 가견적 낮은 순", "정렬 4 · 필터 3 칩", "카드를 눌러 담거나 \"싼 데 3곳\"처럼 조건을 말함", "재재는 조건대로 줄 세워 담기만(업체 추천은 안 함 · policy vendor_reco)"],
  ["필터에 걸린 업체는 흐리게 맨 뒤 · 담은 업체는 그대로", "4번째는 3곳 한도 안내", "말로 정렬 · 필터는 #293"],
  "공정별 담기", ["09", "10"], "GET /projects/{id}/vendors?sort= (estimate · rating · reviews · reply) · POST /projects/{id}/shortlist"),
 ("UC-06", "업체 정보 보기", "고객", "-", "배지 · 답 속도 · 리뷰를 오른쪽 칸에서 봄", "공종 카드",
  ["'자세히 ›' → 오른쪽 칸", "탭 바꿔 보기", "← 플랜으로"], ["업체 글은 데이터로만(재재 지시문에 안 넣음)"],
  "변경 없음", ["10"], "GET /projects/{id}/vendors/{vendor_id}"),
 ("UC-07", "실측 요청 한 번에 보내기", "고객", "업체 · 재재", "고른 업체 모두에 한 번에", "1곳 이상 담음",
  ["확인 칸에서 공정별 업체 · 가견적 범위", "'n곳에 실측 요청 보내기'(사람)", "업체 채팅 목록 '답 기다림' · 답 기한 안내"],
  ["일부 실패(409)면 그 줄만 표시", "\"보내 줘\"라고 해도 재재는 버튼까지만"],
  "업체마다 실측 요청 · 답 기한 job", ["11"], "POST /projects/{id}/visits/batch(새로)"),
 ("UC-08", "업체 무응답 → 다음 수", "시스템", "재재 · 고객", "기한이 지나면 재재가 먼저 알리고 다음 수를 제안", "요청 보냄",
  ["worker가 기한 지난 요청을 닫음", "재재 대화에 알림 카드", "고객이 다른 업체 요청 / 그대로 진행"],
  ["재재는 요청을 보내지 않음(단추는 사람이 누름)"],
  "요청 닫힘 · 알림", ["12"], "worker.sweep_jobs(기존) · notify.add(기존) · 재재 먼저 말하기 이벤트(새로)"),
 ("UC-09", "실측 날짜 한 번에 맞추기", "고객", "업체 · 재재", "업체 × 날짜 표에서 하나씩 골라 한 번에 수락", "업체 답 1곳 이상",
  ["\"월화 회사 · 겹치지 않게\" → 재재가 칸을 골라 둠", "계산 엔진이 겹침 · 휴일 · 희망일 점검", "하루에 몰기 제안 한 줄", "'n곳 날짜 수락'(사람)"],
  ["겹치면 수락 꺼짐", "희망일 뒤만 되는 업체는 빼기", "수락 사이 업체가 바꾸면 그 줄만 409"],
  "실측 날짜 확정", ["13"], "POST /projects/{id}/visits/pick-batch(새로) · calc 날짜 점검 · 하루에 몰기 calc(새로)"),
 ("UC-10", "업체 채팅", "고객", "업체", "실측 확정 때 열린 업체 채팅에서 직접 이야기", "실측 확정",
  ["왼쪽 목록에서 업체", "주차 · 호수 이야기", "연락처는 동의할 때만"], ["재재는 업체 채팅에 끼지 않음", "추가 금액 · 하자는 업체와 직접"],
  "채팅 메시지", ["14"], "GET /threads · POST /threads/{id}/messages(기존)"),
 ("UC-11", "견적서 받고 확인 = 실측 완료", "고객", "업체 · 재재", "견적서를 확인해야 비교에 들어감", "실측 끝",
  ["업체가 파일 + 칸 4개 + 포함 체크 4개", "재재 '견적서 확인' 카드", "'확인했어요 · 비교에 넣기'(사람)"],
  ["확인 전에는 비교 표에 안 들어감", "업체에 물어보기는 업체 채팅으로"],
  "견적서 버전 · 확인 시각", ["15", "16"], "POST /projects/{id}/quotes/{quote_id}/ack(새로) · 포함 체크 칸(새로)"),
 ("UC-12", "견적 비교 · 공정별 확정", "고객", "재재", "공종별 카드로 비교하고 공정마다 한 곳 확정", "견적서 확인",
  ["공종마다 따로 표", "\"제일 싼 데로\" → 재재가 골라 둠 · 합계는 계산 엔진", "'n곳 확정'(사람) → 나머지는 읽기만"],
  ["포함 체크가 다르면 차이 설명"], "공정별 deal", ["17"], "POST /projects/{id}/quotes/{visit_id}/confirm(기존)"),
 ("UC-13", "공사 날짜 · 순서 점검", "고객", "업체 · 재재", "공정 순서대로 날짜를 맞춤 · 마루는 혼자", "확정",
  ["제안 날짜를 막대로", "마루가 다른 공사와 같은 날이면 ✕", "\"순서 맞게\" → 재재가 다른 날 칩", "'공사 날짜 수락'(사람)"],
  ["순서가 바뀌면 막지 않고 알림(정할 것)"], "확정 공정표", ["18"], "calc 순서 · 겹침 점검(새로) · schedule accept(기존)"),
 ("UC-14", "업체 일정 변경 답하기", "고객", "업체 · 재재", "업체가 바꾸자는 날을 점검과 함께 보고 답함", "공사 일정 확정",
  ["업체가 업체 화면에서 요청", "재재 대화 변경 카드(점검 · 업체가 적은 이유)", "수락 · 거절(사람)"], ["업체 이유 글은 데이터로만"],
  "공정표 버전", ["19"], "schedule date-requests(기존) · 점검 calc"),
 ("UC-15", "최종견적서 받기 · 지난 카드 접기", "고객", "업체 · 재재", "공정별 최종 금액을 모아 봄", "공사 끝",
  ["업체가 최종견적서 파일 + 칸", "재재가 공정별 실측 · 변경 · 최종 · 합계(계산 엔진)", "다시 들어오면 지난 카드는 한 줄로 접힘"],
  ["추가 금액 다툼은 업체와 직접"], "최종견적서 버전", ["20"], "최종견적서 API(새로) · 채팅 복원(대화 목록 접기)"),
]
SID = {s[0]: s[1] for s in SC}

# dev에 없는 기능 설계: (기능, 화면, API · 저장, 규칙, 테스트)
NEW = [
 ("업체 정렬 · 필터", "SC-09", "GET /projects/{id}/vendors?sort=estimate|rating|reviews|reply · 응답에 실측비 · 답 시간 · 리뷰 수", "정렬은 visit.service 한 곳 · 필터는 화면(구당 4곳 안팎) · 담은 업체는 필터에 안 걸림", "정렬 4종 순서 · 같은 값 순서 고정 · 남의 공사 404"),
 ("말로 정렬 · 필터(#293)", "SC-09", "agent/v3/vendor_view.py 규칙 → Choice(action=vendors, slot, value) · DB 안 씀", "Route · LR 라벨 안 늘림 · 무료 모드에서도 동작", "문장별 규칙 테스트 · 기존 관문 결과 그대로"),
 ("고를 때 체크리스트", "SC-09", "업체 카드 응답에 fast · reviews · free(실측비 없음) 불린", "기준 값은 데이터(공정별로 바꿀 수 있게)", "카드 ✓ 표시 = 필터 결과"),
 ("실측 요청 묶음", "SC-11", "POST /projects/{id}/visits/batch {items:[{trade, vendor_id}]} → 줄마다 결과", "한 트랜잭션 아님: 줄마다 처리 · 실패 줄만 409 코드 · 같은 요청 두 번은 DB 고유성", "동시 두 번 → 500 없음 · 일부 409 · 권한 403/404"),
 ("무응답 → 재재 먼저", "SC-12", "jobs 만기 → visit 닫힘(기존) → 재재 먼저 말하기 이벤트 · notify(dedup_key)", "재재는 알림만 · 다른 업체 요청은 사람이 누름", "만기 처리 한 번만 · 알림 중복 없음"),
 ("실측 날짜 묶음 수락", "SC-13", "POST /projects/{id}/visits/pick-batch {items:[{visit_id, slot_id}]}", "calc.slots 점검 통과한 것만 · 업체가 바꾼 줄은 409", "겹침 · 휴일 · 희망일 · 동시 수락 409"),
 ("하루에 몰기 제안", "SC-13", "calc.slots: 같은 날 모일 수 있는 조합 찾기(순수 함수, 오늘 날짜 인자)", "제안만 · 수락은 사람", "조합 없음 · 1곳 · 여러 날 경우"),
 ("견적서 확인 · 포함 체크", "SC-15 · 16", "quote 버전에 included{demolition, waste, moving, baseboard} · POST …/quotes/{id}/ack(ack_at)", "확인해야 비교 표 · 실측 완료 = ack", "확인 전 비교 제외 · 두 번 확인 409 · 남의 것 404"),
 ("지금 할 일 띠", "SC-08~20", "GET /projects/{id}/plan 에 next_action{title, sub}(상태에서 계산)", "service 한 곳에서 상태 → 할 일", "단계마다 문구 · 공정 1개 · 건너뛴 공정"),
 ("공사 순서 · 마루 겹침 점검", "SC-18", "calc: order_check(trades, dates) → 겹침 · 순서 결과", "마루는 다른 공정과 같은 날 안 됨 · 순서가 바뀌면 막지 않고 알림", "공종 7가지 조합 · 경계 날짜"),
 ("일정 변경 카드", "SC-19", "기존 date-requests + calc 점검 결과를 카드에", "수락은 사람 · 공정표 버전 확인 409", "버전 충돌 · 겹침 점검"),
 ("최종견적서", "SC-20", "POST …/final-quotes(파일 + 낼 금액 · 부가세 방식 · 끝난 날) · 합계는 calc", "확정된 버전은 안 바꿈", "합계 · 부가세 · 권한"),
 ("지난 카드 접기(채팅 복원)", "SC-20", "대화 목록 응답에 카드 상태(done) · 화면이 한 줄로 접음", "지난 카드는 잠김 · 안 끝난 카드만 살아 있음", "새로고침 뒤 같은 모습"),
 ("손님 채팅 틀", "SC-03~07", "가입 전 상태는 브라우저 · 가입 때 POST /projects로 옮김(기존)", "손님일 때 왼쪽은 '가입하면 저장' 칸", "가입 뒤 같은 노트 값"),
]
COMBOS = [("목공", "2", "1", "12/14 ~ 16", "1,380,000원"), ("마루", "2", "2", "12/14 ~ 15", "4,090,000원"), ("도배", "3", "2", "12/15 ~ 16(변경 뒤)", "2,840,000원"),
          ("목공 · 마루", "4", "3", "12/14 ~ 18", "5,430,000원"), ("목공 · 도배", "5", "3", "12/14 ~ 19(변경 뒤)", "4,220,000원"),
          ("마루 · 도배", "5", "4", "12/14 ~ 18(변경 뒤)", "6,930,000원"), ("목공 · 마루 · 도배", "7", "5", "12/14 ~ 23(변경 뒤)", "8,270,000원")]

CSS = """*{box-sizing:border-box}body{margin:0;font-family:"Pretendard Variable","Pretendard","Malgun Gothic",sans-serif;color:#1b222c;background:#f1f3f6;font-size:14px;line-height:1.55}
.page{max-width:1280px;margin:0 auto;padding:28px 24px 60px}h1{font-size:26px;margin:0}.sub{color:#616c7b;margin:4px 0 18px;font-size:13px}
h2{font-size:19px;margin:34px 0 10px;padding-bottom:6px;border-bottom:2px solid #1b222c}
.box{background:#fff;border:1px solid #e3e6eb;border-radius:14px;padding:16px 18px;margin-bottom:12px}
.toc a{color:#1b66d8;text-decoration:none;margin-right:12px;font-size:13px}
.frame{background:#fff;border:1px solid #e3e6eb;border-radius:16px;padding:16px;margin:16px 0;display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:18px;break-inside:avoid}
.fh{grid-column:1/-1;display:flex;align-items:baseline;gap:10px}.fh b{font-size:17px}.fh code{color:#616c7b;font-size:12.5px}
.shot{position:relative;border:1px solid #e3e6eb;border-radius:10px;overflow:hidden}.shot img{display:block;width:100%}
.mk{position:absolute;width:22px;height:22px;border-radius:50%;background:#db212d;color:#fff;font-size:12px;font-weight:800;display:grid;place-items:center;box-shadow:0 0 0 2px #fff;transform:translate(-40%,-40%)}
.mbox{position:absolute;border:1.5px solid rgba(219,33,45,.8);border-radius:6px}
dl.at{display:grid;grid-template-columns:76px 1fr;gap:4px 10px;margin:0 0 10px;font-size:13px}dl.at dt{color:#7f8a99}dl.at dd{margin:0}
ol.ds{margin:0;padding-left:0;list-style:none;font-size:13px}ol.ds li{display:flex;gap:8px;padding:5px 0;border-top:1px solid #f1f3f6}
ol.ds li i{flex:none;width:20px;height:20px;border-radius:50%;background:#db212d;color:#fff;font-style:normal;font-size:11px;font-weight:800;display:grid;place-items:center;margin-top:1px}
.uc{display:inline-block;font-size:11.5px;font-weight:700;background:#ebf2fe;color:#1856b4;border-radius:6px;padding:1px 7px;margin-right:4px}
table.t{width:100%;border-collapse:collapse;background:#fff;font-size:13px}table.t th,table.t td{border:1px solid #e3e6eb;padding:6px 8px;text-align:left;vertical-align:top}table.t th{background:#f8f9fb}
.c{text-align:center!important;color:#1b66d8;font-weight:800}
.spec{background:#fff;border:1px solid #e3e6eb;border-radius:16px;padding:16px 18px;margin:14px 0;break-inside:avoid}
.spec h3{margin:0 0 10px;font-size:17px}.spec dl{display:grid;grid-template-columns:96px 1fr;gap:6px 12px;margin:0}.spec dt{color:#7f8a99}.spec dd{margin:0}.spec ol,.spec ul{margin:0;padding-left:18px}
.act{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}.act div{background:#fff;border:1px solid #e3e6eb;border-radius:12px;padding:10px 12px;font-size:13px}.act b{display:block;font-size:14.5px}
.flow{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:13px}.flow span{background:#fff;border:1px solid #cfe1fe;color:#1856b4;border-radius:8px;padding:4px 9px;font-weight:700}.flow i{color:#acb3be;font-style:normal}
.grp{display:grid;grid-template-columns:repeat(3,1fr);gap:8px 16px}.grp div b{display:block;font-size:12.5px;color:#616c7b}.grp a{display:block;margin:2px 0}
@media print{body{background:#fff}.frame,.spec{break-inside:avoid}}"""


def shot(key):
    r = R[key]
    vis_h = r["h"] - CAP
    marks = ""
    for i, rc in enumerate(r["rects"], 1):
        if not rc:
            continue
        x, y, w, h = rc
        if y > vis_h or y + h < 0:
            continue
        y = max(y, 0)
        L, T = x / r["w"] * 100, y / vis_h * 100
        marks += f'<span class="mbox" style="left:{L:.2f}%;top:{T:.2f}%;width:{w/r["w"]*100:.2f}%;height:{min(h,vis_h-y)/vis_h*100:.2f}%"></span><span class="mk" style="left:{L:.2f}%;top:{T:.2f}%">{i}</span>'
    return f'<div class="shot" style="aspect-ratio:{r["w"]}/{vis_h}"><img src="img/{key}.png" alt="SC-{SID[key]}" style="height:{r["h"]/vis_h*100:.2f}%;width:100%;object-fit:cover;object-position:top">{marks}</div>'


GROUPS = [("메인 · 시작(손님)", ["01", "02", "03", "04", "05", "06", "07"]), ("가입 뒤 · 업체 고르기", ["08", "09", "10", "11", "12"]),
          ("실측 · 업체 채팅", ["13", "14", "15", "16"]), ("확정 · 공사 · 끝", ["17", "18", "19", "20"])]


def doc1():
    byid = {s[1]: s for s in SC}
    toc = "".join(f'<div><b>{g}</b>' + "".join(f'<a href="#SC-{i}">SC-{i} {byid[i][2]}</a>' for i in ids) + "</div>" for g, ids in GROUPS)
    frames = ""
    for key, sid, title, route, actor, ucs, desc, items in SC:
        frames += f'''<section class="frame" id="SC-{sid}"><div class="fh"><b>SC-{sid} · {title}</b><code>{route}</code></div>
{shot(key)}<div><dl class="at"><dt>화면 ID</dt><dd>SC-{sid}</dd><dt>경로</dt><dd>{route}</dd><dt>액터</dt><dd>{actor}</dd><dt>크기</dt><dd>1440 × 900</dd><dt>유스케이스</dt><dd>{''.join(f'<a class="uc" href="02_유스케이스_명세서.html#{u}">{u}</a>' for u in ucs)}</dd><dt>설명</dt><dd>{desc}</dd></dl>
<ol class="ds">{''.join(f'<li><i>{i}</i><span>{t}</span></li>' for i, t in enumerate(items, 1))}</ol></div></section>'''
    combos = "<tr><th>고른 공사</th><th>실측 요청</th><th>실측</th><th>공사 기간</th><th>최종 합계(부가세 포함)</th></tr>" + "".join(f"<tr><td><b>{a}</b></td><td>{b}곳</td><td>{c}곳</td><td>{d}</td><td>{e}</td></tr>" for a, b, c, d, e in COMBOS)
    return f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>화면설계서 — 재재 처음부터 최종견적서까지</title><style>{CSS}</style></head><body><div class="page">
<h1>화면설계서 — 재재 · 처음부터 최종견적서까지</h1><div class="sub">SKN34 1팀 · 믿집 · {BASE}</div>
<div class="box"><b>범위</b> · 메인(공사 타일) → 손님 채팅 틀(재재 노트 · 카드 질문 · 백과) → 시장견적서 · 가입(같은 화면) → 업체 고르기(정렬 · 필터 · 체크리스트) → 실측(업체 × 날짜 표) → 업체 채팅 · 견적서 확인 → 견적 비교 · 확정 → 공사 날짜 · 일정 변경 → 최종견적서. 화면 20개(웹).<br>
<b>읽는 법</b> · 빨간 번호 = 화면 안 요소, 오른쪽 설명 번호와 같음 · 그림은 시안(full.html)을 띄워 찍은 것, 실제 앱 아님 · 업체는 서대문구 4곳씩(#280), 금액은 25평 · 공급 84.9㎡ 예시 · 공종 조합은 <code>full.html?t=mokgong,dobae</code>처럼 바꿔 봄<br>
<b>공통 규칙</b> · 카드 하나 = 일 하나 · 진행은 오른쪽 한 곳(노트 → 플랜 · 지금 할 일) · 금액 · 날짜 · 점검은 계산 엔진 값 · 재재는 고르기 · 초안 · 점검까지, 보내기 · 수락 · 확정은 사람 · 재재는 업체를 추천하지 않고 말한 조건대로 줄 세움 · 남의 공사 404 · 역할 다르면 403</div>
<div class="box"><b>화면 흐름</b><div class="flow" style="margin-top:6px"><span>01 · 02 메인</span><i>→</i><span>03 채팅 틀 · 공사 이름</span><i>→</i><span>04 넓이</span><i>→</i><span>05 · 06 공종 카드 · 백과</span><i>→</i><span>07 시장견적서 · 가입</span><i>→</i><span>08 공사 순서</span><i>→</i><span>09 · 10 업체 고르기</span><i>→</i><span>11 한 번에 요청</span><i>→</i><span>12 무응답</span><i>→</i><span>13 실측 날짜</span><i>→</i><span>14 · 15 업체 채팅</span><i>→</i><span>16 견적서 확인</span><i>→</i><span>17 비교 · 확정</span><i>→</i><span>18 공사 날짜</span><i>→</i><span>19 일정 변경</span><i>→</i><span>20 최종견적서</span></div></div>
<div class="box toc grp">{toc}</div>
{frames}
<h2 id="combos">공종 조합 7가지 · 같은 흐름에서 달라지는 것</h2>
<div class="box">full.html을 <code>?t=</code>로 7가지 모두 처음부터 끝까지 돌려 확인(.claude/rec/test_trades.py): 오류 없음 · 끝까지 감 · 고르지 않은 공종 이름이 화면에 안 나옴. 공정이 1개면 순서 이야기 생략, 마루가 없으면 마루 규칙 줄 없음, 도배가 없으면 일정 변경 카드 없음.</div>
<table class="t">{combos}</table>
</div></body></html>'''


def doc2():
    acts = [("손님", "가입 전 방문자. 메인 · 채팅 틀에서 집 정보 · 시장견적서까지", "UC-01~03"), ("고객", "가입한 집주인. 고르기 · 보내기 · 수락 · 확정 · 확인을 직접 누름", "UC-04~15"),
            ("재재(AI)", "안내 · 설명 · 조건대로 줄 세우기 · 점검 · 먼저 알리기. 저장 · 확정 권한 없음", "UC-02 · 04 · 05 · 07~09 · 11~15"), ("업체", "가능한 날 · 견적서(포함 체크) · 공사 날짜 · 일정 변경 · 최종견적서 · 채팅", "UC-07~15"),
            ("시스템(기한)", "답 기한 · 무응답이면 자리 빔(worker sweep_jobs)", "UC-07 · 08")]
    screens = [s[1] for s in SC]
    trace = "<tr><th>유스케이스</th>" + "".join(f"<th>{s}</th>" for s in screens) + "</tr>"
    for u in UC:
        trace += f"<tr><td><b>{u[0]}</b> {u[1]}</td>" + "".join(f'<td class="c">{"●" if s in u[9] else ""}</td>' for s in screens) + "</tr>"
    specs = ""
    for uid, name, main, sub, goal, pre, flow, alt, post, scr, api in UC:
        specs += f'''<section class="spec" id="{uid}"><h3>{uid} {name}</h3><dl><dt>주 액터</dt><dd>{main}</dd><dt>보조 액터</dt><dd>{sub}</dd><dt>목적</dt><dd>{goal}</dd><dt>선행 조건</dt><dd>{pre}</dd>
<dt>기본 흐름</dt><dd><ol>{''.join(f'<li>{x}</li>' for x in flow)}</ol></dd><dt>대안 · 예외</dt><dd><ul>{''.join(f'<li>{x}</li>' for x in alt)}</ul></dd><dt>사후 조건</dt><dd>{post}</dd>
<dt>관련 화면</dt><dd>{' '.join(f'<a class="uc" href="01_화면설계서.html#SC-{s}">SC-{s}</a>' for s in scr)}</dd><dt>API</dt><dd><code>{api}</code></dd></dl></section>'''
    new = "<tr><th>기능</th><th>화면</th><th>API · 저장(제안)</th><th>규칙</th><th>테스트</th></tr>" + "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td><code>{c}</code></td><td>{d}</td><td>{e}</td></tr>" for a, b, c, d, e in NEW)
    return f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>유스케이스 명세서 — 재재 처음부터 최종견적서까지</title><style>{CSS}</style></head><body><div class="page">
<h1>유스케이스 명세서 — 재재 · 처음부터 최종견적서까지</h1><div class="sub">SKN34 1팀 · 믿집 · {BASE}</div>
<h2>액터</h2><div class="act">{''.join(f'<div><b>{a}</b>{d}<br><span class="uc" style="margin-top:4px">{u}</span></div>' for a, d, u in acts)}</div>
<h2>화면(SC) × 유스케이스</h2><table class="t">{trace}</table>
<h2>명세</h2>{specs}
<h2 id="new">dev에 없는 기능 · 설계(#286 · #293)</h2>
<div class="box">AGENTS 규칙 그대로: 상태는 service 한 곳(허용 전이 → 조건부 UPDATE → 1행 아니면 409 → 같은 트랜잭션 이력) · 금액 · 날짜 · 점검은 calc(순수 함수) · 재재는 DB에 안 씀 · 남의 것 404 · 역할 403 · 스키마는 Alembic</div>
<table class="t">{new}</table>
<div class="box" style="margin-top:12px"><b>정한 것(12/2 결정지)</b> · 실측 날짜 A 표 · 가입 전 줄 2개 · 체크리스트 · 지금 할 일 띠 · 견적서 확인 = 실측 완료 · 노쇼는 재재가 먼저 · 하루에 몰기 제안 한 줄 · 변경 카드는 재재 대화 · 포함 체크 4개 · 지난 카드 접기 · 몰딩 보기는 글만 · 마루는 데코타일 준비 중 · 정렬 · 필터 칩(A) + 말로(#293) · 시연 조종판은 dev 시연 때 따로<br>
<b>12/4 멘토 확인</b> · 손님도 채팅 틀로 시작 · 공종 입력 순서 자유</div>
</div></body></html>'''


open(os.path.join(HERE, "01_화면설계서.html"), "w", encoding="utf-8").write(doc1())
open(os.path.join(HERE, "02_유스케이스_명세서.html"), "w", encoding="utf-8").write(doc2())
print("ok")
