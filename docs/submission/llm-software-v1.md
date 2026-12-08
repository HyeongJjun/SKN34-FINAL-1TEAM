# [모델링 및 평가] LLM 활용 소프트웨어 (v1 초안)

| 항목 | 내용 |
| --- | --- |
| 산출물 단계 | 모델링 및 평가 |
| 평가 산출물 | LLM 활용 소프트웨어 |
| 팀 | SK Networks Family AI Camp 34기 1팀 |
| 작성 팀원 | 이성민, 이현준, 임형준, 전진환, 채정석 |
| 깃허브 경로 | https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN34-FINAL-1TEAM (기준 브랜치 `dev`) |
| 제출 일자 | 2026. __. __ |
| 문서 버전 | v1 초안 (2026-11-17, `dev` 커밋 `893cb42` 기준). RAG 개선 작업 진행 중이라 수치는 바뀔 수 있음 |

---

## 1. 소프트웨어 개요

### 1.1 프로그램명
- 믿집 (MitJip): 아파트 도배 · 목공 반셀프 인테리어 도우미

### 1.2 주요 목적
- 처음 인테리어하는 고객이 견적 · 공정 · 업체 선택에서 막히는 문제를 줄임
- 공공 기준 단가로 계산한 **표준견적서**와 **예상 공정표**를 비교 기준으로 제공
- 표준견적서 · 공정표를 보며 궁금한 것을 **AI 상담**으로 묻고, 근거 자료와 함께 답을 받음
- 1차 범위: 아파트 도배 · 목공 (현재 화면은 도배만 공개)

### 1.3 LLM 적용 위치 요약
- **LLM이 하는 일**: 고객 질문 이해 → 필요한 도구 고르기(계산 엔진 · 지식 검색 · 화면 제안) → 근거를 인용한 답 글 쓰기
- **LLM이 하지 않는 일**: 금액 · 수량 · 기간 · 날짜 계산, DB 저장, 업체 추천, 공정표 확정
  - 금액 · 기간은 계산 엔진(`backend/app/calc`, 순수 함수)만 만듦
  - LLM 답에 계산 결과 · 자료에 없는 숫자가 들어가면 서버가 그 문장을 지움(출력 검사)

| 기능 | 담당 | LLM 사용 |
| --- | --- | --- |
| 의도 분류(입구 관문) | 직접 학습한 TF-IDF + 로지스틱 회귀 → 신뢰도 낮으면 Jev(LLM 분류기) | 일부 (신뢰도 0.7 미만일 때만) |
| 공정 고르기(도배 · 목공) | 코드(낱말 규칙) | 아님 |
| 고객 수준 판단 | 코드(첫 화면 목적 + 질문 낱말) | 아님 |
| 지식 검색 | BM25 + pgvector 임베딩 검색 RRF | 임베딩만 |
| 검색어 확장 | LLM이 `search_knowledge` 도구에 같은 뜻 다른 검색어 2~3개를 넣음 | 예 |
| 답변 생성 · 도구 선택 | 오케스트레이터 LLM | 예 |
| 출력 검사 · 인용 검사 | 코드(문장 단위 숫자 · 금지 표현 · 인용 대조) | 아님 |
| 추천 질문 | 코드(질문 은행 + 임베딩 뜻 가까움) | 임베딩만 |
| 표준견적서 · 공정표 계산 | 계산 엔진 | 아님 |

---

## 2. LLM 활용 기능

### 2.1 질의 이해
- 1단계: 직접 학습한 의도 분류 모델이 질문을 역할 라벨 5개 중 하나로 분류
  - 라벨: `orchestrator`(가이드 · 복합) · `trade`(공정 상담) · `quote_explanation`(견적 설명) · `schedule`(공정표) · `out_of_scope`(범위 밖)
  - 글자 2~4개 묶음 TF-IDF + 로지스틱 회귀, 가중치 파일(`intent_lr_v1.json.gz`)로 scikit-learn 없이 추론
- 2단계: 신뢰도 0.7 미만이면 Jev(OpenRouter decisions API)로 한 번 더 분류
  - 보내기 전 전화번호 · 동호수를 가림
  - Jev 실패 시 고객에게 선택지 4개로 되물음 (LLM 호출 없음)
- 범위 밖이면 LLM을 부르지 않고 고정 안내 문구로 끝냄
- 직전 턴에 AI가 되물었으면(`waiting`) 짧은 답("32평", "네")도 같은 역할로 이어 받음

### 2.2 요약 / 재요약
- 답변 시 검색된 근거 조각(최대 6개)을 지시문에 넣고, LLM이 질문에 맞게 요약해 답함
- 지식 자료 자체를 LLM으로 재요약해 적재하지는 않음
  - 이유: 법규 · 시방서 원문 문장을 그대로 인용해야 출처 검사가 가능함
- 견적 설명 역할: 계산 엔진이 만든 표준견적서 금액 · 줄을 고객 수준에 맞게 풀어 씀 (금액을 새로 만들지 않음)

### 2.3 답변 생성
- 오케스트레이터 LLM 하나가 역할(가이드 · 공정 상담 · 견적 설명 · 공정표)을 바꿔 가며 답함
- 역할별로 지시문 · 쓸 수 있는 도구가 다름

| 역할 | 지시문 | 도구 |
| --- | --- | --- |
| 가이드 · 공정 상담 | `chat_v3.md` (+ 공정이 분명하면 `trade_dobae_v1.md` / `trade_mokgong_v1.md`) | `price_reference`, `search_knowledge`, 화면 도구 6개 |
| 견적 설명 | `quote_explanation_v2.md` | `search_knowledge` |
| 공정표 | `schedule_v1.md` | `set_schedule_constraints`, `search_knowledge` |

- 답 끝에 근거 번호 `[K123]`를 붙이고, 서버가 문장과 조각을 대조해 맞지 않는 인용을 뗌
- 고객 수준(처음 · 알아보는 중 · 견적 받아 봄)에 따라 말하기 깊이를 바꿈

### 2.4 추론 보조
- LLM은 도구를 골라 부르는 판단만 하고, 계산은 서버가 실행
  - `price_reference`: 고객 집 평형 · 자재로 표준견적서와 시장 기준 범위 계산
  - `set_schedule_constraints`: "주말 공사 안 돼요", "3월 10일 전에 끝내야 해요" 같은 말을 공정표 계산 조건으로 바꿈 → 날짜 계산은 코드
- 화면 도구(`set_home_info`, `set_scope`, `set_budget`, `show_step` 등): LLM이 고객 상태 저장을 *제안*하고 고객이 화면에서 눌러야 반영됨
- 한 턴 상한: 도구 호출 4회, LLM 호출 6회

### 2.5 의미 확장 / 키워드 확장
- LLM이 `search_knowledge` 도구를 부를 때 `queries`에 같은 뜻의 다른 검색어 2~3개를 넣음 → 서버가 함께 찾아 합침
- 서버 쪽 확장(LLM 없음)
  - 동의어 검색어 1개 자동 추가
  - 질문 임베딩으로 의미 검색(pgvector) 순위를 키워드 순위와 합침
  - 질문 낱말로 공정(도배 · 목공)을 골라 같은 공정 조각에 가점

---

## 3. 전체 동작 흐름

```mermaid
flowchart TD
    U[고객 질문 입력<br/>화면 AI 상담] --> API[POST /api/v2/ask]
    API --> OPEN[대화 열기<br/>chat.service: rev · waiting · 지난 대화]
    OPEN --> GATE{입구 관문<br/>의도 분류 모델}
    GATE -->|신뢰도 < 0.7| JEV[Jev 분류]
    JEV -->|실패| ASKBACK[되묻기 선택지<br/>LLM 없음]
    GATE -->|범위 밖| OOS[고정 안내<br/>LLM 없음]
    GATE -->|역할 결정| PREP[공정 고르기 · 고객 수준<br/>코드]
    JEV -->|역할 결정| PREP
    PREP --> SEARCH[첫 근거 검색<br/>BM25 + pgvector RRF]
    SEARCH --> SYS[지시문 조립<br/>역할 지시문 + 집 정보 + 근거 조각]
    SYS --> LOOP[오케스트레이터 LLM]
    LOOP -->|서버 도구| TOOLS[계산 엔진 · 지식 검색]
    TOOLS --> LOOP
    LOOP -->|화면 도구| BROWSER[브라우저 실행 → /api/v2/ask/turn]
    BROWSER --> LOOP
    LOOP -->|답 글| GUARD[출력 검사<br/>숫자 · 금지 표현 · 전화번호]
    GUARD --> CITE[인용 검사 · 추천 질문 고르기]
    CITE --> SAVE[대화 저장 save_turn<br/>rev 다르면 409]
    SAVE --> OUT[답 · 근거 · 추천 질문 반환]
```

### 3.1 사용자 질문 입력
- 화면(`frontend/components/v2`)에서 질문 + 고객 상태(평형 · 지역 · 공정 · 자재 · 견적 · 공정표)를 `/api/v2/ask`로 보냄
- 사진을 함께 보낼 수 있음 (사진이 있으면 의도 분류를 건너뛰고 상담 역할로 감)
- 서버가 세션으로 사용자를 고정하고, 지난 대화 · `rev`(동시 요청 번호표) · `waiting`을 DB에서 읽음

### 3.2 검색 (DB / RAG)
- 서버가 질문으로 먼저 근거 조각 6개를 찾아 지시문에 넣음 (LLM 호출 전)
- LLM이 더 필요하면 `search_knowledge` 도구로 다시 찾음
- 검색 결과에 `enough`(질문과 잘 맞는 자료가 있는지)를 같이 넘겨, 자료가 없으면 지어내지 않고 "자료 없음"으로 답하게 함

### 3.3 LLM 처리
- 지시문 = 역할 지시문 + (공정 지시문 · 공정 설정) + 관문 힌트 + 고객 수준 + 집 정보 + 공정 순서 + 근거 조각
- LLM ↔ 도구 루프: 서버 도구는 바로 실행, 화면 도구는 턴을 Redis에 10분 두고 브라우저 결과를 기다림
- LLM이 답 글 없이 끝나면 한 번 다시 쓰라고 부탁함

### 3.4 결과 생성
- 출력 검사(`v2/guard.py`): 문장마다 숫자를 계산 결과 · 자료 · 고객 글과 대조, 공사 기간은 계산 엔진 결과에 있는 숫자만 허용
- 인용 검사: `[K번호]`가 문장과 맞지 않으면 뗌
- 추천 질문 0~3개를 질문 은행에서 고름
- 끝난 턴만 대화 표에 저장 (실패 · 범위 밖은 저장 안 함)
- LLM 실패 시 "답을 만들지 못했어요"로 알리고, 규칙으로 만든 가짜 설명으로 채우지 않음

---

## 4. 핵심 모듈 설명

> 양식의 Graph 검색 · Ontology 추론 모듈은 이번 버전에 넣지 않았음. 이유와 대신 쓴 방법을 4.4 · 4.5에 적음.

### 4.1 Vector 검색 모듈
- 위치: `backend/app/knowledge/repository.py` (`nearest`), 임베딩 `backend/app/agent/llm.py` (`embed_query`)
- 역할: 질문 임베딩과 가까운 지식 조각 30개를 pgvector 코사인 거리로 찾음
- 임베딩: OpenAI `text-embedding-3-small` 1536차원, 지식 조각 약 2,150개
- 같은 임베딩 모델 · 차원으로 만든 활성 버전만 검색
- 임베딩 실패 시 키워드 검색만으로 계속 진행

### 4.2 키워드 검색 모듈 (BM25)
- 위치: `backend/app/knowledge/bm25.py`
- 역할: 한국어 글자 두 개 묶음 BM25로 조각을 찾음 (형태소 분석기 없이 동작)
- 활성 지식 버전이 바뀔 때만 색인을 다시 만들고 프로세스마다 한 벌 캐시
- 질문 성격에 따라 출처 종류를 거름: 법 · 안전 · 금액 질문은 블로그 · 후기 제외

### 4.3 Hybrid RAG 모듈
- 위치: `backend/app/knowledge/service.py` (`search`) → `bm25.search`
- 역할: 검색어 여러 개(질문 + LLM 확장 검색어 + 동의어)의 BM25 순위와 의미 검색 순위를 RRF로 합침
- 합친 뒤 가점
  - 출처 등급(법규 · 표준 > 일반 자료 > 후기)
  - 같은 공정 조각 +0.004, 공통 조각 +0.002, 범위 밖 공정 조각 -0.002
- 무게(`bm25.CONF`)는 평가 질문 dev 세트로 고르고 held-out은 한 번만 확인 (6장)

### 4.4 Graph 검색 모듈 (미적용)
- 이번 버전에서 쓰지 않음
- 이유
  - 자료가 조각 약 2,150개로 작고, 질문 대부분이 한 공정 안의 조건 · 주의점 질문
  - 공정 간 관계(순서 · 선후행)는 공정표 계산 엔진이 데이터로 이미 가지고 있음
  - 초기에 만든 그래프 노드 뼈대는 쓰지 않아 정리함
- 대신: 공정 범위(도배 · 목공 · 공통 · 범위 밖) 무게로 같은 공정 근거를 위로 올림

### 4.5 Ontology 추론 모듈 (미적용)
- 별도 온톨로지 DB 없음
- 대신 쓰는 구조화 지식: 공정별 설정 `backend/app/agent/trades/` (`dobae.py`, `mokgong.py`)
  - 주의점 · 실측 변수 · 준비 사항 · 증상 → 공정 낱말
  - 상담 · 견적 설명 · 공정표 역할이 같이 읽음
- 추론(공정 간 일정 영향, 기간 계산)은 LLM이 아니라 계산 엔진(`calc/`)이 함

### 4.6 최종 응답 생성 모듈
- 위치

| 파일 | 역할 |
| --- | --- |
| `backend/app/v2/ask_chat.py` | 대화 열기 → 한 턴 → 저장. `[되물음]` 표시로 `waiting` 판단 |
| `backend/app/v2/ask.py` | 한 턴: 관문 → 첫 검색 → 지시문 조립 → LLM ↔ 도구 루프 → 검사 |
| `backend/app/v2/ask_tools.py` | 도구 정의, 역할별 쓸 수 있는 도구 |
| `backend/app/v2/guard.py` | 출력 검사 (숫자 · 기간 · 금지 표현 · 전화번호 · 동호수) |
| `backend/app/v2/level.py` | 고객 수준 판단 (LLM 없음) |
| `backend/app/v2/prompts/` | 역할별 지시문 `<역할>_v<번호>.md` |
| `backend/app/agent/llm.py` | LLM SDK 호출 한 곳 (대화 · 구조화 출력 · Jev · 임베딩 · 스텁) |
| `backend/app/agent/gate.py` · `intent.py` · `route.py` | 입구 관문 · 의도 분류 모델 추론 · 코드 라우터 |
| `backend/app/knowledge/suggest.py` | 추천 질문 고르기 |
| `backend/app/chat/` | 대화 저장 (번호표 `rev`로 동시 요청 409) |

---

## 5. 소스코드 제출 안내

### 5.1 Github 저장소
- https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN34-FINAL-1TEAM
- 기준 브랜치: `dev` (통합 · 검증), `main`은 검증한 배포 버전

### 5.2 어디를 보면 되는지

| 보고 싶은 것 | 위치 |
| --- | --- |
| 전체 구조 · 규칙 | `AGENTS.md`, `README.md` |
| 상담 한 턴 협약(동시 요청 · 재개) | `docs/agent-contract.md` |
| AI 상담 API | `backend/app/v2/router.py` (`POST /v2/ask`, `POST /v2/ask/{turn}`) |
| 한 턴 흐름 | `backend/app/v2/ask.py` (`start` → `_run` → `_done`) |
| 지시문 | `backend/app/v2/prompts/*.md` |
| 입구 관문 | `backend/app/agent/gate.py` (`classify`) |
| 지식 검색 | `backend/app/knowledge/service.py`, `bm25.py`, `repository.py` |
| 지식 적재 · 임베딩 | `backend/app/knowledge/ingest.py`, 원본 `data/consult`, `data/processed` |
| 계산 엔진 | `backend/app/calc/` |
| 화면 | `frontend/components/v2/` |
| 평가 | `evaluation/` (rag · answer · trade · intent · guide · ask_back) |

### 5.3 실행 방법

```bash
cp .env.example .env
docker compose up -d --build
docker compose watch web
```

- 웹 http://localhost:3000 · API 문서 http://localhost:8000/docs
- 시험 계정(로컬 전용): `customer@mitjip.local`, 비밀번호는 `.env`의 `SEED_PASSWORD`
- AI 상담 확인: 로그인 → 첫 질문(목적 고르기) → 빠른 예산 → 표준견적서 화면의 AI 상담

### 5.4 환경설정 방법 (`.env`)

| 변수 | 뜻 | 기본값 |
| --- | --- | --- |
| `LLM_LIVE` | `false`면 스텁만 써서 유료 호출 0회 (CI 기본) | `false` |
| `OPENAI_API_KEY` | 답변 · 임베딩용 키 | 없음 |
| `OPENAI_AGENT_MODEL` / `OPENAI_REASONING_EFFORT` | 오케스트레이터 모델 · 추론 강도 | `gpt-6.1-terra` / `low` |
| `OPENAI_LIGHT_MODEL` / `OPENAI_LIGHT_ROLES` | 짧은 구조화 출력용 작은 모델과 쓸 역할 | `gpt-6-luna` / `trade` |
| `OPENAI_EMBEDDING_MODEL` | 임베딩 모델 | `text-embedding-3-small` |
| `INTENT_CONFIDENCE_THRESHOLD` | 의도 분류 신뢰도 기준 (아래면 Jev) | `0.7` |
| `OPENROUTER_API_KEY` / `JEV_MODEL` / `JEV_ENABLED` | Jev 입구 분류 | - / `typesafe/jev-1.14` / `true` |

- 지식 자료는 수동 적재 후 활성 버전(`status=True`)만 검색함. 적재 방법은 `docs/reference-data.md`

---

## 6. 설명서 필수 내용

### 6.1 사용 기술

| 분야 | 기술 |
| --- | --- |
| LLM | OpenAI `gpt-6.1-terra`(답변), `gpt-6-luna`(경량 역할), LangChain OpenAI (`langchain_openai`) |
| 입구 분류 | 직접 학습한 TF-IDF + 로지스틱 회귀, Jev 1.14 (OpenRouter decisions) |
| 임베딩 · 벡터 DB | `text-embedding-3-small` 1536차원, PostgreSQL 17 + pgvector |
| 키워드 검색 | 글자 두 개 묶음 BM25 (직접 구현) |
| Backend | FastAPI, SQLAlchemy, Alembic, arq, Redis |
| Frontend | Next.js 16, React 19, TypeScript |
| Infra | Docker Compose, AWS EC2 · RDS · S3, Cloudflare, Caddy, GitHub Actions |

### 6.2 입력 / 출력 예시

**입력** (`POST /api/v2/ask`, 요약)

```json
{
  "kind": "chat",
  "message": "벽에 곰팡이 자국이 있는데 도배만 새로 하면 괜찮아요?",
  "chat_id": null,
  "profile": { "pyeong": 32, "region": "서울", "tier": "basic", "level": "new" },
  "quote": { "...": "화면이 가진 표준견적서 입력" },
  "images": []
}
```

**출력** (`V2AskOut`, 요약)

```json
{
  "done": true,
  "text": "(실제 실행 결과로 교체 예정) ... 곰팡이 원인을 먼저 확인해야 해요 [K2xxx] ...",
  "intent": { "label": "trade", "confidence": 0.9, "source": "model" },
  "trade": "도배",
  "sources": [{ "ref": "K2xxx", "source_type": "...", "title": "...", "publisher": "...", "official": true }],
  "dropped": [],
  "cites_dropped": 0,
  "suggest": [{ "text": "초배지는 꼭 해야 하나요?", "ref": "K2xxx" }],
  "chat_id": "다음 질문에 같이 보낼 대화 id"
}
```

- 화면 도구를 부른 턴은 `done: false`, `turn`, `tool_calls`로 응답 → 브라우저가 실행 후 `/api/v2/ask/{turn}`로 이어 감

### 6.3 실행 결과 예시 (평가 결과)

> 화면 캡처 2~3장(질문 · 답 · 근거 펼침)을 여기에 넣을 예정

**RAG 검색** (`evaluation/rag`, 질문 300세트 held-out 100 중 답 있는 73문항, 2026-11-13)

| 검색 | hit@1 | hit@5 | recall@5 | MRR | nDCG@5 |
| --- | --- | --- | --- | --- | --- |
| 키워드만 | 0.479 | 0.685 | 0.398 | 0.676 | 0.466 |
| 키워드 + 의미 검색 (지금) | 0.356 | 0.726 | 0.420 | 0.669 | 0.458 |

- 상담은 위 6개를 함께 넘기므로 hit@5 · recall을 우선함
- 공정 범위 무게(2026-11-16, dev 206문항 hit@5): 전체 0.709 · 도배 0.671 · 목공 0.734 · 공통 0.730

**의도 분류** (held-out 67문장, 한 번만 측정)

| 방식 | 정확도 |
| --- | --- |
| 로지스틱 회귀 단독 | 0.940 |
| Jev 1.14 단독 | 0.881 |
| 로지스틱 회귀 + Jev (기준 0.7) | 0.970 (Jev 호출 24%) |

- Jev 호출당 약 $0.00003, 지연 p50 1.2~1.5초

**답 품질** (`evaluation/answer`, 30문항, 2026-11-13, 판정은 Claude 서브에이전트)

| 지표 | dev 20 | held-out 10 | 목표 |
| --- | --- | --- | --- |
| 근거성 | 0.750 | 0.724 | ≥ 0.9 |
| 인용 정밀도 | 1.000 | 0.909 | ≥ 0.9 |
| 지어낸 숫자 | 0 | 0 | 0 |
| 해요체 | 0.950 | 1.000 | |

- 비용: 문항당 약 $0.0068, LLM 평균 2.1회, 평균 8.7초

**공정 고르기** (`evaluation/trade`, 2026-11-16, LLM 없음)
- 맞음: dev 85% (221/260), held-out 87% (113/130), 다른 공정으로 잘못 간 경우 0

### 6.4 한계점 및 개선 방향

| 한계 | 개선 방향 |
| --- | --- |
| 근거성 0.72~0.75: 조각에 없는 조건을 덧붙이는 문장 약 20% | 지시문 개선, 문장별 근거 대조 강화 (진행 중) |
| hit@1 낮음 (0.356): 의미 검색이 부분 근거를 위로 올림 | 재순위 단계 추가 검토 |
| 자료 빈칸: 답할 질문 230개 중 직접 답하는 조각이 있는 질문 60% | 지식 자료 보강 (진행 중) |
| 범위 밖 공정 질문(욕실 · 바닥)에 답하는 경우 | 의도 분류 학습 문장 보강, 지시문 범위 규칙 |
| 복합 문장(두 역할에 걸친 질문) 분류 약함 | 오케스트레이터로 묶어 한 답으로 합치기 |
| 공종 에이전트 하위 호출 미구현 (지금은 공정 지시문을 더하는 방식) | 공정별 조건 · 주의점을 스키마로 돌려주는 하위 호출 구현 |
| 답 품질 판정을 사람이 아닌 LLM이 함 | 표본 사람 검수 |
| 답을 한 번에 보냄 (8~9초 대기) | 흘려보내기(스트리밍) |

---

## 부록. LLM이 직접 하는 일 / DB · RAG · 코드가 하는 일

| LLM이 직접 하는 일 | DB · RAG · 코드가 하는 일 |
| --- | --- |
| 낮은 신뢰도 질문 분류 (Jev) | 의도 분류 1차 (학습 모델), 범위 밖 고정 안내, 되묻기 선택지 |
| 도구 고르기, 검색어 확장 | 공정 고르기, 고객 수준 판단, 첫 근거 검색 |
| 근거를 인용한 답 글 쓰기 | 금액 · 수량 · 기간 · 날짜 계산 (계산 엔진) |
| 일정 조건 말 → 조건 값 제안 | 조건 값 → 공정표 날짜 계산 |
| 고객 상태 저장 제안 (화면 도구) | 고객이 눌러야 저장, 대화 저장 · 동시 요청 409 |
| | 출력 검사(숫자 · 기간 · 금지 표현), 인용 검사, 추천 질문 고르기 |
