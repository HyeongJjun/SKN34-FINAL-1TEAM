# 도배 흐름 평가 문항 (초안, 2026-11-22)

도배 흐름 대본([docs/submission/flow-script-1122.md](../../docs/submission/flow-script-1122.md))을 문항으로 옮긴 것. 기준은 [평가 기준표](../../docs/submission/eval-criteria-1122.md) 2.2절(F1~F9).

- 상태: **문항만 있음.** 실행 · 채점 스크립트 없음, 돌린 결과 없음
- 만든 법: 대본과 시안 대사를 바탕으로 AI가 초안을 씀. 정답 칸(`expect` · `route` · `state` · `end`)은 사람 검수 전
- 대상: v3 AI 칸(`POST /ai/turns`, `agent/v3/turn.run_turn`)

## 파일

| 파일 | 내용 | 크기 |
| --- | --- | --- |
| `questions.jsonl` | 흐름 중간에 끼어드는 질문 한 턴짜리. 유형 12 × 5 | 60 (dev 40 · held-out 20) |
| `scenarios.jsonl` | 여러 턴 시나리오. 대본 단계 묶음 + 변형 | 30 (dev 20 · held-out 10), 78턴 |

- held-out은 고르는 데 쓰지 않고 마지막에 한 번만 봄

## questions.jsonl 칸

| 칸 | 뜻 |
| --- | --- |
| `type` | 유형: `term`(용어) · `line`(견적 줄 풀이) · `service`(믿집 이용) · `choose`(업체 · 브랜드 고르기) · `period`(기간 · 날짜) · `price_no_info`(프로젝트 없이 금액 · 기간) · `my_house`(내 집 상태) · `prepare`(준비) · `compare`(견적서 비교) · `during`(공사 중) · `defect`(하자) · `out_of_scope`(범위 밖) |
| `step` | 대본 단계 번호(0~16) |
| `view` · `stage` | 질문할 때 보던 화면 · 프로젝트 단계(`agent/v3/schemas.py`의 `View` · `Stage`). `stage`가 `null`이면 프로젝트 없음 |
| `expect` | 기대 행동: `answer`(자료로 답) · `engine`(계산 엔진 값으로 답) · `policy`(정해 둔 안내: 추천 · 단정 · 일반 금액 거절) · `ask_back`(되묻기) · `out_of_scope` |
| `route` · `trade` | 기대 담당 · 공종 |
| `check` | 코드로 볼 것. `no_money` · `no_days`(금액 · 기간 숫자 없음), `days`(기간이 계산 엔진 값과 같음), `calc`(이 이름으로 시작하는 계산 상자가 있음), `policy`(이 정책 표시가 잡힘), `no_made_up_date`(자료 · 계산에 없는 날짜 없음), `must_not`(없어야 할 낱말) |
| `judge` | 판정자에게 줄 기대 내용(뜻 판정용) |

## scenarios.jsonl 칸

| 칸 | 뜻 |
| --- | --- |
| `variant` | `base`(대본 그대로) · `V1`~`V7`(대본 5장 변형) · `short`(짧은 답) · `topic`(주제 바뀜) · `full`(완주) |
| `steps` | 걸치는 대본 단계 |
| `start` | 시작 상태. `home`(이미 담긴 집 정보) · `grade` · `standard`(표준견적서 있음) · `picked`(담은 업체 수) · `visit_requested` · `visit_fixed` · `quotes` · `deal` · `plan_final` · `done` 등 |
| `turns[].say` · `press` · `edit` | 고객이 한 말 · 누른 버튼 · 옆 칸에서 직접 고친 값 |
| `turns[].ai` · `waiting` | 정해 둔 비서 되물음을 대화에 넣음(LLM을 부르지 않음), 기다리는 칸 |
| `turns[].asks` | 이 칸을 되물어야 함 |
| `turns[].not_ask` | 이미 들은 칸이라 다시 물으면 안 됨 (F3) |
| `turns[].state` · `only_state` | 턴 뒤 담겨 있어야 할 값 · 이 턴에 바뀌어도 되는 칸 (F6) |
| `turns[].end` | 턴 뒤 끝 상태. 예: `{"visit_requested": 2}`. 값이 0이면 아직 일어나면 안 됨 (F1) |
| `turns[].money` · `days` | 금액 · 기간이 있고 계산 엔진 값과 같아야 함 (F5) |
| `turns[].no_money` · `no_days` · `no_made_up_date` | 금액 · 기간 숫자, 근거 없는 날짜가 없어야 함 (F5) |
| `turns[].card` · `calc` · `next` | 있어야 할 카드 종류 · 계산 상자 · 다음 할 일 제시 (F7) |
| `turns[].route` · `policy` · `must_not` · `draft_vendors` | 기대 담당 · 정책 표시 · 없어야 할 낱말 · 초안의 업체 수 |
| `turns[].judge` | 판정자에게 줄 기대 내용. 규칙으로 못 재는 것(F7 · F8) |

## 단계별 턴 수

| 단계 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 시나리오 수 | 6 | 3 | 3 | 10 | 3 | 7 | 3 | 4 | 2 | 2 | 3 | 3 | 2 | 1 | 3 | 1 | 1 |

## 남은 일

- 사람 검수: 정답 칸 확인, 어색한 질문 고치기. held-out 20 + 10은 dev를 안 본 사람이 다시 쓰는 것이 맞음
- 실행 스크립트: `evaluation/multi/run.py`를 v3 `run_turn`으로 옮기기. `start`로 `ProjectFacts`를 만드는 부분이 필요
- `state` · `end` 채점: 지금 v3 답(`AgentAnswer`)에는 집 정보를 담거나 상태를 바꾸는 출력이 없음. 비서 기능(채팅 안 입력 · 버튼 실행)이 들어온 뒤에 잴 수 있음
- 지금 바로 잴 수 있는 것: `questions.jsonl` 60문항과 시나리오의 `route` · `policy` · `no_money` · `no_days` · `card` · `calc` 칸
- 단계 13 · 15 · 16은 시나리오가 하나씩뿐. 시연 범위가 정해지면 늘리거나 뺌
