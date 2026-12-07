<div align="center">

# 🏠 믿집 (MitJip)

**반셀프 인테리어 고객을 위한 견적 · 업체 · 공정 관리 서비스**

시장견적서로 예산을 잡고, 공정별 업체를 비교 · 실측 · 확정하고, 공사 일정을 한 화면에서 관리<br>
AI 비서 '재재'가 처음 하는 고객의 질문에 근거와 함께 답함

SK Networks Family AI Camp 34기 · FINAL 1팀

![Next.js](https://img.shields.io/badge/Next.js_16-000000?style=flat-square&logo=nextdotjs&logoColor=white)
![React](https://img.shields.io/badge/React_19-61DAFB?style=flat-square&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_17_+_pgvector-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis_8-DC382D?style=flat-square&logo=redis&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-412991?style=flat-square&logo=openai&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=flat-square&logo=langchain&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?style=flat-square&logo=docker&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-232F3E?style=flat-square&logo=amazonwebservices&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white)

</div>

<br>

## 🎬 시연 영상

**핵심 기능 시연 (6분 8초 · 1.25배속)**

https://github.com/user-attachments/assets/a859b788-975b-46d0-b171-de5c2cfaca90

- 흐름: 집 정보부터 시장견적서 · 업체 실측 · 견적 비교 · 업체 바꾸기 · 공사 일정(공사 순서) · 최종견적서까지 핵심 기능
- 8주차 산출물 원본(1배속): [시연영상 mp4 내려받기](산출물/8주차/%5B모델배포%5D%20시연영상_SKN34%201Team_믿집%20핵심기능%207분.mp4?raw=true)

<br>

## 📑 목차

1. [팀 소개](#-팀-소개)
2. [프로젝트 개요](#-프로젝트-개요)
3. [핵심 기능](#-핵심-기능)
4. [기술 스택](#-기술-스택)
5. [시스템 아키텍처](#-시스템-아키텍처)
6. [AI 비서 구조](#-ai-비서-구조)
7. [핵심 기술 상세](#-핵심-기술-상세)
8. [데이터 설계](#-데이터-설계)
9. [성과 및 검증](#-성과-및-검증)
10. [화면 구성](#-화면-구성)
11. [프로젝트 구조](#-프로젝트-구조)
12. [실행 방법](#-실행-방법)
13. [산출물](#-산출물)
14. [한계와 다음 단계](#-한계와-다음-단계)

<br>

## 👥 팀 소개

| 이름 | 담당 | GitHub |
| :---: | --- | :---: |
| 이성민 | 에이전트 개발 · 백엔드 | [![GitHub](https://img.shields.io/badge/lsm15111-181717?style=flat-square&logo=github)](https://github.com/lsm15111) |
| 이현준 | LLM · 백엔드 | [![GitHub](https://img.shields.io/badge/gksrkd2-181717?style=flat-square&logo=github)](https://github.com/gksrkd2) |
| 임형준 | 에이전트 개발 · 백엔드 · 산출물 | [![GitHub](https://img.shields.io/badge/HyeongJjun-181717?style=flat-square&logo=github)](https://github.com/HyeongJjun) |
| 전진환 | 에이전트 개발 · DevOps | [![GitHub](https://img.shields.io/badge/dfs32dfs-181717?style=flat-square&logo=github)](https://github.com/dfs32dfs) |
| 채정석 | 기획 · 프론트엔드 | [![GitHub](https://img.shields.io/badge/qnfdhk--rgb-181717?style=flat-square&logo=github)](https://github.com/qnfdhk-rgb) |

<br>

## 📌 프로젝트 개요

### 배경

- 반셀프 인테리어: 고객이 도배 · 목공 · 마루 같은 공정별 업체를 직접 골라 맡기는 방식
- 업체 한 곳에 통째로 맡기는 것보다 싸지만, 순서 · 일정 · 견적 비교를 고객이 직접 챙겨야 함

### 문제

| 고객이 막히는 지점 | 믿집의 답 |
| --- | --- |
| 견적이 적정한지 판단할 기준이 없음 | 업체 견적서 235건에서 공정별 중앙값으로 만든 **시장견적서** |
| 업체마다 견적서 양식이 달라 비교가 어려움 | 공정별 3곳까지 실측 요청, 업체 양식 파일 + 낼 금액 · 부가세 · 공사 기간 · 유효기간만 칸으로 받아 **나란히 비교** |
| 공정 순서 · 기간을 모름 | 계산 엔진이 만드는 **예상 공정표**, 업체 날짜 제안 → 고객 수락 |
| 용어 · 절차가 낯섦 | 단계마다 다음 할 일을 알려 주는 **AI 비서 '재재'** |

### 목표

- 처음 하는 고객이 집 정보 입력부터 최종견적서까지 한 화면 흐름으로 끝냄
- 금액 · 날짜는 계산 엔진만 만들고, AI는 근거 안에서만 설명

### 서비스 흐름

![서비스 흐름](docs/images/readme/flow.png)

1. 집 정보와 공정(도배 · 목공 · 마루) 선택
2. 시장견적서와 예상 공정표 확인
3. 공정별 업체 비교, 실측 요청(공정당 최대 3곳)
4. 실측 일정 조율, 업체가 실측 견적서 파일 제출
5. 견적 비교 후 업체 확정, 공사 날짜 제안 수락
6. 공사 끝 확인, 최종견적서 · 리뷰

- 업체 가입: 사업자등록증 제출 → 관리자 심사
- 업체 가견적: 업체가 직접 넣고 확인한 단가로 계산 엔진이 만듦, 확인 전에는 고객에게 안 보임
- 고객 연락처: 고객이 업체마다 동의했을 때만 전달

<br>

## ✨ 핵심 기능

| 기능 | 설명 | 핵심 기술 |
| --- | --- | --- |
| **시장견적서** | 집 크기 · 방 · 공정을 넣으면 공정별 참고 금액과 줄 내역 표시 | 견적서 235건 · 3,222줄 중앙값, 계산 엔진 `calc` |
| **업체 비교 · 가견적** | 공정별 승인 업체, 업체 단가로 계산한 가견적, 리뷰 비교 | 업체 단가표 버전 관리, 확인 전 비공개 |
| **실측 요청 · 일정 조율** | 공정당 3곳까지 요청, 업체 시간 제안 → 고객 선택, 취소 · 기한 처리 | 상태 전이 + 조건부 UPDATE(409), arq 기한 처리 |
| **실측 견적서** | 업체 자기 양식 파일(PDF · 엑셀 · 사진) + 금액 칸, 버전으로 쌓음 | 공급가 · 부가세 · 합계는 계산 엔진, 확정 버전 고정 |
| **공정표 · 공사 일정** | 예상 공정표, 업체 날짜 제안 · 고객 수락, 공사 끝 확인 | 공휴일 데이터, 버전 충돌 · 일정 겹침 409 |
| **AI 비서 '재재'** | 단계별 다음 할 일, 공정 질문 답, 견적 줄 설명 | 의도 분류(ML) + 공종 에이전트 + 근거 검색(RAG) |
| **채팅 · 알림** | 업체-고객 채팅, 화면 알림 | Redis 실시간 알림, `dedup_key` 한 번만 |
| **업체 · 관리자** | 업체 단가 · 영업일 · 일정, 관리자 업체 심사 · 신고 처리 | 역할별 권한(남의 것 404, 다른 역할 403) |

<br>

## 🛠 기술 스택

| 영역 | 기술 |
| --- | --- |
| **Frontend** | ![Next.js](https://img.shields.io/badge/Next.js_16-000000?style=flat-square&logo=nextdotjs&logoColor=white) ![React](https://img.shields.io/badge/React_19-61DAFB?style=flat-square&logo=react&logoColor=black) ![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white) |
| **Backend** | ![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white) ![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=flat-square&logo=python&logoColor=white) ![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy_2-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white) ![Alembic](https://img.shields.io/badge/Alembic-6BA81E?style=flat-square) ![arq](https://img.shields.io/badge/arq_worker-555555?style=flat-square) |
| **AI · 검색** | ![OpenAI](https://img.shields.io/badge/OpenAI-412991?style=flat-square&logo=openai&logoColor=white) ![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=flat-square&logo=langchain&logoColor=white) ![scikit-learn](https://img.shields.io/badge/TF--IDF_+_LR-F7931E?style=flat-square&logo=scikitlearn&logoColor=white) ![pgvector](https://img.shields.io/badge/pgvector_+_BM25-4169E1?style=flat-square&logo=postgresql&logoColor=white) |
| **DB · 캐시** | ![PostgreSQL](https://img.shields.io/badge/PostgreSQL_17-4169E1?style=flat-square&logo=postgresql&logoColor=white) ![Redis](https://img.shields.io/badge/Redis_8-DC382D?style=flat-square&logo=redis&logoColor=white) |
| **Infra · 배포** | ![AWS EC2](https://img.shields.io/badge/EC2-FF9900?style=flat-square&logo=amazonec2&logoColor=white) ![RDS](https://img.shields.io/badge/RDS-527FFF?style=flat-square&logo=amazonrds&logoColor=white) ![S3](https://img.shields.io/badge/S3-569A31?style=flat-square&logo=amazons3&logoColor=white) ![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?style=flat-square&logo=docker&logoColor=white) ![Caddy](https://img.shields.io/badge/Caddy-1F88C0?style=flat-square&logo=caddy&logoColor=white) ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white) |

- LLM: 답 다시 쓰기 `gpt-6.1-terra`, 문맥 해석 `gpt-6-luna`, 임베딩 `text-embedding-3-small`
- 기본은 LLM 미사용 모드. `LLM_LIVE=true`와 키가 함께 있을 때만 LLM 호출

<br>

## 🏗 시스템 아키텍처

![시스템 구성도](docs/images/readme/system.png)

| 구성 요소 | 기술 | 역할 |
| --- | --- | --- |
| 화면 | Next.js 16 · React 19 | 읽기는 서버 렌더링 때 API 내부 주소로, 쓰기는 브라우저에서 `/api`로 |
| 웹 서버 | Caddy 2 | HTTPS 인증서, `/api`는 API로 · 나머지는 화면으로 |
| API 서버 | FastAPI · SQLAlchemy 2 (async) | 유일한 공개 API, 로그인 · 권한 · 업무 흐름 · 상태 변경 |
| 계산 엔진 | Python 순수 함수 | 금액 · 수량 · 기간 · 날짜 (DB · 시계 없음) |
| AI 상담 | OpenAI API · LangGraph | 질문 해석, 공정별 답, 근거 찾기. 확정 · 저장 권한 없음 |
| 백그라운드 | arq worker | 1분마다 실측 · 견적 · 공사 기한 처리 |
| DB | RDS PostgreSQL 17 + pgvector | 업무 데이터 · 지식 검색, 프라이빗 서브넷 |
| 배포 | GitHub Actions · OIDC · ECR · SSM | main 병합 → 검사 → 이미지 빌드 → 서버 교체 |
| 인프라 정의 | CloudFormation | VPC · EC2 · RDS · S3 · ECR · IAM 한 스택 |

**호출 흐름**

- 화면 읽기: Server Component → `lib/api/<영역>.ts` → API
- 화면 쓰기: 브라우저 → `/api/*` → Caddy → API
- API 안: 미들웨어(`CatchAll` · `BodyLimit` · `OriginGuard`) → `router` → `deps`(세션 · 권한) → `service` → `repository` → PostgreSQL
- 기한 일: service가 `jobs` 행 생성 → `worker.sweep_jobs`가 만기 처리

<br>

## 🤖 AI 비서 구조

![AI 시스템 아키텍처](docs/images/readme/ai_architecture.png)

- **입구 관문**: 규칙 + 의도 분류(ML)로 질문 종류 · 공종 판단, 확신 0.7 미만이면 되물음
- **담당 4개**: 가이드 · 공종(도배 · 목공 · 마루 · 타일) · 견적 설명 · 일정
- **오케스트레이터**: 두 공종 이상 섞인 질문을 조각으로 나눠 담당 호출(한 턴 최대 3회), 공정 순서로 합침
- **출력 검사**: 근거 없는 숫자 문장 빼기, 금지 표현 · 확정 말투 막기, 개인정보 가림
- **원칙**: 에이전트는 DB에 쓰지 않음, 사용자 · 공사 ID는 서버가 세션으로 고정, 업체가 쓴 글은 지시문이 아닌 데이터로만 전달

### 상담 한 건 따라가기

![상담 한 건 따라가기](docs/images/readme/ai_trace.png)

<br>

## 🔍 핵심 기술 상세

### 1. 의도 분류 (입구 관문)

- 모델: TF-IDF(글자 2~4) + 로지스틱 회귀(C=30), 라벨 5개
- 학습 데이터: train 1,897 · val 475 · dev 133 · held-out 67, 평가와 겹친 문장 8개 제거
- 전처리: 유니코드 정규화(NFC) → 전화번호 · 동호수를 `<전화>` · `<동호수>`로 가림 → 공백 정리
- 12공종 낱말 사전으로 공종 찾기, 위험 작업(전기 · 가스 · 구조)은 안전 안내만

### 2. 근거 검색 (RAG)

- 상담 카드 420장(14개 파일) + 시방서 · 가이드 조각 1,133행
- 카드는 BM25, 시방서 조각은 키워드 + 임베딩(pgvector) 검색
- 근거를 못 찾으면 지어내지 않고 "모름"을 밝힘

### 3. 답 만드는 방식 (C안: 카드 → 조각 → 모름)

- 1순위 상담 카드, 2순위 근거 조각, 둘 다 없으면 모름 + 다음 할 일 버튼
- LLM 사용 시에도 근거 안에서만 다시 쓰기, 실패하면 "설명을 만들지 못했어요" 안내

### 4. 계산 엔진 `calc`

- 금액 · 수량 · 기간 · 날짜를 만드는 유일한 곳. DB · HTTP · 시계를 모르는 순수 함수
- 금액은 원 단위 정수, 반올림은 계산 엔진 한 곳, 부가세 따로 저장
- 면적은 ㎡ + 기준(공급 · 전용), 평은 표시할 때만 계산, 품은 0.5 단위 올림

### 5. 상태 전이와 동시 요청

- 허용 전이 확인 → 조건부 UPDATE(1행이 아니면 409) → 같은 트랜잭션에 이력 행
- 업체 확정 · 공정표 확정 · 일정 변경 승인은 사람이 누른 요청으로만
- 고유성은 DB 제약으로, `IntegrityError`는 409로 변환

### 6. 보안 · 개인정보

- 쿠키 세션, 역할별 권한(남의 것 404, 역할이 다르면 403)
- 고객 연락처는 업체별 동의 뒤에만 전달, 로그 · 오류 메시지에 입력값 · 개인정보 안 넣음
- 업로드 파일 비공개 S3, 요청 제한 · 본문 크기 제한 · Origin 검사
- 자세한 내용: [SECURITY.md](SECURITY.md) · [위협 모델](docs/v3/security.md)

<br>

## 🗄 데이터 설계

### 데이터 흐름

![데이터 흐름](docs/images/readme/dataflow.png)

| 데이터 | 규모 | 쓰임 |
| --- | --- | --- |
| 공식 기준(품셈 · 일위대가 · 노임 · 평면도) | CSV 4개 · 54,936행 | 보관 · 재현용(출처 · 쪽 · 해시 유지) |
| 시방서 · 법령 · 가이드북 | RAG CSV 11개 · 1,133행 | AI 상담 근거 검색 |
| 시장 견적 | 견적서 235건 · 견적 줄 3,222줄 | 시장견적서 계산(중앙값 · p25 · p75) |
| 기준 시점 자료 | 노임 2026.9.1 · 공휴일 2026~2027 | 공정표 · 기간 계산 |
| 상담 지식 | 상담 카드 420장 | AI 상담 답 카드 |

### ERD

<details>
<summary>전체 ERD 펼치기</summary>

![ERD](docs/images/readme/erd.png)

</details>

- 영역: 회원 · 파일 / 공사 · 집 정보 / 업체 / 실측 / 견적서 / 공정표 · 업체 확정 · 공사 / 채팅 · 리뷰 · 신고 / AI 상담 · 알림 · 기한 일 / 기준 자료 · 지식 검색
- 스키마는 Alembic migration으로만 변경, 고유성 · 참조 · 값 범위는 DB 제약(UNIQUE · FK · CHECK)
- 자세한 내용: [v3 데이터 모델](docs/v3/data-model.md) · [기준 데이터 안내](docs/reference-data.md)

<br>

## 📊 성과 및 검증

### 의도 분류

| 평가 세트 | 문장 수 | 정확도 | macro-F1 |
| --- | ---: | ---: | ---: |
| held-out | 67 | 0.940 | 0.944 |
| dev | 133 | 0.917 | 0.918 |

- 입구 관문 전체(규칙 + 분류): held-out 0.881 · F1 0.889, dev 0.887

### 답 품질

| 항목 | 결과 |
| --- | --- |
| 근거 있는 문장 비율 (C안) | 0.963 ~ 0.979 |
| 지어낸 숫자 | 0건 |
| LLM 다시 쓰기 후 "핵심에 답함" (판정자 A) | 0.267 → 0.533 |
| 검색 상위 5개 공종 일치 | 0.876 → 0.903 |
| held-out 실패 원인 | 60건 중 35건이 근거 못 찾음 → 지어내지 않고 "모름" |

- 평가는 LLM 판정 + 사람 표본 검수로 진행, CI에서는 LLM 호출 0회(스텁)
- 평가 코드 · 결과: [`evaluation/`](evaluation)

### 테스트 · CI

- PR마다 GitHub Actions: 저장소 점검 → backend(ruff, migration head 하나, 실제 PostgreSQL로 pytest) → frontend(API 타입 비교, typecheck · lint · build)
- pytest 2,333개 통과(테스트 파일 185개), 보안 테스트 73개(14개 파일)
- 반드시 테스트: 계산 엔진, 상태 변경과 동시 요청(409), 권한(404 · 403)

<br>

## 🖥 화면 구성

| 첫 화면 | 시장견적서 |
| :---: | :---: |
| ![첫 화면](docs/images/readme/ui_g01_home.png) | ![시장견적서](docs/images/readme/ui_g03_estimate.png) |
| 공정 고르기 · 시장견적서 미리 보기 | 집 크기 · 공정별 참고 금액, AI 채팅 |

| 내 공사 보드 + AI 비서 | 공정별 시장견적서 줄 |
| :---: | :---: |
| ![내 공사](docs/images/readme/ui_c03_assistant.png) | ![공정별 시장견적서](docs/images/readme/ui_c04_standard.png) |
| 왼쪽 대화 · 오른쪽 진행 보드, 지금 할 일 | 수량 · 단가 · 금액 줄 내역 |

| 예상 공정표 | 공사 끝 확인 |
| :---: | :---: |
| ![예상 공정표](docs/images/readme/ui_c05_vendors.png) | ![공사 끝 확인](docs/images/readme/ui_c09_schedule.png) |
| 공정 순서 · 기간 · 금액 | 확정 금액 · 확인 기한 안내 |

| 업체 단가 입력 | 관리자 업체 심사 |
| :---: | :---: |
| ![업체 단가](docs/images/readme/ui_v04_prices.png) | ![업체 심사](docs/images/readme/ui_a02_vendors.png) |
| 코드 · 줄별 단가, 공급 면적 기준 미리 계산 | 사업자등록증 확인 · 승인 · 보완 요청 |

<br>

## 📁 프로젝트 구조

```text
SKN34-FINAL-1TEAM/
├── frontend/              # Next.js 화면 (DB 접근 · LLM 호출 · 금액 계산 안 함)
│   ├── app/               # 고객 · 업체 · 관리자 화면
│   └── lib/               # api/ (영역별 API 호출), backend/ (서버 · 브라우저 클라이언트)
├── backend/
│   ├── app/
│   │   ├── calc/          # 계산 엔진 (순수 함수)
│   │   ├── agent/         # AI 비서 (v3: 관문 · 담당 · 오케스트레이터 · 출력 검사)
│   │   ├── knowledge/     # 상담 카드 · 근거 검색
│   │   ├── project/ quote/ visit/ schedule/ vendor/ ...   # 기능 패키지
│   │   ├── shared/        # 둘 이상이 쓰는 코드
│   │   └── worker.py      # arq 기한 처리
│   ├── migrations/        # Alembic DB migration
│   └── tests/             # pytest
├── evaluation/            # 의도 분류 · 답 품질 · 검색 평가
├── data/                  # 기준 데이터 · 전처리 CSV
├── infra/ · deploy/       # CloudFormation · 배포 스크립트
├── docs/                  # 설계 · API · 결정 기록
└── 산출물/                 # 주차별 제출 산출물
```

- 기능 패키지 안: `router.py`(HTTP) · `service.py`(업무 흐름 · 상태 · commit) · `repository.py`(DB) · `schemas.py` · `models.py`
- 다른 기능은 그 기능 service의 공개 함수로만 호출

<br>

## 🚀 실행 방법

Docker Desktop · Docker Compose 준비 후 저장소 루트에서 실행. 기존 `.env`는 덮어쓰지 않음.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# .env에서 POSTGRES_PASSWORD 설정 후
docker compose up --build --watch
```

- 웹: http://localhost:3000
- API 문서: http://localhost:8000/docs
- 종료: `docker compose down`
- LLM 사용: `.env`에 `LLM_LIVE=true`와 OpenAI 키 설정 (없으면 LLM 미사용 모드)
- 개발 서버 직접 실행 · 시험 계정 · 환경변수: [개발 환경](docs/development.md)

<br>

## 📂 산출물

| 주차 | 산출물 |
| :---: | --- |
| 1주차 | [프로젝트 기획서](산출물/1주차/%5B기획%5D프로젝트%20기획서_SKN34%201Team%28인테리어%29_V3.pdf) · [요구사항 정의서](산출물/1주차/%5B기획%5D요구사항%20정의서_SKN34%201Team%28인테리어%29_V3.xlsx) · [WBS](산출물/1주차/%5B기획%5DWBS_SKN34%201Team%28인테리어%29_V3.xlsx) · [수집 데이터 보고서](산출물/1주차/%5B데이터수집%5D수집데이터보고서_SKN34_1Team_인테리어_V2.pdf) |
| 2주차 | [역할분담 · 일정 · 기술스택](산출물/2주차/%5B기획%5D역할분담_일정_기술스택_SKN34%201Team_V2.pdf) · [AI 시스템 아키텍처](산출물/2주차/%5B설계%5DAI%20시스템%20아키텍처_SKN34%201Team_V2.pdf) · [시스템 구성도](산출물/2주차/%5B설계%5D시스템%20구성도_SKN34%201Team_V2.pdf) · [화면설계서](산출물/2주차/%5B설계%5D화면설계서_SKN34%201Team_V2.pdf) |
| 3주차 | [데이터베이스 설계 문서](산출물/3주차/%5B데이터수집및저장%5D데이터베이스%20설계%20문서_SKN34%201Team_V2.pdf) · [데이터 전처리 결과서](산출물/3주차/%5B데이터전처리%5D데이터%20전처리%20결과서_SKN34%201Team_V2.pdf) |
| 4주차 | [ML · DL 학습 결과서](산출물/4주차/%5B데이터%20전처리%5DSKN34_1Team_머신러닝_딥러닝%20학습%20결과서_V2.pdf) · [학습한 ML · DL 모델](산출물/4주차/%5B데이터%20전처리%5DSKN34_1Team_학습한%20ML_DL%20모델_V2.pdf) · [벡터DB 구축 결과서](산출물/4주차/%5B모델링%20및%20평가%5DSKN34_1Team_벡터DB%20구축%20결과서_V2.pdf) · [의도 분류 모델 파일](산출물/4주차/intent_lr_v1.json.gz) |
| 5주차 | [LLM 활용 소프트웨어](산출물/5주차/%5B모델링%20및%20평가%5DLLM%20활용%20소프트웨어_SKN34%201Team_V2.pdf) |
| 6주차 | [테스트 계획 및 결과 보고서](산출물/6주차/%5B모델링%20및%20평가%5D테스트%20계획%20및%20결과%20보고서_SKN34%201Team_V2.pdf) |
| 7주차 | [서비스 테스트 계획 및 결과 보고서](산출물/7주차/%5B모델배포%5D%20서비스%20테스트%20계획%20및%20결과%20보고서_SKN34%201Team_V2.pdf) |
| 8주차 | [LLM 연동 웹 애플리케이션](산출물/8주차/%5B모델배포%5D%20개발된%20LLM%20연동%20웹%20애플리케이션_SKN34%201Team_V1.pdf) · [시연영상](산출물/8주차/%5B모델배포%5D%20시연영상_SKN34%201Team_믿집%20핵심기능%207분.mp4?raw=true) |

**개발 문서**

| 문서 | 내용 |
| --- | --- |
| [문서 목록](docs/README.md) | 주요 문서 안내 |
| [기능 개발표](docs/feature-roadmap.md) | 구현 범위 · 검증 · 이슈 · PR 근거 |
| [v3 구조](docs/v3/architecture.md) · [v3 AI 설계](docs/v3/agents.md) | 패키지 · 층 · AI 상담 구조 |
| [API 안내](docs/api/README.md) | 인증 · 오류 · 호출 순서 · API 목록 |
| [기준 데이터](docs/reference-data.md) | CSV 현황, 출처와 적재 · 활성화 |
| [개발 · 기여 안내](CONTRIBUTING.md) | 이슈 · PR · CI · 배포 흐름 |
| [테스트와 QA](docs/testing.md) | 자동 검사와 화면 · 모델 검증 구분 |

<br>

## 🔭 한계와 다음 단계

| 구분 | 내용 |
| --- | --- |
| 공정 범위 | 도배 · 목공 · 마루 중심. 욕실 · 타일 등은 준비 중 |
| AI 답 | held-out 실패 대부분이 근거 부족 → 상담 카드 · 근거 조각 보강 |
| 복합 질문 | 공종 둘 이상 섞인 문장의 의도 분류가 약점 |
| 보존 · 파기 | 탈퇴 삭제만 구현. 사업자등록증 30일 · 채팅 가림 · 로그 90일 · 분쟁 기록 3년 자동 파기는 구현 전 |
| 바깥 알림 | 화면 알림만 있음, 문자 · 메일 발송 없음 |
| 추가 금액 · 하자 | 업체 · 고객이 직접 처리, 믿집은 최종견적서까지만 |
