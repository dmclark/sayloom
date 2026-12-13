"""Managed safety storage against synthetic private roots and an injected clock."""

import json
import plistlib
import sqlite3
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from test_prepared_corrections import approval, mapping

from local_text.app import create_app
from local_text.database import SCHEMA_REVISION, ApplicationDatabase
from local_text.managed_backups import (
    MAINTENANCE_LABEL,
    SafetyError,
    SafetyStore,
    require_maintenance,
    retention_days,
    run_maintenance,
    write_json,
)
from local_text.personal_corrections import PersonalCorrectionNotFoundError, PersonalCorrectionStore


def test_deletion_intent_survives_reopen_and_requires_authoritative_reconciliation(tmp_path):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    store = SafetyStore(tmp_path / "safety", clock=lambda: now)
    entry = str(uuid4())
    with store.operation(create=True) as operation:
        assert operation.checkpoint == 0
        intent = operation.prepare(entry_ids=[entry], generation_floor=7)
    with store.operation() as operation:
        with pytest.raises(SafetyError, match="pending"):
            operation.committed_since(0)
        operation.reconcile(
            lambda record: 7 if record["operation_id"] == intent["operation_id"] else None
        )
        assert operation.checkpoint == 1
        assert operation.generation_floor == 7
        assert operation.committed_since(0)[0]["entry_ids"] == [entry]
    with store.operation() as operation:
        rolled_back = operation.prepare(alias_ids=[str(uuid4())], generation_floor=8)
        operation.reconcile(lambda record: None)
        assert operation.checkpoint == 2
        assert operation.generation_floor == 7
        assert len(operation.committed_since(0)) == 1
        assert rolled_back["operation_id"] != intent["operation_id"]


def test_operation_lock_refuses_concurrent_writer_and_missing_state(tmp_path):
    store = SafetyStore(tmp_path / "safety")
    with pytest.raises(SafetyError, match="missing"):
        with store.operation():
            pass
    with store.operation(create=True):
        with pytest.raises(SafetyError, match="active"):
            with SafetyStore(store.root).operation():
                pass
    assert store.root.stat().st_mode & 0o777 == 0o700
    assert all(path.stat().st_mode & 0o777 == 0o600 for path in store.root.iterdir())


def test_snapshot_deadline_blocks_restore_before_unlink_and_bounds_journal_compaction(tmp_path):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    database = tmp_path / "state.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.executescript(
            "CREATE TABLE alembic_version(version_num TEXT);"
            "INSERT INTO alembic_version VALUES ('synthetic');"
        )
    store = SafetyStore.for_database(database, clock=lambda: now)
    with store.operation(create=True) as operation:
        backup = operation.capture_database(database, days=2)
        intent = operation.prepare(entry_ids=[str(uuid4())], generation_floor=4)
        operation.finalize(intent["operation_id"], 4)
        operation.compact()
        assert len(operation.committed_since(0)) == 1
        assert operation.snapshot(backup)["expires_utc"] == "2026-01-03T00:00:00+00:00"
    now += timedelta(days=2)
    assert backup.exists()
    with store.operation() as operation:
        with pytest.raises(SafetyError, match="expired"):
            operation.snapshot(backup)
        operation.compact()
        assert len(operation.committed_since(0)) == 1  # overdue is not removed
        assert operation.expire() == 1
        assert not backup.exists()
        operation.compact()
        with pytest.raises(SafetyError, match="coverage"):
            operation.committed_since(0)
        assert operation.generation_floor == 4


@pytest.mark.parametrize("value", ["", "0", "-1", "1.5", "garbage", "9" * 500])
def test_invalid_retention_is_rejected(value):
    with pytest.raises(SafetyError, match="retention"):
        retention_days(
            {"LOCAL_TEXT_MANAGED_BACKUP_RETENTION_DAYS": value}, datetime(2026, 1, 1, tzinfo=UTC)
        )


@pytest.mark.parametrize("damaged", [False, True])
def test_real_staged_restore_reuses_cascade_and_preserves_two_unrelated_entries(
    initialized_settings, damaged
):
    database = ApplicationDatabase(initialized_settings.database_path)
    safety_store = SafetyStore.for_database(database.path)
    with TestClient(create_app(initialized_settings)) as client:
        instance = client.get("/api/personal-corrections").json()["application_instance_id"]
        payload = approval(
            instance,
            original_text="umber tan grey",
            mappings=[
                mapping(),
                mapping("tan", "teal", start=6),
                mapping("grey", "green", start=10),
            ],
        )
        saved = client.post("/api/personal-corrections/episodes", json=payload)
        assert saved.status_code == 201
        target, survivor, other = saved.json()["approval"]["mappings"]
        independent = approval(
            instance,
            original_text="tan grey",
            mappings=[mapping("tan", "teal"), mapping("grey", "green", start=4)],
        )
        assert (
            client.post("/api/personal-corrections/episodes", json=independent).status_code == 201
        )
        with safety_store.operation(create=True) as safety:
            backup = safety.capture_database(database.path, days=30)
        path = "/api/personal-corrections/entries/" + target["entry_id"]
        conditions = {"expected_revision": 1, "expected_authorization_generation": 0}
        preview = client.post(path + "/deletion-preview", json=conditions)
        assert preview.status_code == 200
        response = client.request(
            "DELETE",
            path,
            json={
                **conditions,
                "graph_fingerprint": preview.json()["graph_fingerprint"],
            },
        )
        assert response.status_code == 200
        assert response.json()["authorization_generation"] == 1
    if damaged:
        database.path.write_bytes(b"synthetic damaged SQLite")
    with safety_store.operation() as safety:
        safety.restore_database(backup, database.path, expected_revision=SCHEMA_REVISION)
        assert safety.generation_floor == 2
    restored = PersonalCorrectionStore(ApplicationDatabase(database.path))
    assert restored.application_instance_id != instance
    assert {entry.id for entry in restored.read().entries} == {
        survivor["entry_id"],
        other["entry_id"],
    }
    assert restored.read().authorization_generation == 2
    with pytest.raises(PersonalCorrectionNotFoundError):
        restored.approval_detail(payload["approval_id"])
    assert restored.approval_detail(independent["approval_id"])["approval"]["original_text"] == (
        "tan grey"
    )
    with TestClient(create_app(initialized_settings)) as client:
        exported = client.get("/api/personal-corrections/export").json()["profile"]
        assert [episode["approval_id"] for episode in exported["episodes"]] == [
            independent["approval_id"]
        ]
        assert (
            client.get("/api/personal-corrections/episodes/" + payload["approval_id"]).status_code
            == 404
        )
        retry = client.post("/api/personal-corrections/episodes", json=payload)
        assert retry.status_code == 409
        assert retry.json()["detail"]["code"] == "authorization_changed"


def test_maintenance_catches_up_while_app_stopped_and_reports_failed_unlink(tmp_path, monkeypatch):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    database = tmp_path / "state.sqlite3"
    config = tmp_path / "configuration"
    config.write_text("synthetic configuration")
    safety_store = SafetyStore.for_database(database, clock=lambda: now)
    with safety_store.operation(create=True) as safety:
        backup = safety.capture_files([config], days=1)[0]
        lineage = safety.lineage_id
    registry = tmp_path / "registry.json"
    write_json(registry, {"version": 1, "states": [{
        "root": str(safety_store.root), "database": str(database), "lineage_id": lineage,
    }]})
    # No database or app process is necessary to expire registered content.
    assert not database.exists()
    now += timedelta(days=3)
    original = Path.unlink

    def denied(path, *args, **kwargs):
        if path == backup:
            raise PermissionError("synthetic unlink failure")
        return original(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "unlink", denied)
        with pytest.raises(SafetyError, match="maintenance failed"):
            run_maintenance(registry, clock=lambda: now)
    assert backup.exists()
    status = json.loads((safety_store.root / "maintenance-status.json").read_text())
    assert status["success"] is False
    assert run_maintenance(registry, clock=lambda: now)["removed"] == 1
    assert not backup.exists()
    assert "synthetic configuration" not in (safety_store.root / "safety.json").read_text()


def test_selected_maintenance_expires_only_exact_registration(tmp_path):
    now = datetime.now(UTC) - timedelta(days=3)
    config = tmp_path / "configuration"
    config.write_text("synthetic configuration")
    states, backups = [], []
    for name in ("selected", "unrelated"):
        database = tmp_path / f"{name}.sqlite3"
        store = SafetyStore.for_database(database, clock=lambda: now)
        with store.operation(create=True) as safety:
            backups.append(safety.capture_files([config], days=1)[0])
            states.append({
                "root": str(store.root), "database": str(database),
                "lineage_id": safety.lineage_id,
            })
    registry = tmp_path / "registry.json"
    write_json(registry, {"version": 1, "states": states})
    unrelated_root = Path(states[1]["root"])
    original = (unrelated_root / "safety.json").read_bytes()
    now += timedelta(days=2)
    with pytest.raises(SafetyError, match="exact maintenance registration"):
        run_maintenance(registry, database=tmp_path / "unknown.sqlite3", clock=lambda: now)
    result = run_maintenance(
        registry, database=Path(states[0]["database"]), clock=lambda: now
    )
    assert result == {"removed": 1, "states": 1, "failed_state_ids": []}
    assert not backups[0].exists()
    assert backups[1].exists()
    repository = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, str(repository / "scripts/managed-backup-maintenance.py"),
         "--root", str(tmp_path), "run", "--database", states[0]["database"]],
        cwd=repository, capture_output=True, text=True, check=True,
    )
    assert json.loads(result.stdout) == {"removed": 0, "states": 1, "failed_state_ids": []}
    assert backups[1].exists()
    assert (unrelated_root / "safety.json").read_bytes() == original
    assert not (unrelated_root / "maintenance-status.json").exists()
    # The hourly/default operation retains its existing all-state scope.
    assert run_maintenance(registry)["removed"] == 1
    assert not backups[1].exists()


def test_readiness_requires_healthy_hourly_agent_and_recent_success(tmp_path, monkeypatch):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    monkeypatch.setenv("HOME", str(tmp_path))
    database = tmp_path / "state.sqlite3"
    root = tmp_path / "maintenance"
    root.mkdir(mode=0o700)
    store = SafetyStore.for_database(database, clock=lambda: now)
    with store.operation(create=True) as safety:
        lineage = safety.lineage_id
    write_json(root / "registry.json", {"version": 1, "states": [{
        "root": str(store.root), "database": str(database), "lineage_id": lineage,
    }]})
    for name in ("maintenance.py", "managed_backups.py", "correction_deletion.py"):
        (root / name).write_text("synthetic pinned module")
        (root / name).chmod(0o600)
    plist = tmp_path / "Library/LaunchAgents" / f"{MAINTENANCE_LABEL}.plist"
    plist.parent.mkdir(parents=True)
    arguments = [sys.executable, str(root / "maintenance.py"), "--root", str(root), "run"]
    plist.write_bytes(plistlib.dumps({
        "Label": MAINTENANCE_LABEL, "ProgramArguments": arguments,
        "RunAtLoad": True, "StartInterval": 3600,
    }))
    plist.chmod(0o600)
    run_maintenance(root / "registry.json", clock=lambda: now)
    require_maintenance(
        database, root=root, clock=lambda: now, probe=lambda args: args == arguments
    )
    with pytest.raises(SafetyError, match="agent"):
        require_maintenance(database, root=root, clock=lambda: now, probe=lambda args: False)
    now += timedelta(seconds=3601)
    with pytest.raises(SafetyError, match="unhealthy"):
        require_maintenance(database, root=root, clock=lambda: now, probe=lambda args: True)


def test_clock_rollback_missing_journal_foreign_lineage_and_unknown_copy_refuse(tmp_path):
    now = datetime(2026, 1, 2, tzinfo=UTC)
    store = SafetyStore(tmp_path / "safety", clock=lambda: now)
    with store.operation(create=True) as safety:
        with pytest.raises(SafetyError, match="foreign"):
            safety.committed_since(0, lineage_id=str(uuid4()))
        with pytest.raises(SafetyError, match="unregistered"):
            safety.snapshot(tmp_path / "unknown-copy.sqlite3")
    now -= timedelta(seconds=1)
    with pytest.raises(SafetyError, match="clock rollback"):
        with store.operation():
            pass
    now += timedelta(seconds=1)
    (store.root / "safety.json").unlink()
    with pytest.raises(SafetyError, match="missing safety journal"):
        with store.operation(create=True):
            pass


@pytest.mark.parametrize("failed", [False, True])
def test_rehearsal_is_private_and_removed_without_changing_source_deadline(tmp_path, failed):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    database = tmp_path / "state.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.executescript(
            "CREATE TABLE alembic_version(version_num TEXT);"
            "INSERT INTO alembic_version VALUES ('synthetic');"
        )
    store = SafetyStore.for_database(database, clock=lambda: now)
    with store.operation(create=True) as safety:
        backup = safety.capture_database(database, days=2)
        original = safety.snapshot(backup)
    now += timedelta(days=1)
    with store.operation() as safety:
        try:
            with safety.rehearsal(backup) as stage:
                assert stage.parent == store.root
                assert stage.stat().st_mode & 0o777 == 0o600
                with sqlite3.connect(stage) as connection:
                    connection.execute("UPDATE alembic_version SET version_num = 'candidate'")
                if failed:
                    raise RuntimeError("synthetic migration refusal")
        except RuntimeError as exc:
            assert failed and str(exc) == "synthetic migration refusal"
        assert not stage.exists()
        assert safety.snapshot(backup) == original
        with sqlite3.connect(backup) as connection:
            assert connection.execute("SELECT version_num FROM alembic_version").fetchone() == (
                "synthetic",
            )


def test_interrupted_rehearsal_and_sqlite_sidecars_are_cleaned_while_source_remains(tmp_path):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    database = tmp_path / "state.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.executescript(
            "CREATE TABLE alembic_version(version_num TEXT);"
            "INSERT INTO alembic_version VALUES ('synthetic');"
        )
    store = SafetyStore.for_database(database, clock=lambda: now)
    with store.operation(create=True) as safety:
        backup = safety.capture_database(database, days=2)
        lineage = safety.lineage_id
    interrupted = subprocess.run(
        [sys.executable, "-c", """
import os, sqlite3, sys
from datetime import datetime
from pathlib import Path
from local_text.managed_backups import SafetyStore
store = SafetyStore.for_database(
    Path(sys.argv[1]), clock=lambda: datetime.fromisoformat(sys.argv[3])
)
with store.operation() as safety:
    with safety.rehearsal(Path(sys.argv[2])) as stage:
        connection = sqlite3.connect(stage)
        connection.execute('PRAGMA journal_mode=WAL')
        connection.execute("UPDATE alembic_version SET version_num = 'candidate'")
        connection.commit()
        print(stage, flush=True)
        os._exit(23)
""", str(database), str(backup), now.isoformat()],
        text=True, capture_output=True,
    )
    assert interrupted.returncode == 23, interrupted.stderr
    stage = Path(interrupted.stdout.strip())
    assert stage.is_file() and Path(str(stage) + "-wal").is_file()
    with store.operation() as safety:
        with pytest.raises(SafetyError, match="incomplete"):
            safety.snapshot(stage)
    registry = tmp_path / "registry.json"
    write_json(registry, {"version": 1, "states": [{
        "root": str(store.root), "database": str(database), "lineage_id": lineage,
    }]})
    assert run_maintenance(registry, clock=lambda: now)["removed"] == 1
    assert not any(Path(str(stage) + suffix).exists() for suffix in ("", "-wal", "-shm"))
    with store.operation() as safety:
        assert safety.snapshot(backup)["expires_utc"] == "2026-01-03T00:00:00+00:00"
