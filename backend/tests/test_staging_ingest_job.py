"""작업 컨테이너의 경계 검증. DB 연결은 모의하며 OpenAI는 호출하지 않는다."""

import ast
import asyncio
import csv
import io
import json
import os
import shutil
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest
from sqlalchemy.exc import SQLAlchemyError

from app import data_ingest as ingest


@pytest.fixture(scope="session", autouse=True)
def _database():
    yield


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    for name in (
        "DATA_INGEST_STAGING_JOB",
        "DATA_INGEST_ALLOW_WRITE",
        "DATA_INGEST_JOB_MANIFEST",
        "DATA_INGEST_EXPECTED_DB_HOST",
        "DATA_INGEST_EXPECTED_DB_PORT",
        "DATA_INGEST_EXPECTED_DB_NAME",
        "DATA_INGEST_JOB_DIRECTORY",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def readonly_db(monkeypatch):
    session = AsyncMock()
    session.scalar.return_value = "mitjip"

    @asynccontextmanager
    async def session_context():
        yield session

    monkeypatch.setattr(ingest, "SessionLocal", session_context)
    return session


@pytest.fixture
def job(tmp_path, monkeypatch, readonly_db):
    directory = tmp_path / "processed"
    directory.mkdir()
    source = next(
        (ingest.Path(__file__).resolve().parents[2] / "data/processed").glob("04*_rag.csv")
    )
    defaults = Path(__file__).resolve().parents[2] / "deploy/aws/ingest/default-csv.txt"
    for name in defaults.read_text().splitlines():
        (directory / name).write_bytes(source.read_bytes())
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps({p.name: ingest.digest_file(p) for p in directory.glob("*.csv")})
    )
    monkeypatch.setattr(ingest.settings, "app_env", "staging")
    monkeypatch.setattr(
        ingest.settings, "database_url", "postgresql+asyncpg://u:secret@rds:5432/mitjip"
    )
    for name, value in {
        "DATA_INGEST_STAGING_JOB": "1",
        "DATA_INGEST_JOB_MANIFEST": str(manifest),
        "DATA_INGEST_JOB_DIRECTORY": str(directory),
        "DATA_INGEST_EXPECTED_DB_HOST": "rds",
        "DATA_INGEST_EXPECTED_DB_PORT": "5432",
        "DATA_INGEST_EXPECTED_DB_NAME": "mitjip",
    }.items():
        monkeypatch.setenv(name, value)
    return directory


def test_job_check_uses_readonly_connection_and_hides_credentials(job, readonly_db, capsys):
    asyncio.run(ingest.run(ingest.parser().parse_args(["check-job"])))
    output = capsys.readouterr().out
    assert "rds" in output and "mitjip" in output and "11" in output
    assert "secret" not in output and "postgresql+asyncpg" not in output
    assert str(readonly_db.execute.call_args.args[0]) == "SET TRANSACTION READ ONLY"
    assert str(readonly_db.scalar.call_args.args[0]) == "SELECT current_database()"
    readonly_db.commit.assert_not_awaited()


@pytest.mark.parametrize("environment", ["staging", "production"])
@pytest.mark.parametrize(
    "arguments",
    [
        ["load", "--execute"],
        ["embed", "--execute"],
        ["verify", "--require-embeddings", "--activate"],
        ["plan"],
    ],
)
def test_normal_deployed_cli_stays_blocked(monkeypatch, environment, arguments):
    monkeypatch.setattr(ingest.settings, "app_env", environment)
    with pytest.raises(ValueError, match="local/test"):
        asyncio.run(ingest.run(ingest.parser().parse_args(arguments)))


@pytest.mark.parametrize(
    "arguments",
    [
        ["check-job", "--execute"],
        ["load", "--execute"],
        ["embed", "--execute"],
        ["verify", "--require-embeddings", "--activate"],
    ],
)
def test_job_requires_explicit_write_permission(job, arguments):
    with pytest.raises(ValueError, match="실행 허용"):
        asyncio.run(ingest.run(ingest.parser().parse_args(arguments)))


def test_production_cannot_use_job_permission(job, monkeypatch):
    monkeypatch.setattr(ingest.settings, "app_env", "production")
    monkeypatch.setenv("DATA_INGEST_ALLOW_WRITE", "1")
    with pytest.raises(ValueError, match="staging"):
        asyncio.run(ingest.run(ingest.parser().parse_args(["check-job", "--execute"])))


@pytest.mark.parametrize("field", ["HOST", "PORT", "NAME"])
def test_job_rejects_changed_database(job, monkeypatch, field):
    monkeypatch.setenv(f"DATA_INGEST_EXPECTED_DB_{field}", "unexpected")
    with pytest.raises(ValueError, match="DB"):
        asyncio.run(ingest.run(ingest.parser().parse_args(["check-job"])))


@pytest.mark.parametrize("change", ["edit", "missing", "extra", "structured"])
def test_job_rejects_changed_csv_set(job, monkeypatch, change):
    path = next(job.glob("*.csv"))
    if change == "edit":
        path.write_text("changed")
    elif change == "missing":
        path.unlink()
    elif change == "extra":
        (job / "extra.csv").write_bytes(path.read_bytes())
    else:
        source = ingest.Path(__file__).resolve().parents[2] / "data/processed/02_unit_price.csv"
        path.write_bytes(source.read_bytes())
        manifest = ingest.Path(ingest.os.environ["DATA_INGEST_JOB_MANIFEST"])
        manifest.write_text(json.dumps({p.name: ingest.digest_file(p) for p in job.glob("*.csv")}))
    with pytest.raises(ValueError, match="CSV|RAG"):
        asyncio.run(ingest.run(ingest.parser().parse_args(["check-job"])))


def test_job_rejects_unapproved_directory(job, tmp_path):
    with pytest.raises(ValueError, match="경로"):
        asyncio.run(ingest.run(ingest.parser().parse_args(["plan", "--directory", str(tmp_path)])))


def test_job_explicit_write_permission_passes_readonly_check(job, monkeypatch, readonly_db):
    monkeypatch.setenv("DATA_INGEST_ALLOW_WRITE", "1")
    asyncio.run(ingest.run(ingest.parser().parse_args(["check-job", "--execute"])))
    readonly_db.scalar.assert_awaited_once()


@pytest.mark.parametrize(
    "option", ["database=other", "host=other", "port=5434", "user=other", "unknown=1"]
)
def test_job_rejects_url_query_overrides_before_connecting(job, monkeypatch, readonly_db, option):
    monkeypatch.setattr(ingest.settings, "database_url", f"{ingest.settings.database_url}?{option}")
    with pytest.raises(ValueError, match="ssl만 허용"):
        asyncio.run(ingest.run(ingest.parser().parse_args(["check-job"])))
    readonly_db.execute.assert_not_awaited()


def test_job_preserves_ssl_option(job, monkeypatch, readonly_db):
    url = f"{ingest.settings.database_url}?ssl=require"
    monkeypatch.setattr(ingest.settings, "database_url", url)
    asyncio.run(ingest.run(ingest.parser().parse_args(["check-job"])))
    assert ingest.settings.database_url == url
    readonly_db.scalar.assert_awaited_once()


@pytest.mark.parametrize("failure", ["mismatch", "connection"])
def test_job_check_fails_closed_without_exposing_connection_errors(
    job, monkeypatch, readonly_db, capsys, failure
):
    if failure == "mismatch":
        readonly_db.scalar.return_value = "other"
    else:
        readonly_db.execute.side_effect = SQLAlchemyError("secret connection details")
    monkeypatch.setattr(sys, "argv", ["data_ingest", "check-job"])
    assert ingest.main() == 1
    assert "secret" not in capsys.readouterr().err
    readonly_db.commit.assert_not_awaited()


@pytest.mark.parametrize("result", ["mitjip", "other", "connection-error"])
def test_entrypoint_checks_actual_database_before_running_followup_commands(
    job, monkeypatch, tmp_path, result
):
    compose = Path(__file__).resolve().parents[2] / "deploy/aws/ingest/compose.yaml"
    entrypoint_line = next(
        line for line in compose.read_text().splitlines() if "check-job --execute" in line
    )
    entrypoint = ast.literal_eval(entrypoint_line.split("entrypoint:", 1)[1].strip())
    entrypoint = [part.replace("$$", "$") for part in entrypoint]
    # 실제 CLI를 실행하되 SQL 연결 경계만 모의한다. entrypoint 셸은 원문 그대로 쓴다.
    runner = tmp_path / "python"
    runner.write_text(
        f"#!{sys.executable}\n"
        "import asyncio, os, sys\n"
        "from contextlib import asynccontextmanager\n"
        "from unittest.mock import AsyncMock\n"
        "from sqlalchemy.exc import SQLAlchemyError\n"
        "from app import data_ingest as ingest\n"
        "session = AsyncMock()\n"
        f"session.scalar.return_value = {result!r}\n"
        "if session.scalar.return_value == 'connection-error':\n"
        "    session.execute.side_effect = SQLAlchemyError('private details')\n"
        "@asynccontextmanager\n"
        "async def connection():\n"
        "    yield session\n"
        "ingest.SessionLocal = connection\n"
        "sys.argv = [sys.argv[2], *sys.argv[3:]]\n"
        "raise SystemExit(ingest.main())\n"
    )
    runner.chmod(0o700)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    monkeypatch.setenv("PYTHONPATH", str(Path(ingest.__file__).resolve().parents[1]))
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("DATABASE_URL", ingest.settings.database_url)
    monkeypatch.setenv("DATA_INGEST_ALLOW_WRITE", "1")
    marker = tmp_path / "steps"
    completed = subprocess.run(
        [
            *entrypoint,
            "sh",
            "-ec",
            'for step in migration load embed verify; do echo "$step" >> "$1"; done',
            "followup",
            str(marker),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result == "mitjip":
        assert completed.returncode == 0, completed.stderr
        assert marker.read_text().splitlines() == ["migration", "load", "embed", "verify"]
    else:
        assert completed.returncode != 0
        assert not marker.exists()
        assert "private details" not in completed.stderr


@pytest.mark.parametrize(
    "arguments,called",
    [
        (["plan"], None),
        (["load", "--execute"], "load_dataset"),
        (["embed", "--execute"], "embed_versions"),
        (["verify", "--require-embeddings", "--activate"], "activate_versions"),
    ],
)
def test_job_routes_to_existing_operations_with_readonly_plan(job, monkeypatch, arguments, called):
    monkeypatch.setenv("DATA_INGEST_ALLOW_WRITE", "1")
    session = AsyncMock()
    session.scalar.return_value = "mitjip"

    @asynccontextmanager
    async def session_context(*args):
        yield session

    monkeypatch.setattr(ingest, "SessionLocal", session_context)
    monkeypatch.setattr(ingest, "execution_lock", session_context)
    monkeypatch.setattr(ingest.rag, "token_counter", lambda: lambda _: 1)
    monkeypatch.setattr(ingest, "plan", AsyncMock(return_value={"files": []}))
    monkeypatch.setattr(ingest, "verify", AsyncMock(return_value=[]))
    monkeypatch.setattr(ingest, "matching_version", AsyncMock(return_value=object()))
    monkeypatch.setattr(ingest, "assert_snapshot", AsyncMock())
    operations = {}
    for name in ("load_dataset", "activate_versions", "embed_versions"):
        mock = AsyncMock(return_value=[])
        monkeypatch.setattr(ingest.rag if name == "embed_versions" else ingest, name, mock)
        operations[name] = mock
    asyncio.run(
        ingest.run(ingest.parser().parse_args([*arguments, "--directory", str(job), "--json"]))
    )
    assert str(session.execute.call_args_list[0].args[0]) == "SET TRANSACTION READ ONLY"
    for name, mock in operations.items():
        assert mock.await_count == (11 if name == called == "load_dataset" else int(name == called))


@pytest.fixture
def prepared_job(job, tmp_path, monkeypatch, request):
    root = tmp_path / "runtime"
    root.mkdir()
    (root / ".env.release").write_text("API_IMAGE=unused\n")
    (root / ".env.runtime").write_text(
        "APP_ENV=staging\nDATABASE_URL=postgresql+asyncpg://u:secret@rds:5432/mitjip\n"
    )
    (root / "compose.deploy.yaml").write_text("original deployment")
    binaries = tmp_path / "bin"
    binaries.mkdir()
    docker = binaries / "docker"
    docker.write_text(
        f"#!{sys.executable}\n"
        "import os,sys\n"
        "print(os.environ['MOCK_CONTAINER'] if sys.argv[1] == 'inspect' else 'container')\n"
    )
    docker.chmod(0o755)
    monkeypatch.setenv("PATH", f"{binaries}:{os.environ['PATH']}")
    monkeypatch.setenv("MITJIP_ROOT", str(root))
    monkeypatch.setenv(
        "MOCK_CONTAINER",
        json.dumps(
            [
                {
                    "State": {"Running": True},
                    "Image": "sha256:fixture",
                    "Config": {
                        "Env": [
                            "APP_ENV=staging",
                            "DATABASE_URL=postgresql+asyncpg://u:secret@rds:5432/mitjip",
                        ]
                    },
                    "Mounts": [
                        {"Type": "bind", "Destination": "/data/processed", "Source": str(job)}
                    ],
                }
            ]
        ),
    )
    target = tmp_path / "work"
    script = Path(__file__).resolve().parents[2] / "deploy/aws/ingest/prepare.sh"
    extra_names = [f"extra_{index}.csv" for index in range(getattr(request, "param", 0))]
    original = next(job.glob("*.csv")).read_bytes()
    for name in [*extra_names, "unselected.csv"]:
        (job / name).write_bytes(original)
    for index, name in enumerate(extra_names):
        rows = list(csv.DictReader(io.StringIO(original.decode("utf-8-sig"))))
        rows[0]["content"] += f" 추가 본문 {index}"
        with (job / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    additions = [arg for name in extra_names for arg in ("--add-csv", name)]
    result = subprocess.run(
        ["bash", str(script), "", str(target), *additions],
        check=False,
        capture_output=True,
        text=True,
    )
    return target, result, root


def test_prepare_reuses_csv_and_keeps_runtime_unchanged(prepared_job, job):
    target, result, root = prepared_job
    assert result.returncode == 0, result.stderr
    assert "secret" not in result.stdout + result.stderr + (target / ".env").read_text()
    assert "INGEST_EXECUTE" not in (target / ".env").read_text()
    selected = target / "data/processed"
    assert selected.is_dir() and not selected.is_symlink()
    assert selected.stat().st_mode & 0o555 == 0o555
    assert {p.name for p in selected.glob("*.csv")} == set(
        json.loads((target / "manifest.json").read_text())
    )
    assert all(p.readlink() == Path("/run/ingest/csv-source") / p.name for p in selected.iterdir())
    assert str(job) in (target / ".env").read_text()
    assert (target / "manifest.json").stat().st_mode & 0o444 == 0o444
    assert len(json.loads((target / "manifest.json").read_text())) == 11
    assert (root / "compose.deploy.yaml").read_text() == "original deployment"
    assert "secret" in (root / ".env.runtime").read_text()


def test_generated_compose_is_isolated_and_requires_opt_in(prepared_job, monkeypatch):
    target, result, _ = prepared_job
    assert result.returncode == 0, result.stderr
    docker = shutil.which("docker", path=os.defpath)
    if not docker:
        pytest.skip("Docker Compose 실행 파일 없음")
    for name in ("COMPOSE_FILE", "COMPOSE_PROJECT_NAME", "INGEST_EXECUTE"):
        monkeypatch.delenv(name, raising=False)
    config = subprocess.run(
        [docker, "compose", "config", "--format", "json"],
        check=False,
        cwd=target,
        capture_output=True,
        text=True,
    )
    assert config.returncode == 0, config.stderr
    compose = json.loads(config.stdout)
    assert compose["name"] == "mitjip-staging-ingest"
    assert set(compose["services"]) == {"api", "preview"}
    api, preview = compose["services"]["api"], compose["services"]["preview"]
    assert api["environment"]["APP_ENV"] == "staging"
    assert api["environment"]["DATA_INGEST_ALLOW_WRITE"] == "0"
    assert preview["environment"]["OPENAI_API_KEY"] == ""
    assert preview["environment"]["DATA_INGEST_ALLOW_WRITE"] == "0"
    assert api["environment"]["UV_NO_SYNC"] == "1"
    assert "check-job --execute" in api["entrypoint"][2]
    assert 'exec "$$@"' in api["entrypoint"][2]
    assert all(mount["read_only"] for mount in api["volumes"])
    assert not api.get("depends_on") and not api.get("ports")
    assert any(m["target"] == "/run/ingest/csv-source" for m in api["volumes"])


@pytest.mark.parametrize("prepared_job", [0, 1, 3], indirect=True)
def test_prepare_and_preview_selected_files_and_cost(prepared_job, job, monkeypatch, capsys):
    target, result, _ = prepared_job
    assert result.returncode == 0, result.stderr
    manifest = json.loads((target / "manifest.json").read_text())
    defaults = Path(__file__).resolve().parents[2] / "deploy/aws/ingest/default-csv.txt"
    assert set(defaults.read_text().splitlines()) <= manifest.keys()
    assert "unselected.csv" not in manifest
    assert set(manifest) == {p.name for p in (target / "data/processed").iterdir()}
    # 호스트 테스트에서는 컨테이너의 원본 bind mount를 같은 파일로 연결해 모의한다.
    selected = target / "data/processed"
    for path in selected.iterdir():
        path.unlink()
        path.symlink_to(job / path.name)
    monkeypatch.setenv("DATA_INGEST_JOB_DIRECTORY", str(selected))
    monkeypatch.setenv("DATA_INGEST_JOB_MANIFEST", str(target / "manifest.json"))
    monkeypatch.setenv("DATA_INGEST_ALLOW_WRITE", "1")
    asyncio.run(ingest.run(ingest.parser().parse_args(["check-job", "--execute"])))
    assert json.loads(capsys.readouterr().out)["csv_count"] == len(manifest)
    session = AsyncMock()
    session.scalar.side_effect = lambda sql: (
        "mitjip" if str(sql) == "SELECT current_database()" else None
    )
    session.scalars.return_value = Mock(all=Mock(return_value=[]))

    @asynccontextmanager
    async def readonly_session():
        yield session

    monkeypatch.setattr(ingest, "SessionLocal", readonly_session)
    monkeypatch.setattr(ingest.rag, "token_counter", lambda: lambda _: 10)
    asyncio.run(
        ingest.run(ingest.parser().parse_args(["plan", "--directory", str(selected), "--json"]))
    )
    report = json.loads(capsys.readouterr().out)
    assert {f["file"] for f in report["files"]} == set(manifest)
    unique_content = {
        row["content_hash"]
        for path in selected.glob("*.csv")
        for row in ingest.records(path, "knowledge")
    }
    assert report["embedding_unique_inputs"] == len(unique_content)
    assert report["estimated_input_tokens"] == 10 * len(unique_content)
    expected = (
        ingest.rag.PRICES[report["embedding_model"]] * report["estimated_input_tokens"] / 1_000_000
    )
    assert report["estimated_usd"] == str(expected)
    assert str(session.execute.call_args_list[0].args[0]) == "SET TRANSACTION READ ONLY"


@pytest.mark.parametrize("prepared_job", [1, 3], indirect=True)
@pytest.mark.parametrize("change", ["edit", "missing", "extra", "rename", "source_missing"])
def test_additional_csv_changes_block_before_execution(prepared_job, job, monkeypatch, change):
    target, result, _ = prepared_job
    assert result.returncode == 0, result.stderr
    selected = target / "data/processed"
    for path in selected.iterdir():
        path.unlink()
        path.symlink_to(job / path.name)
    if change == "edit":
        (job / "extra_0.csv").write_text("changed")
    elif change == "missing":
        (selected / "extra_0.csv").unlink()
    elif change == "source_missing":
        (job / "extra_0.csv").unlink()
    elif change == "rename":
        (selected / "extra_0.csv").rename(selected / "renamed.csv")
    else:
        (selected / "added_later.csv").write_bytes(next(job.glob("*.csv")).read_bytes())
    monkeypatch.setenv("DATA_INGEST_JOB_DIRECTORY", str(selected))
    monkeypatch.setenv("DATA_INGEST_JOB_MANIFEST", str(target / "manifest.json"))
    monkeypatch.setenv("DATA_INGEST_ALLOW_WRITE", "1")
    monkeypatch.setattr(sys, "argv", ["data_ingest", "check-job", "--execute"])
    assert ingest.main() == 1


def test_job_rejects_empty_manifest_and_directory(job, monkeypatch):
    for path in job.iterdir():
        path.unlink()
    Path(os.environ["DATA_INGEST_JOB_MANIFEST"]).write_text("{}")
    with pytest.raises(ValueError, match="목록·해시"):
        asyncio.run(ingest.run(ingest.parser().parse_args(["check-job"])))


def test_document_preserves_original_ingest_command():
    original = r"""docker compose run --rm --no-deps -v ./data/processed:/data/processed:ro api uv run --locked sh -c '\
alembic upgrade head &&\
python -m app.data_ingest load --directory /data/processed --execute &&\
python -m app.data_ingest embed --directory /data/processed --execute &&\
python -m app.data_ingest verify --directory /data/processed --require-embeddings --activate\
'"""
    readme = Path(__file__).resolve().parents[2] / "deploy/aws/ingest/README.md"
    assert original in readme.read_text()
