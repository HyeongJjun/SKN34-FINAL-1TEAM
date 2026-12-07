"""작업 컨테이너의 경계 검증. DB·Docker·OpenAI 연결은 하지 않는다."""

import asyncio
import json
import os
import shutil
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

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
def job(tmp_path, monkeypatch):
    directory = tmp_path / "processed"
    directory.mkdir()
    source = next(
        (ingest.Path(__file__).resolve().parents[2] / "data/processed").glob("04*_rag.csv")
    )
    for index in range(11):
        (directory / f"{index:02}_rag.csv").write_bytes(source.read_bytes())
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


def test_job_check_is_offline_and_does_not_print_credentials(job, capsys):
    asyncio.run(ingest.run(ingest.parser().parse_args(["check-job"])))
    output = capsys.readouterr().out
    assert "rds" in output and "mitjip" in output and "11" in output
    assert "secret" not in output and "postgresql+asyncpg" not in output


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


def test_job_explicit_write_permission_passes_offline_check(job, monkeypatch):
    monkeypatch.setenv("DATA_INGEST_ALLOW_WRITE", "1")
    asyncio.run(ingest.run(ingest.parser().parse_args(["check-job", "--execute"])))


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
def prepared_job(job, tmp_path, monkeypatch):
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
    result = subprocess.run(
        ["bash", str(script), "", str(target)], check=False, capture_output=True, text=True
    )
    return target, result, root


def test_prepare_reuses_csv_and_keeps_runtime_unchanged(prepared_job, job):
    target, result, root = prepared_job
    assert result.returncode == 0, result.stderr
    assert "secret" not in result.stdout + result.stderr + (target / ".env").read_text()
    assert "INGEST_EXECUTE" not in (target / ".env").read_text()
    assert (target / "data/processed").resolve() == job.resolve()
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


def test_document_preserves_original_ingest_command():
    original = r"""docker compose run --rm --no-deps -v ./data/processed:/data/processed:ro api uv run --locked sh -c '\
alembic upgrade head &&\
python -m app.data_ingest load --directory /data/processed --execute &&\
python -m app.data_ingest embed --directory /data/processed --execute &&\
python -m app.data_ingest verify --directory /data/processed --require-embeddings --activate\
'"""
    readme = Path(__file__).resolve().parents[2] / "deploy/aws/ingest/README.md"
    assert original in readme.read_text()
