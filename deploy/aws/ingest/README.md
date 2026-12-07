# EC2 staging 일회성 RAG 적재

주어진 수동 명령을 그대로 쓰는 전용 작업 폴더다. 기존 API·worker의 Compose·환경파일·컨테이너는 변경하지 않는다. 실제 실행은 아래 사전 확인 결과를 검토한 뒤 담당자가 별도로 한다.

기준 상태는 EC2 staging API의 `/data/processed`에 기존 RAG CSV 11개와 `sigong_ilji_rag.csv`가 이미 보이는 경우다. **기존 마운트 자동 탐색 → `--add-csv sigong_ilji_rag.csv` 지정 → `preview` → 기존 수동 적재 명령** 순서로 진행한다. 별도 입력 폴더 생성·CSV 복사는 필요 없다.

Docker에 sudo가 필요하거나 `/opt` 작업 폴더 생성 권한이 없으면 저장소 루트에서 먼저 `sudo bash`로 권한 있는 셸을 연다. 그 셸에서 아래 준비·사전 확인·실행을 진행하고 `INGEST_EXECUTE`도 그 안에서 설정한다. 이렇게 하면 수동 적재 명령 원문에 `sudo`를 붙일 필요가 없다. 3단계의 `exit`로 적재용 하위 셸을 나간 뒤, 마지막에 `exit`를 한 번 더 실행해 sudo 셸도 종료한다.

## 1. 기존 마운트 자동 탐색·추가 파일 지정

이 변경 파일이 있는 저장소 루트에서 실행한다. 실행 중인 staging API의 `/data/processed` bind mount를 자동으로 찾아 기존 CSV를 재사용하고, 이미 보이는 시공일지 CSV를 파일명으로 추가한다.

```bash
# 배포 Compose를 가리키는 기존 셸 설정이 전용 작업에 섞이지 않게 한다.
unset COMPOSE_FILE COMPOSE_PROJECT_NAME COMPOSE_PROFILES INGEST_EXECUTE
bash deploy/aws/ingest/prepare.sh --add-csv sigong_ilji_rag.csv
```

기존 `/opt/mitjip-ingest` 작업 폴더가 이미 있으면 덮어쓰지 않고 새 폴더를 지정한다. **빈 첫 인자 `''`를 유지하면 기존 마운트를 자동 탐색**하며, 두 번째 인자는 새 작업 폴더만 바꾼다.

```bash
bash deploy/aws/ingest/prepare.sh '' /opt/mitjip-ingest-sigong --add-csv sigong_ilji_rag.csv
```

이 예시를 선택했다면 2·3단계의 `cd /opt/mitjip-ingest`도 `cd /opt/mitjip-ingest-sigong`으로 맞춘다. 새 폴더도 이미 있다면 아직 없는 다른 작업 폴더 이름을 사용한다.

여러 개면 `--add-csv 파일명`을 반복하고, 추가가 없으면 옵션을 생략한다. 기존 RAG 11개는 [기본 파일 목록](default-csv.txt)으로 유지하며 지정한 파일만 더한다. 기본 자료·지정한 파일이 없으면 준비를 중단한다. 추가 파일은 같은 마운트 안의 `.csv` 파일명만 받으며 경로는 받지 않는다. 중복 지정은 하나로 처리하고, 정형 자료는 실행 전 검사에서 차단한다.

`prepare.sh`가 읽는 `default-csv.txt`도 저장소·서버 전달 파일에 반드시 포함하고 삭제하지 않는다.

준비 결과는 `/opt/mitjip-ingest`에 생성한다. 기존 이미지의 일회성 컨테이너에 적재 CLI와 선택한 CSV만 읽기 전용으로 연결한다. 현재 staging API의 불변 이미지 ID와 DB 호스트·포트·이름을 기준으로 삼고 기존 `.env.runtime`을 읽는다. 비밀번호·OpenAI 키를 작업용 `.env`에 복사하지 않는다. 준비는 Docker 조회와 작업 폴더 생성만 하며 DB 연결·적재·서비스 변경은 없다.

저장소 코드와 기존 이미지의 DB 모델·적재 코드는 호환되어야 한다. 준비 후에는 코드·배포 환경파일·이미지·CSV를 바꾸지 않는다.

## 2. 사전 확인 — DB 읽기만

```bash
cd /opt/mitjip-ingest
docker compose config --quiet
docker compose run --rm --no-deps preview
```

`preview`는 다음 정보를 하나의 JSON으로 출력한다.

- `target_database`: 사용자명·비밀번호를 제외한 DB 호스트·포트·이름. 접속한 DB 이름도 확인한다.
- `files`: 기본 자료와 지정한 추가 자료 **전체**의 파일명·행 수·변경량·기존 버전 재사용 여부·새 임베딩 본문 수.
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

컨테이너 시작 시 `check-job --execute`가 먼저 환경·허용 값·DB 호스트/포트/이름·준비 시 선택한 전체 CSV 목록·해시·RAG 종류를 검사한다. DB URL 쿼리 옵션은 `ssl`만 허용하며, 접속 대상을 덮어쓰는 `database`·`host`·`port` 등은 차단한다. 이어서 읽기 전용 트랜잭션으로 실제 접속 DB 이름을 확인한다. DB 불일치·연결 실패, 작업 목록의 파일 추가·누락·이름 변경이나 선택한 원본의 해시 변경이 있으면 중단하고 `alembic`도 실행하지 않는다. `check-job`은 DB에 연결하므로 DB 접근이 가능해야 하며 테이블이나 적재 데이터는 필요하지 않다. 원본 폴더의 선택하지 않은 파일은 작업 목록에 들어가지 않는다. CLI 각 단계도 동일 조건을 검사한다. `APP_ENV`를 local/test로 바꾸지 않으며 production은 항상 차단한다. 전용 작업 조건이 없는 staging CLI도 기존처럼 차단한다.

`load`는 같은 파일·가공 프로필·임베딩 설정의 스냅샷을 재사용한다. 새 스냅샷은 비활성으로 저장하며 `embed`는 기존 벡터를 재사용하고 미완료분만 처리한다. 마지막 활성화에 성공하기 전에는 기존 활성 자료를 유지한다. 마지막 `--activate`는 선택한 자료의 활성 버전을 전환한다. 정형 자료는 이 작업의 대상이 아니다.

명령 전체가 하나의 DB 트랜잭션은 아니다. 실패해도 이미 완료된 마이그레이션·비활성 적재본·임베딩은 남을 수 있다. 자동 삭제·롤백하지 않는다. `&&` 뒤 단계는 실행하지 않으며, 재시도 전에 원인과 남은 임베딩 비용을 다시 확인한다. 다른 적재나 배포와 동시에 실행하지 않는다.

`uv run --locked`는 기존 prod 가상환경을 그대로 사용하도록 `UV_NO_SYNC=1`·`UV_NO_DEV=1`을 작업 컨테이너에만 설정한다. 이 폴더에서 `up`을 실행하거나 배포 Compose와 합치지 않는다. `.env.runtime` 내용이나 비밀값이 포함될 수 있는 전체 `docker compose config`·`docker inspect` 출력은 공유하지 않는다.

## 예외: 입력 경로 직접 지정

기존 마운트를 자동으로 찾을 수 없을 때만 **이미 CSV가 있는 호스트 폴더**를 지정한다. 별도 입력 폴더를 만들거나 CSV를 복사할 필요는 없다.

```bash
bash deploy/aws/ingest/prepare.sh /실제/기존/CSV/폴더 /opt/mitjip-ingest-new --add-csv sigong_ilji_rag.csv
```

이 예외는 마운트 자동 탐색에 실패했을 때만 사용한다. 작업 폴더가 이미 있다는 이유로 입력 경로를 직접 지정할 필요는 없다. 새 폴더 이름을 썼다면 사전 확인·실행 단계의 `cd`도 그 경로로 맞춘다. 배포 폴더가 기본 `/opt/mitjip`과 다르면 준비 명령에만 `MITJIP_ROOT=/실제/배포/폴더`를 지정한다.
