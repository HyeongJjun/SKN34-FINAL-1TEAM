#!/usr/bin/env bash
# EC2의 기존 이미지·설정·CSV를 읽어 별도 작업 폴더만 만든다.
set -Eeuo pipefail
umask 077

if [[ "${1:-}" == "--help" ]]; then
  echo "사용법: bash prepare.sh [기존_CSV_폴더] [새_작업_폴더] [--add-csv 파일명 ...]"
  echo "CSV 경로 생략 시 실행 중인 API의 /data/processed bind mount를 찾는다."
  exit 0
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
python3 - "$SCRIPT_DIR" "${MITJIP_ROOT:-/opt/mitjip}" "$@" <<'PY'
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

script, runtime, *arguments = sys.argv[1:]
parser = argparse.ArgumentParser(description="기본 RAG 자료와 지정한 추가 CSV로 작업 폴더 준비")
parser.add_argument("csv_directory", nargs="?", default="")
parser.add_argument("destination", nargs="?", default="/opt/mitjip-ingest")
parser.add_argument("--add-csv", action="append", default=[], metavar="파일명")
args = parser.parse_args(arguments)
supplied_csv = args.csv_directory
script, destination, runtime = Path(script), Path(args.destination).resolve(), Path(runtime).resolve()

def docker(*arguments):
    return subprocess.check_output(["docker", *arguments], text=True, stderr=subprocess.DEVNULL).strip()

try:
    # 현재 실행 중인 API의 불변 image ID와 실제 환경을 기준으로 삼는다.
    container_id = docker(
        "compose", "--env-file", str(runtime / ".env.release"),
        "-f", str(runtime / "compose.deploy.yaml"), "ps", "-q", "api",
    )
    if not container_id or "\n" in container_id:
        raise ValueError("실행 중인 API 하나를 확인할 수 없어요")
    container = json.loads(docker("inspect", container_id))[0]
    if not container["State"]["Running"]:
        raise ValueError("API가 실행 중이 아니에요")
    environment = dict(item.split("=", 1) for item in container["Config"]["Env"] if "=" in item)
    if environment.get("APP_ENV") != "staging":
        raise ValueError("staging API만 작업 대상으로 준비할 수 있어요")
    url = urlsplit(environment["DATABASE_URL"])
    if url.scheme != "postgresql+asyncpg" or not url.hostname or not url.path.strip("/"):
        raise ValueError("지원하는 PostgreSQL DB 대상을 확인할 수 없어요")
    if not supplied_csv:
        mounts = [m for m in container["Mounts"] if m["Destination"] == "/data/processed" and m["Type"] == "bind"]
        if len(mounts) != 1:
            raise ValueError("기존 RAG CSV 호스트 폴더를 첫 번째 인자로 지정해 주세요")
        supplied_csv = mounts[0]["Source"]
    source = Path(supplied_csv).resolve(strict=True)
    defaults = (script / "default-csv.txt").read_text(encoding="utf-8").splitlines()
    names = sorted(set(defaults) | set(args.add_csv))
    if not names or any(
        not name or Path(name).name != name or not name.endswith(".csv") or "\\" in name
        for name in names
    ):
        raise ValueError("추가 CSV는 기존 폴더 안의 파일명으로만 지정해 주세요")
    paths = [source / name for name in names]
    manifest = {}
    for path in paths:
        with path.open("rb") as stream:
            digest = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
            manifest[path.name] = digest.hexdigest()
    if not (runtime / ".env.runtime").is_file():
        raise ValueError("기존 .env.runtime 파일이 없어요")
    if destination.exists():
        raise ValueError("새 작업 폴더를 지정해 주세요. 기존 작업 폴더는 덮어쓰지 않아요")
    values = {
        "INGEST_API_IMAGE": container["Image"],
        "INGEST_RUNTIME_ENV": str(runtime / ".env.runtime"),
        "INGEST_CLI_SOURCE": str(script.parents[2] / "backend/app/data_ingest.py"),
        "INGEST_CSV_SOURCE": str(source),
        "INGEST_DB_HOST": url.hostname,
        "INGEST_DB_PORT": str(url.port or 5432),
        "INGEST_DB_NAME": url.path.lstrip("/"),
    }
    if any(any(c in value for c in "\n\r\\'") for value in values.values()):
        raise ValueError("작업 경로·DB 식별자에 지원하지 않는 문자가 있어요")
    destination.mkdir(mode=0o700, parents=True)
    (destination / "data").mkdir()
    selected = destination / "data/processed"
    selected.mkdir(mode=0o755)
    selected.chmod(0o755)  # umask 077이어도 컨테이너의 app 사용자가 목록을 읽게 한다.
    for path in paths:
        # 원본은 복사하지 않고 컨테이너의 고정 마운트 경로에서 읽는다.
        (selected / path.name).symlink_to(Path("/run/ingest/csv-source") / path.name)
    shutil.copyfile(script / "compose.yaml", destination / "compose.yaml")
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    # 이미지의 app 사용자(uid 10001)도 공개 파일명·해시 목록을 읽을 수 있어야 한다.
    (destination / "manifest.json").chmod(0o644)
    (destination / ".env").write_text(
        "".join(f"{key}='{value}'\n" for key, value in values.items()), encoding="utf-8",
    )
    print(f"작업 폴더: {destination}")
    print(f"DB 대상: {url.hostname}:{url.port or 5432}/{url.path.lstrip('/')}")
    print(f"CSV 재사용 경로: {source}")
    for name, digest in manifest.items():
        print(f"  {name}  SHA-256={digest}")
    print("DB 연결·적재·이미지 빌드·서비스 변경 없음. 다음: 작업 폴더에서 docker compose run --rm --no-deps preview")
except (OSError, ValueError, KeyError, IndexError, subprocess.CalledProcessError):
    # inspect 결과와 예외 원문에는 DB 비밀번호 등 비밀값이 포함될 수 있다.
    print("준비 실패: staging API, 기본·추가 CSV 파일명, 새 작업 폴더와 경로 권한을 확인해 주세요.", file=sys.stderr)
    sys.exit(1)
PY
