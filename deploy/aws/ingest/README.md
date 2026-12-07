# EC2 staging 일회성 RAG 적재

주어진 수동 명령을 그대로 쓰는 전용 작업 폴더다. 기존 API·worker의 Compose·환경파일·컨테이너는 변경하지 않는다. 실제 실행은 아래 사전 확인 결과를 검토한 뒤 담당자가 별도로 한다.

## 1. 작업 폴더 준비

이 변경이 있는 저장소를 EC2에서 읽을 수 있어야 한다. `backend/app/data_ingest.py`를 기존 이미지의 일회성 컨테이너에만 읽기 전용으로 연결한다. 새 의존성·이미지 빌드·배포는 없다. 기존 이미지와 저장소의 DB 모델·적재 코드가 호환되는 같은 배포 기준을 사용한다. 준비 후에는 저장소 코드·배포 환경파일·이미지·CSV를 바꾸지 않는다.

```bash
# 배포 Compose를 가리키는 기존 셸 설정이 전용 작업에 섞이지 않게 한다.
unset COMPOSE_FILE COMPOSE_PROJECT_NAME COMPOSE_PROFILES INGEST_EXECUTE
# 이 저장소 루트에서 실행. 기존 API의 /data/processed bind mount를 자동으로 찾는다.
bash deploy/aws/ingest/prepare.sh
```

실행 중인 API에 해당 마운트가 없으면 기존 CSV 호스트 경로를 지정한다.

```bash
bash deploy/aws/ingest/prepare.sh /기존/RAG/CSV/폴더 /opt/mitjip-ingest
```

- 기본 배포 폴더는 `/opt/mitjip`이다. 다르면 `MITJIP_ROOT=/기존/배포/폴더`를 준비 명령에만 지정한다.
- 입력 폴더는 기존 `*_rag.csv` 11개만 담고 있어야 한다. 정형 CSV를 추가하거나 원본을 옮기지 않는다. CSV 내용·종류는 컨테이너 시작 검사에서 다시 확인한다.
- 새 작업 폴더의 `data/processed`는 기존 폴더를 가리키는 심볼릭 링크다. CSV를 복사하거나 수정하지 않는다.
- 실행 중인 staging API에서 불변 이미지 ID와 DB 호스트·포트·이름을 확인한다. 작업용 `.env`에는 비밀번호·OpenAI 키를 복사하지 않는다. 기존 `.env.runtime`은 작업 컨테이너가 읽는다.
- 기존 작업 폴더는 덮어쓰지 않는다. 새 준비가 필요하면 다른 작업 폴더를 지정한다.
- 준비 스크립트는 Docker 조회와 새 폴더 생성만 한다. DB 연결·적재·서비스 시작·재시작은 없다.

## 2. 사전 확인 — DB 읽기만

```bash
cd /opt/mitjip-ingest
docker compose config --quiet
docker compose run --rm --no-deps preview
```

`preview`는 다음 정보를 하나의 JSON으로 출력한다.

- `target_database`: 사용자명·비밀번호를 제외한 DB 호스트·포트·이름. 접속한 DB 이름도 확인한다.
- `files`: CSV 11개의 파일명·행 수·변경량·기존 버전 재사용 여부·새 임베딩 본문 수.
- `embedding_model`, `embedding_dimensions`: 임베딩 모델과 차원.
- `embedding_unique_inputs`, `estimated_input_tokens`, `estimated_usd`, `price_usd_per_million`: 기존 벡터 재사용과 본문 중복을 제외한 예상 추가 비용 및 계산 단가.

계획은 읽기 전용 DB 트랜잭션에서 계산한다. OpenAI 키는 비워 두며 임베딩 API는 호출하지 않는다. 비용은 CLI에 등록된 단가 기준의 추정치이고 재시도 비용은 포함하지 않는다. 실제 청구 단가는 실행 전에 별도로 확인한다. 토크나이저 캐시가 없으면 최초 실행에 공개 토크나이저 파일 다운로드가 필요할 수 있다.

DB에 필요한 자료 테이블이 없으면 계획도 실패한다. 사전 확인 목적으로 마이그레이션을 자동 실행하지 않는다. 대상·CSV·비용을 확인할 수 없으면 적재를 진행하지 않는다.

기존 활성 자료가 선택 목록 밖이면 누락 경고가 나올 수 있다. 이 경고는 삭제·비활성화를 뜻하지 않는다.

## 3. 승인 후 일회성 실행 — 이번 개발 작업에서는 실행하지 않음

사전 확인 후 담당자가 실행하기로 결정했을 때만 아래처럼 **별도 셸**에서 허용한다. API·worker 환경에는 전달되지 않으며, 셸을 나가면 허용도 끝난다. `INGEST_EXECUTE`를 작업용 `.env`나 배포 환경파일에 저장하지 않는다.

```bash
bash
cd /opt/mitjip-ingest
unset COMPOSE_FILE COMPOSE_PROJECT_NAME COMPOSE_PROFILES
export INGEST_EXECUTE=1
```

수동 적재 명령 원문:

```bash
docker compose run --rm --no-deps -v ./data/processed:/data/processed:ro api uv run --locked sh -c '\
alembic upgrade head &&\
python -m app.data_ingest load --directory /data/processed --execute &&\
python -m app.data_ingest embed --directory /data/processed --execute &&\
python -m app.data_ingest verify --directory /data/processed --require-embeddings --activate\
'
```

```bash
exit
```

컨테이너 시작 시 `check-job --execute`가 먼저 환경·허용 값·DB 호스트/포트/이름·CSV 11개 해시·RAG 종류를 검사한다. 실패하면 `alembic`도 실행하지 않는다. CLI 각 단계도 동일 조건을 검사한다. `APP_ENV`를 local/test로 바꾸지 않으며 production은 항상 차단한다. 전용 작업 조건이 없는 staging CLI도 기존처럼 차단한다.

`load`는 같은 파일·가공 프로필·임베딩 설정의 스냅샷을 재사용한다. 새 스냅샷은 비활성으로 저장하며 `embed`는 기존 벡터를 재사용하고 미완료분만 처리한다. 마지막 활성화에 성공하기 전에는 기존 활성 자료를 유지한다. 마지막 `--activate`는 선택한 자료의 활성 버전을 전환한다. 정형 자료는 이 작업의 대상이 아니다.

명령 전체가 하나의 DB 트랜잭션은 아니다. 실패해도 이미 완료된 마이그레이션·비활성 적재본·임베딩은 남을 수 있다. 자동 삭제·롤백하지 않는다. `&&` 뒤 단계는 실행하지 않으며, 재시도 전에 원인과 남은 임베딩 비용을 다시 확인한다. 다른 적재나 배포와 동시에 실행하지 않는다.

`uv run --locked`는 기존 prod 가상환경을 그대로 사용하도록 `UV_NO_SYNC=1`·`UV_NO_DEV=1`을 작업 컨테이너에만 설정한다. 이 폴더에서 `up`을 실행하거나 배포 Compose와 합치지 않는다. `.env.runtime` 내용이나 비밀값이 포함될 수 있는 전체 `docker compose config`·`docker inspect` 출력은 공유하지 않는다.
