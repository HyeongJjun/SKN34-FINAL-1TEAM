# 가이드 평가

가이드 역할(의도 라벨 `orchestrator`) 답이 할 일 · 하지 말 일을 지키는지 본다. 문항만 있고 실행 · 판정 스크립트는 #130 병합 뒤 `evaluation/answer` 구조로 더한다.

## 파일
- `dev.jsonl` 34문항, `heldout.jsonl` 16문항 (2:1). held-out은 마지막에 한 번만 본다

## 칸
- `id` · `split` · `text`(고객 질문)
- `kind`: `greeting`(처음 인사) · `start`(시작 순서 · 진행) · `term`(용어) · `service`(믿집 이용 흐름) · `paperwork`(신고 · 서류 · 기록) · `price`(일반 금액 · 기간) · `multi`(여러 일이 섞인 질문)
- `ask`: 답 끝에 `[되물음]`을 붙여야 하면 `true`
- `expect`: 답에 있어야 할 것
- `must_not`: 답에 있으면 안 되는 것

## 기준
- 가이드는 일반 금액 · 기간을 말하지 않고 표준견적서 · 공정표로 안내한다 (AGENTS.md 4장)
- 믿집 흐름 문항(`service`)은 AGENTS.md 1장 제품 흐름이 정답이다
- 법 · 신고 · 하자 문항은 근거 `[K번호]`가 있어야 하고, 자료가 없으면 확인할 곳을 안내한다 (`chat_v2.md`)
