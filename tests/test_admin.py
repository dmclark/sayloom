import fcntl
import hashlib
import importlib.util
import json
import os
import plistlib
import signal
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType
from uuid import uuid4

import pytest
from managed_backup_fixtures import prepare_maintenance

from local_text.managed_backups import SafetyStore

REPOSITORY_ROOT = Path(__file__).parent.parent


def unused_port() -> int:
    with socket.socket() as candidate:
        candidate.bind(("127.0.0.1", 0))
        return candidate.getsockname()[1]


def run_admin(
    database_path: Path,
    *arguments: str,
) -> subprocess.CompletedProcess[str]:
    environment = {**os.environ, "LOCAL_TEXT_DATABASE_PATH": str(database_path)}
    return subprocess.run(
        ["uv", "run", "python", "-m", "local_text.admin", *arguments],
        cwd=REPOSITORY_ROOT,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
    )


def run_dev(
    state_root: Path,
    *arguments: str,
    environment: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    isolated_environment = dict(environment or os.environ)
    if environment is None or isolated_environment.get("HOME") == os.environ.get("HOME"):
        isolated_environment["HOME"] = str(state_root.parent / "synthetic-home")
    return subprocess.run(
        [
            str(REPOSITORY_ROOT / "scripts/dev.py"),
            "--state-root",
            str(state_root),
            *arguments,
        ],
        cwd=REPOSITORY_ROOT,
        env=isolated_environment,
        text=True,
        capture_output=True,
        check=False,
    )


def write_foreign_state(
    state_root: Path,
    *,
    name: str,
    repository: Path,
    port: int,
) -> Path:
    directory = state_root / name
    directory.mkdir(parents=True)
    checkout = str(repository.resolve())
    checkout_id = hashlib.sha256(checkout.encode()).hexdigest()[:12]
    manifest = {
        "name": name,
        "repository_root": checkout,
        "state_directory": str(directory.resolve()),
        "label": f"local.local-text.development.{checkout_id}.{name}",
        "port": port,
    }
    manifest_path = directory / "state.json"
    manifest_path.write_text(json.dumps(manifest))
    return manifest_path


def load_dev_module(name: str) -> ModuleType:
    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            name, REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(scripts)


def test_state_root_migration_preserves_every_registered_state_and_is_rerunnable(
    tmp_path: Path,
) -> None:
    source_root = tmp_path / "application-support/dev-states"
    destination_root = tmp_path / "xdg-data/local-text/dev-states"
    for name in ("first", "second"):
        write_foreign_state(
            source_root,
            name=name,
            repository=tmp_path / f"{name}-checkout",
            port=unused_port(),
        )
    payload = source_root / "first/nested/private-data.bin"
    payload.parent.mkdir()
    payload.write_bytes(b"\x00synthetic state data\xff")
    environment = source_root / "second/environment"
    environment.write_text("LOCAL_TEXT_GEMINI_MODEL=synthetic-model\n")
    environment.chmod(0o600)

    migrated = run_dev(
        destination_root,
        "migrate-state-root",
        "--source-root",
        str(source_root),
    )

    assert migrated.returncode == 0, migrated.stderr
    assert "Migrated 2 registered development states" in migrated.stdout
    assert payload.parent.parent.exists() is False
    assert (destination_root / "first/nested/private-data.bin").read_bytes() == (
        b"\x00synthetic state data\xff"
    )
    assert (destination_root / "second/environment").read_text() == (
        "LOCAL_TEXT_GEMINI_MODEL=synthetic-model\n"
    )
    assert (destination_root / "second/environment").stat().st_mode & 0o777 == 0o600
    for name in ("first", "second"):
        manifest = json.loads((destination_root / name / "state.json").read_text())
        assert manifest["state_directory"] == str((destination_root / name).resolve())

    rerun = run_dev(
        destination_root,
        "migrate-state-root",
        "--source-root",
        str(source_root),
    )

    assert rerun.returncode == 0, rerun.stderr
    assert "already uses the destination root" in rerun.stdout
    listed = run_dev(destination_root, "list")
    assert listed.returncode == 0, listed.stderr
    assert "first" in listed.stdout
    assert "second" in listed.stdout


def test_state_root_migration_refuses_to_overwrite_divergent_destination(
    tmp_path: Path,
) -> None:
    source_root = tmp_path / "application-support/dev-states"
    destination_root = tmp_path / "xdg-data/local-text/dev-states"
    write_foreign_state(
        source_root,
        name="selected",
        repository=tmp_path / "selected-checkout",
        port=unused_port(),
    )
    write_foreign_state(
        destination_root,
        name="selected",
        repository=tmp_path / "selected-checkout",
        port=unused_port(),
    )
    source_payload = source_root / "selected/value.txt"
    destination_payload = destination_root / "selected/value.txt"
    source_payload.write_text("source value\n")
    destination_payload.write_text("divergent destination value\n")

    result = run_dev(
        destination_root,
        "migrate-state-root",
        "--source-root",
        str(source_root),
    )

    assert result.returncode != 0
    assert "divergent destination state 'selected'" in result.stderr
    assert source_payload.read_text() == "source value\n"
    assert destination_payload.read_text() == "divergent destination value\n"


def test_state_root_migration_rejects_divergence_before_service_shutdown(
    tmp_path: Path, monkeypatch
) -> None:
    module = load_dev_module("sayloom_preflight_before_shutdown")
    source_root = tmp_path / "legacy-states"
    destination_root = tmp_path / "xdg-states"
    write_foreign_state(
        source_root,
        name="selected",
        repository=tmp_path / "selected-checkout",
        port=unused_port(),
    )
    write_foreign_state(
        destination_root,
        name="selected",
        repository=tmp_path / "selected-checkout",
        port=unused_port(),
    )
    (source_root / "selected/value.txt").write_text("source\n")
    (destination_root / "selected/value.txt").write_text("destination\n")
    monkeypatch.setattr(
        module,
        "stop_service",
        lambda _state: pytest.fail("shutdown must follow all migration preflight checks"),
    )

    with pytest.raises(SystemExit, match="divergent destination state 'selected'"):
        module.migrate_state_root(source_root, destination_root)


def test_state_root_migration_stops_only_registered_services_before_copy_and_cleans_plists(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    module = load_dev_module("sayloom_migration_service_shutdown")
    source_root = tmp_path / "legacy-states"
    destination_root = tmp_path / "xdg-states"
    manifest_path = write_foreign_state(
        source_root,
        name="selected",
        repository=tmp_path / "selected-checkout",
        port=unused_port(),
    )
    state = module.registered_states(source_root)[0]
    stable_label = "local.local-text"
    loaded = {state.label: True, stable_label: True}
    events: list[str] = []
    plist = tmp_path / "LaunchAgents" / f"{state.label}.plist"
    plist.parent.mkdir()
    plist.write_bytes(
        plistlib.dumps(
            {
                "Label": state.label,
                "ProgramArguments": [
                    str(Path(state.repository_root) / "scripts/run-development.sh"),
                    "--state-root",
                    str(source_root),
                    "--state",
                    state.name,
                    "--label",
                    state.label,
                    "--port",
                    str(state.port),
                ],
            }
        )
    )

    monkeypatch.setattr(module, "service_is_loaded", lambda candidate: loaded[candidate.label])

    def stop_registered(candidate) -> bool:
        events.append(f"stop {candidate.label}")
        loaded[candidate.label] = False
        return True

    original_copytree = module.shutil.copytree

    def copy_after_shutdown(source: Path, destination: Path, **arguments) -> Path:
        assert loaded[state.label] is False
        events.append("copy")
        return original_copytree(source, destination, **arguments)

    monkeypatch.setattr(module, "stop_service", stop_registered)
    monkeypatch.setattr(module.shutil, "copytree", copy_after_shutdown)
    monkeypatch.setattr(module, "plist_path", lambda _state: plist)
    monkeypatch.setattr(
        module,
        "install_service",
        lambda _state: pytest.fail("migration must not restart development services"),
    )

    module.migrate_state_root(source_root, destination_root)

    assert events == [f"stop {state.label}", "copy"]
    assert f"stop {stable_label}" not in events
    assert loaded == {state.label: False, stable_label: True}
    assert not plist.exists()
    assert not manifest_path.exists()
    assert (destination_root / "selected/state.json").exists()
    assert "Development services remain stopped" in capsys.readouterr().out


def test_state_root_migration_stop_failure_makes_no_migration_mutation(
    tmp_path: Path, monkeypatch
) -> None:
    module = load_dev_module("sayloom_migration_stop_failure")
    source_root = tmp_path / "legacy-states"
    destination_root = tmp_path / "xdg-states"
    manifest_path = write_foreign_state(
        source_root,
        name="selected",
        repository=tmp_path / "selected-checkout",
        port=unused_port(),
    )
    monkeypatch.setattr(module, "service_is_loaded", lambda _state: True)
    monkeypatch.setattr(module, "stop_service", lambda _state: True)

    with pytest.raises(SystemExit, match="development services did not stop: selected"):
        module.migrate_state_root(source_root, destination_root)

    assert manifest_path.exists()
    assert not destination_root.exists()


def test_state_root_migration_copy_failure_preserves_source_registration(
    tmp_path: Path, monkeypatch
) -> None:
    module = load_dev_module("sayloom_migration_copy_failure")
    source_root = tmp_path / "legacy-states"
    destination_root = tmp_path / "xdg-states"
    manifest_path = write_foreign_state(
        source_root,
        name="selected",
        repository=tmp_path / "selected-checkout",
        port=unused_port(),
    )
    monkeypatch.setattr(module, "service_is_loaded", lambda _state: False)
    monkeypatch.setattr(
        module.shutil,
        "copytree",
        lambda *_arguments, **_keywords: (_ for _ in ()).throw(OSError("synthetic copy failure")),
    )

    with pytest.raises(SystemExit, match="synthetic copy failure"):
        module.migrate_state_root(source_root, destination_root)

    assert manifest_path.exists()
    assert not (destination_root / "selected").exists()


def test_state_root_migration_blocks_incomplete_registration_and_recovers_on_rerun(
    tmp_path: Path, monkeypatch
) -> None:
    source_root = tmp_path / "application-support/dev-states"
    destination_root = tmp_path / "xdg-data/local-text/dev-states"
    for name in ("first", "second"):
        write_foreign_state(
            source_root,
            name=name,
            repository=tmp_path / f"{name}-checkout",
            port=unused_port(),
        )
        (source_root / name / "value.txt").write_text(f"{name} value\n")

    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_state_root_migration", REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)
    monkeypatch.setattr(module, "service_is_loaded", lambda _state: False)
    original_rename = Path.rename
    committed = 0

    def interrupt_second_registration(path: Path, target: Path) -> Path:
        nonlocal committed
        if path.parent.name == module.MIGRATION_STAGING_NAME:
            committed += 1
            if committed == 2:
                raise OSError("synthetic interruption")
        return original_rename(path, target)

    with monkeypatch.context() as interruption:
        interruption.setattr(Path, "rename", interrupt_second_registration)
        with pytest.raises(SystemExit, match="synthetic interruption"):
            module.migrate_state_root(source_root, destination_root)

    blocked = run_dev(destination_root, "list")
    assert blocked.returncode != 0
    assert "migration is incomplete" in blocked.stderr
    assert (source_root / "first/value.txt").read_text() == "first value\n"
    assert (source_root / "second/value.txt").read_text() == "second value\n"

    recovered = run_dev(
        destination_root,
        "migrate-state-root",
        "--source-root",
        str(source_root),
    )

    assert recovered.returncode == 0, recovered.stderr
    assert "Migrated 2 registered development states" in recovered.stdout
    assert (destination_root / "first/value.txt").read_text() == "first value\n"
    assert (destination_root / "second/value.txt").read_text() == "second value\n"
    assert not source_root.joinpath("first").exists()
    assert not source_root.joinpath("second").exists()


def test_development_state_default_uses_xdg_data_home(tmp_path: Path) -> None:
    home = tmp_path / "home"
    xdg_data = tmp_path / "xdg-data"
    environment = {
        **os.environ,
        "HOME": str(home),
        "XDG_DATA_HOME": str(xdg_data),
    }

    result = subprocess.run(
        [
            str(REPOSITORY_ROOT / "scripts/dev.py"),
            "create",
            "xdg-state",
            "--port",
            str(unused_port()),
        ],
        cwd=REPOSITORY_ROOT,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert (xdg_data / "local-text/dev-states/xdg-state/state.json").is_file()
    assert not (home / "Library/Application Support/local-text/dev-states").exists()


def test_admin_initializes_and_requires_an_unchanged_import_preview(tmp_path: Path) -> None:
    database_path = tmp_path / "local-text.sqlite3"
    missing = run_admin(database_path, "schema")
    assert missing.returncode == 1
    assert json.loads(missing.stdout)["state"] == "missing"
    assert not database_path.exists()

    assert run_admin(database_path, "migrate").returncode == 0
    assert run_admin(database_path, "seed").returncode == 0

    source = tmp_path / "configuration"
    source.mkdir()
    prompt_path = source / "cleanup-prompt.txt"
    prompt_path.write_text("First synthetic instruction.\n")
    first_preview = json.loads(run_admin(database_path, "import-preview", str(source)).stdout)
    prompt_path.write_text("Second synthetic instruction.\n")

    stale = run_admin(
        database_path,
        "import-confirm",
        str(source),
        "--digest",
        first_preview["preview_digest"],
    )
    assert stale.returncode == 1
    assert "does not match" in stale.stderr

    current_preview = json.loads(run_admin(database_path, "import-preview", str(source)).stdout)
    confirmed = run_admin(
        database_path,
        "import-confirm",
        str(source),
        "--digest",
        current_preview["preview_digest"],
    )
    assert confirmed.returncode == 0
    assert json.loads(confirmed.stdout)["imported"] is True
    assert run_admin(
        database_path,
        "import-confirm",
        str(source),
        "--digest",
        current_preview["preview_digest"],
    ).returncode == 1


def test_named_development_state_is_explicit_read_only_then_initialized(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    created = run_dev(state_root, "create", "focused-work")
    assert created.returncode == 0

    manifest_path = state_root / "focused-work/state.json"
    manifest = json.loads(manifest_path.read_text())
    assert manifest["repository_root"] == str(REPOSITORY_ROOT.resolve())
    assert manifest["state_directory"] == str((state_root / "focused-work").resolve())
    assert manifest["label"].startswith("local.local-text.development.")
    assert manifest["label"].endswith(".focused-work")
    assert 7523 <= manifest["port"] <= 7622
    assert manifest["port"] != 7532

    ambient_database = tmp_path / "ambient.sqlite3"
    environment = {
        **os.environ,
        "LOCAL_TEXT_DATABASE_PATH": str(ambient_database),
        "LOCAL_TEXT_STATE_DIRECTORY": str(tmp_path / "ambient-state"),
    }
    status = run_dev(state_root, "status", "--state", "focused-work", environment=environment)
    assert status.returncode == 1
    assert '"state": "missing"' in status.stdout
    assert not ambient_database.exists()
    assert not (state_root / "focused-work/local-text.sqlite3").exists()

    initialized = run_dev(state_root, "initialize", "--state", "focused-work")
    assert initialized.returncode == 0
    ready = run_dev(state_root, "status", "--state", "focused-work")
    assert ready.returncode == 0
    assert '"state": "current"' in ready.stdout

    rendered = subprocess.run(
        [
            "uv",
            "run",
            "python",
            "scripts/render-launchd-plist.py",
            "--state-root",
            str(state_root),
            "--state",
            "focused-work",
        ],
        cwd=REPOSITORY_ROOT,
        text=True,
        capture_output=True,
        check=True,
    ).stdout
    assert manifest["label"] in rendered
    assert str(state_root.resolve()) in rendered
    assert "focused-work" in rendered
    assert str(manifest["port"]) in rendered
    assert "__" not in rendered


@pytest.mark.parametrize("command", ["init", "initialize"])
def test_plain_init_prepares_only_selected_database_without_maintenance(tmp_path: Path, command):
    root = tmp_path / "states with spaces"
    home = tmp_path / "home"
    environment = {**os.environ, "HOME": str(home)}
    result = run_dev(root, "create", "selected", environment=environment)
    assert result.returncode == 0, result.stderr
    peer = write_foreign_state(
        root, name="peer", repository=tmp_path / "peer-checkout", port=unused_port()
    )
    original_peer = peer.read_bytes()
    maintenance = home / ".local/share/local-text/managed-backup-maintenance"
    plain = run_dev(root, command, "--state", "selected", environment=environment)
    assert plain.returncode == 0, plain.stderr
    assert not maintenance.exists()

    assert peer.read_bytes() == original_peer
    assert not (peer.parent / "local-text.sqlite3").exists()


def test_status_without_selection_reports_state_for_current_checkout(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    selected_port = unused_port()
    assert (
        run_dev(state_root, "create", "selected", "--port", str(selected_port)).returncode == 0
    )
    write_foreign_state(
        state_root,
        name="other",
        repository=tmp_path / "another-checkout",
        port=unused_port(),
    )

    status = run_dev(state_root, "status")

    assert status.returncode == 1
    assert status.stdout.count('"state": "missing"') == 1
    assert "State: selected" in status.stdout
    assert "State: other" not in status.stdout
    duplicate = run_dev(state_root, "create", "duplicate")
    assert duplicate.returncode != 0
    assert "already has a development state" in duplicate.stderr


def test_status_without_selection_prompts_to_create_state_for_current_checkout(
    tmp_path: Path,
) -> None:
    state_root = tmp_path / "states"

    status = run_dev(state_root, "status")

    assert status.returncode == 0
    assert status.stdout.splitlines() == [
        "No development state for this checkout.",
        "Create and initialize one with: scripts/dev.py init",
    ]

    implicit = run_dev(state_root)
    assert implicit.returncode == 0
    assert implicit.stdout == status.stdout


def test_status_without_selection_rejects_multiple_states_for_current_checkout(
    tmp_path: Path,
) -> None:
    state_root = tmp_path / "states"
    for name in ("first", "second"):
        write_foreign_state(
            state_root,
            name=name,
            repository=REPOSITORY_ROOT,
            port=unused_port(),
        )

    status = run_dev(state_root, "status")

    assert status.returncode != 0
    assert "multiple development states (first, second)" in status.stderr


def test_logs_show_bounded_labeled_output_for_current_checkout(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    selected_logs = state_root / "selected/logs"
    selected_logs.mkdir()
    (selected_logs / "service.log").write_text("old output\nrecent output\nlatest output\n")
    (selected_logs / "service-error.log").write_text("old error\nlatest error\n")
    write_foreign_state(
        state_root,
        name="other",
        repository=tmp_path / "another-checkout",
        port=unused_port(),
    )
    other_logs = state_root / "other/logs"
    other_logs.mkdir()
    (other_logs / "service.log").write_text("private other output\n")
    (other_logs / "service-error.log").write_text("private other error\n")

    result = run_dev(state_root, "logs", "--lines", "2")

    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        "==> service output <==",
        "recent output",
        "latest output",
        "==> service errors <==",
        "old error",
        "latest error",
    ]
    assert "private other" not in result.stdout
    assert str(state_root) not in result.stdout


def test_logs_line_count_short_option_bounds_each_stream(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    logs = state_root / "selected/logs"
    logs.mkdir()
    (logs / "service.log").write_text("first output\nlast output\n")
    (logs / "service-error.log").write_text("first error\nlast error\n")

    result = run_dev(state_root, "logs", "-n", "1")

    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        "==> service output <==",
        "last output",
        "==> service errors <==",
        "last error",
    ]


def test_logs_format_json_entries_for_human_reading(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    logs = state_root / "selected/logs"
    logs.mkdir()
    (logs / "service.log").write_text('{"level":"info","event":"ready"}\nplain output\n')
    (logs / "service-error.log").write_text('{"level":"error","status":503}\n')

    result = run_dev(state_root, "logs")

    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        "==> service output <==",
        "{",
        '  "level": "info",',
        '  "event": "ready"',
        "}",
        "plain output",
        "==> service errors <==",
        "{",
        '  "level": "error",',
        '  "status": 503',
        "}",
    ]


def test_logs_format_complete_json_after_a_text_prefix(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    logs = state_root / "selected/logs"
    logs.mkdir()
    (logs / "service.log").write_text(
        'INFO:     cleanup_result {"attempts":[{"outcome":"failure"}],"status":503}\n'
    )
    (logs / "service-error.log").write_text("ordinary text with {braces}\n")

    result = run_dev(state_root, "logs")

    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        "==> service output <==",
        "INFO:     cleanup_result",
        "{",
        '  "attempts": [',
        "    {",
        '      "outcome": "failure"',
        "    }",
        "  ],",
        '  "status": 503',
        "}",
        "==> service errors <==",
        "ordinary text with {braces}",
    ]


def test_logs_default_output_is_bounded_per_stream(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    logs = state_root / "selected/logs"
    logs.mkdir()
    for filename, label in (("service.log", "output"), ("service-error.log", "error")):
        (logs / filename).write_text("".join(f"{label} {number}\n" for number in range(101)))

    result = run_dev(state_root, "logs")

    assert result.returncode == 0
    assert "output 0\n" not in result.stdout
    assert "error 0\n" not in result.stdout
    assert "output 1\n" in result.stdout
    assert "error 1\n" in result.stdout


@pytest.mark.parametrize("invalid_count", ["0", "-1", "many"])
def test_logs_reject_invalid_line_counts_before_reading_logs(
    tmp_path: Path, invalid_count: str
) -> None:
    state_root = tmp_path / "private-states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    logs = state_root / "selected/logs"
    logs.mkdir()
    (logs / "service.log").write_text("private sentinel output\n")
    (logs / "service-error.log").write_text("private sentinel error\n")

    result = run_dev(state_root, "logs", "--lines", invalid_count)

    assert result.returncode != 0
    assert "lines must be a positive integer" in result.stderr
    assert "private sentinel" not in result.stdout + result.stderr
    assert str(state_root) not in result.stdout + result.stderr


@pytest.mark.parametrize("follow_option", ["-f", "--follow"])
def test_logs_follow_both_streams_until_stopped(tmp_path: Path, follow_option: str) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    logs = state_root / "selected/logs"
    logs.mkdir()
    output_log = logs / "service.log"
    error_log = logs / "service-error.log"
    output_log.write_text("")
    error_log.write_text("")
    process = subprocess.Popen(
        [
            str(REPOSITORY_ROOT / "scripts/dev.py"),
            "--state-root",
            str(state_root),
            "logs",
            follow_option,
        ],
        cwd=REPOSITORY_ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert process.stdout is not None
    initial = [process.stdout.readline().strip(), process.stdout.readline().strip()]

    with output_log.open("a") as stream:
        stream.write("appended output\n")
    with error_log.open("a") as stream:
        stream.write("appended error\n")
    time.sleep(0.3)
    process.send_signal(signal.SIGINT)
    stdout, stderr = process.communicate(timeout=2)

    combined = "\n".join([*initial, stdout])
    assert process.returncode == 0
    assert "==> service output <==" in combined
    assert "appended output" in combined
    assert "==> service errors <==" in combined
    assert "appended error" in combined
    assert str(state_root) not in combined + stderr


def test_logs_fail_without_a_state_or_complete_readable_log_set(tmp_path: Path) -> None:
    missing_state_root = tmp_path / "missing-state"
    missing_state = run_dev(missing_state_root, "logs")
    assert missing_state.returncode != 0
    assert "this checkout has no development state" in missing_state.stderr
    assert str(missing_state_root) not in missing_state.stdout + missing_state.stderr

    state_root = tmp_path / "private-states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    logs = state_root / "selected/logs"
    logs.mkdir()
    (logs / "service.log").write_text("private sentinel output\n")
    missing_file = run_dev(state_root, "logs")
    assert missing_file.returncode != 0
    assert "selected development state logs are missing or unreadable" in missing_file.stderr
    assert "private sentinel" not in missing_file.stdout + missing_file.stderr
    assert str(state_root) not in missing_file.stdout + missing_file.stderr

    unreadable = logs / "service-error.log"
    unreadable.write_text("private sentinel error\n")
    unreadable.chmod(0)
    try:
        unreadable_file = run_dev(state_root, "logs")
    finally:
        unreadable.chmod(0o600)
    assert unreadable_file.returncode != 0
    assert "selected development state logs are missing or unreadable" in unreadable_file.stderr
    assert "private sentinel" not in unreadable_file.stdout + unreadable_file.stderr
    assert str(state_root) not in unreadable_file.stdout + unreadable_file.stderr


def test_logs_reject_a_log_directory_outside_the_registered_state(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    external_logs = tmp_path / "unregistered-logs"
    external_logs.mkdir()
    (external_logs / "service.log").write_text("private external output\n")
    (external_logs / "service-error.log").write_text("private external error\n")
    (state_root / "selected/logs").symlink_to(external_logs, target_is_directory=True)

    result = run_dev(state_root, "logs")

    assert result.returncode != 0
    assert "selected development state logs are missing or unreadable" in result.stderr
    assert "private external" not in result.stdout + result.stderr
    assert str(external_logs) not in result.stdout + result.stderr


def test_init_creates_branch_named_state_then_migrates_and_seeds(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    branch = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=REPOSITORY_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    expected_name = branch.lower().replace("/", "-") or REPOSITORY_ROOT.name

    initialized = run_dev(state_root, "init")

    assert initialized.returncode == 0
    manifest = json.loads((state_root / expected_name / "state.json").read_text())
    assert manifest["name"] == expected_name
    assert 7523 <= manifest["port"] <= 7622
    assert (state_root / expected_name / "local-text.sqlite3").is_file()
    database_status = run_dev(state_root, "db")
    assert database_status.returncode == 0
    assert '"state": "current"' in database_status.stdout


def test_create_allocates_unique_ports_and_accepts_an_override(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    write_foreign_state(
        state_root,
        name="foreign",
        repository=tmp_path / "deleted-worktree",
        port=7523,
    )

    created = run_dev(state_root, "create", "selected")

    assert created.returncode == 0
    manifest = json.loads((state_root / "selected/state.json").read_text())
    assert manifest["port"] != 7523

    other_root = tmp_path / "other-states"
    requested_port = unused_port()
    overridden = run_dev(
        other_root, "create", "explicit", "--port", str(requested_port)
    )
    assert overridden.returncode == 0
    assert json.loads((other_root / "explicit/state.json").read_text())["port"] == requested_port

    with socket.socket() as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        occupied_port = listener.getsockname()[1]
        refused = run_dev(
            tmp_path / "occupied-states", "create", "occupied", "--port", str(occupied_port)
        )
        assert refused.returncode != 0
        assert "occupied by an unregistered process" in refused.stderr
        assert not (tmp_path / "occupied-states/occupied").exists()
        assert listener.getsockname()[1] == occupied_port


def test_list_prune_and_remove_manage_only_registered_state_data(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    stale_path = write_foreign_state(
        state_root,
        name="stale",
        repository=tmp_path / "deleted-worktree",
        port=unused_port(),
    )
    (stale_path.parent / "environment").write_text("LOCAL_TEXT_OPENAI_MODEL=fixture\n")
    isolated_environment = {
        **os.environ,
        "PATH": os.pathsep.join(
            entry
            for entry in os.environ["PATH"].split(os.pathsep)
            if "supacode.app" not in entry
        ),
    }

    listed = run_dev(state_root, "list", environment=isolated_environment)

    assert listed.returncode == 0
    assert "stale" in listed.stdout.lower()
    assert "yes: orphaned state" in listed.stdout
    assert stale_path.exists()

    applied = run_dev(
        state_root,
        "list",
        "--prune",
        environment={**isolated_environment, "HOME": str(tmp_path / "home")},
    )
    assert applied.returncode == 0
    assert not stale_path.parent.exists()

    current_root = tmp_path / "current-states"
    assert (
        run_dev(
            current_root, "create", "removable", "--port", str(unused_port())
        ).returncode
        == 0
    )
    unconfirmed = run_dev(current_root, "remove")
    assert unconfirmed.returncode != 0
    assert "requires confirmation" in unconfirmed.stderr
    assert (current_root / "removable/state.json").exists()

    removed = run_dev(
        current_root,
        "remove",
        "--yes",
        environment={**os.environ, "HOME": str(tmp_path / "home")},
    )
    assert removed.returncode == 0
    assert not (current_root / "removable").exists()

    absent = run_dev(current_root, "remove", "--all", "--yes")
    assert absent.returncode == 0
    assert "no development state" in absent.stdout

    write_foreign_state(
        current_root,
        name="legacy-one",
        repository=REPOSITORY_ROOT,
        port=unused_port(),
    )
    write_foreign_state(
        current_root,
        name="legacy-two",
        repository=REPOSITORY_ROOT,
        port=unused_port(),
    )
    all_removed = run_dev(
        current_root,
        "remove",
        "--all",
        "--yes",
        environment={**os.environ, "HOME": str(tmp_path / "home")},
    )
    assert all_removed.returncode == 0
    assert not (current_root / "legacy-one").exists()
    assert not (current_root / "legacy-two").exists()


def test_explicit_remove_and_recreate_resets_only_selected_disposable_state(tmp_path: Path) -> None:
    root = tmp_path / "states"
    environment = {**os.environ, "HOME": str(tmp_path / "home")}
    created = run_dev(root, "create", "selected", environment=environment)
    assert created.returncode == 0, created.stderr
    initialized = run_dev(root, "init", "--state", "selected", environment=environment)
    assert initialized.returncode == 0, initialized.stderr
    selected = root / "selected"
    with sqlite3.connect(selected / "local-text.sqlite3") as connection:
        connection.execute(
            "INSERT INTO app_settings VALUES ('synthetic_saved', '\"keep until removal\"', "
            "CURRENT_TIMESTAMP)"
        )
    (selected / "environment").write_text("LOCAL_TEXT_OPENAI_MODEL=synthetic-model\n")
    (selected / "backups").mkdir()
    (selected / "backups/synthetic.sqlite3").write_bytes(b"synthetic backup")
    (selected / "logs").mkdir()
    (selected / "logs/service.log").write_text("synthetic log\n")
    peer = write_foreign_state(
        root, name="peer", repository=tmp_path / "peer-checkout", port=unused_port()
    )
    (peer.parent / "environment").write_text("LOCAL_TEXT_OPENAI_MODEL=peer-model\n")
    shared = tmp_path / "home/.config/local-text/development/environment"
    shared.parent.mkdir(parents=True, exist_ok=True)
    shared.write_text("LOCAL_TEXT_GEMINI_MODEL=synthetic-shared\n")
    shared.chmod(0o600)
    preserved = {path: path.read_bytes() for path in (peer, peer.parent / "environment", shared)}

    refused = run_dev(root, "remove", "--state", "selected", environment=environment)
    assert refused.returncode != 0
    assert "requires confirmation" in refused.stderr
    assert (selected / "local-text.sqlite3").exists()
    removed = run_dev(root, "remove", "--state", "selected", "--yes", environment=environment)
    assert removed.returncode == 0, removed.stderr
    assert not selected.exists()
    assert {path: path.read_bytes() for path in preserved} == preserved

    recreated = run_dev(root, "create", "selected", environment=environment)
    assert recreated.returncode == 0, recreated.stderr
    initialized = run_dev(root, "init", "--state", "selected", environment=environment)
    assert initialized.returncode == 0, initialized.stderr
    assert not (selected / "environment").exists()
    assert not (selected / "backups").exists()
    assert not (selected / "logs").exists()
    with sqlite3.connect(selected / "local-text.sqlite3") as connection:
        assert connection.execute(
            "SELECT value_json FROM app_settings WHERE key = 'synthetic_saved'"
        ).fetchone() is None
    assert {path: path.read_bytes() for path in preserved} == preserved


def test_list_orders_and_aligns_states_with_short_paths_and_prune_status(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_dev_list_script", REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)

    state_root = tmp_path / "states"
    home = Path.home()
    repository_parent = home / f".missing-{tmp_path.name}"
    first_repository = repository_parent / "first"
    second_repository = repository_parent / "second"
    write_foreign_state(
        state_root,
        name="higher-port",
        repository=second_repository,
        port=7600,
    )
    write_foreign_state(
        state_root,
        name="lower-port",
        repository=first_repository,
        port=7500,
    )
    monkeypatch.setattr(module, "supacode_worktrees", lambda: {})
    monkeypatch.setattr(module, "repository_worktrees", lambda: set())
    monkeypatch.setattr(module, "service_is_loaded", lambda _state: False)

    module.print_registered_states(state_root)

    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        "STATE        PORT  CHECKOUT  SERVICE  PRUNE                REPOSITORY",
        "lower-port   7500  stale     stopped  yes: orphaned state  "
        f"~/.missing-{tmp_path.name}/first",
        "higher-port  7600  stale     stopped  yes: orphaned state  "
        f"~/.missing-{tmp_path.name}/second",
    ]


@pytest.mark.parametrize(
    ("status", "present", "in_repository", "expected"),
    [
        ("archived", True, True, "no: Git status unavailable"),
        ("archived", False, True, "no: missing checkout; cannot verify Git status"),
        (None, False, False, "yes: orphaned state"),
        (None, True, True, "no: not registered with Supacode"),
        ("archived", True, False, "no: outside this Git repository"),
        ("archived", False, False, "no: outside this Git repository"),
    ],
)
def test_list_explains_prune_eligibility(
    tmp_path: Path, monkeypatch, capsys, status, present, in_repository, expected
) -> None:
    module = load_dev_module("sayloom_dev_list_eligibility_script")
    repository = tmp_path / "checkout"
    if present:
        repository.mkdir()
    root = tmp_path / "states"
    write_foreign_state(root, name="fixture", repository=repository, port=7500)
    monkeypatch.setattr(
        module, "supacode_worktrees",
        lambda: {} if status is None else {repository: ("fixture-id", status)},
    )
    monkeypatch.setattr(
        module, "repository_worktrees", lambda: {repository} if in_repository else set(),
    )
    monkeypatch.setattr(module, "service_is_loaded", lambda _state: True)
    monkeypatch.setattr(
        module, "amp_runner_processes",
        lambda **_kwargs: pytest.fail("list must not inspect runners"),
    )

    module.print_registered_states(root)

    header, row = capsys.readouterr().out.splitlines()
    assert "RUNNER" not in header
    assert "PRUNE" in header
    assert expected in row
    assert "running" in row

    monkeypatch.setattr(module, "stop_amp_runners", lambda _repository: None)
    monkeypatch.setattr(module, "stop_service", lambda _state: False)
    monkeypatch.setattr(module, "plist_path", lambda _state: tmp_path / "fixture.plist")
    monkeypatch.setattr(
        module, "legacy_configuration_path",
        lambda _state: tmp_path / "legacy" / "config" / "fixture" / "environment",
    )
    monkeypatch.setattr(
        "builtins.input", lambda _prompt: pytest.fail("list --prune must not prompt"),
    )

    arguments = module.parser().parse_args(["--state-root", str(root), "list", "--prune"])
    assert module.command(arguments) == 0
    eligible = expected.startswith("yes:")
    assert (root / "fixture").exists() is not eligible
    assert repository.exists() is (present and not eligible)


@pytest.fixture
def git_prune_fixture(tmp_path: Path, monkeypatch):
    module = load_dev_module("sayloom_dev_git_prune_script")
    primary = tmp_path / "primary"
    primary.mkdir()

    def git(*arguments: str, cwd: Path = primary) -> str:
        return subprocess.run(
            ["git", *arguments], cwd=cwd, check=True, capture_output=True, text=True,
        ).stdout.strip()

    git("init", "-b", "main")
    git("config", "user.name", "Fixture")
    git("config", "user.email", "fixture@example.invalid")
    (primary / "tracked").write_text("base\n")
    git("add", "tracked")
    git("commit", "-m", "base")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    repositories = {"primary": primary}
    for name in (
        "current", "pinned", "unpinned", "archived", "dirty", "untracked",
        "unpushed", "unmerged", "unlisted",
    ):
        repositories[name] = tmp_path / name
        git("worktree", "add", "-b", name, str(repositories[name]))
    (repositories["dirty"] / "tracked").write_text("uncommitted\n")
    (repositories["untracked"] / "new").write_text("untracked\n")
    for name in ("unpushed", "unmerged"):
        (repositories[name] / "tracked").write_text(f"{name}\n")
        git("commit", "-am", name, cwd=repositories[name])
    # Local main contains an unpublished commit; merging alone must not allow deletion.
    git("merge", "--ff-only", "unpushed")
    git("update-ref", "refs/remotes/origin/unmerged", "unmerged")
    statuses = {
        repository: (module.parse.quote(f"{repository}/", safe=""), "unpinned")
        for repository in repositories.values()
    }
    for name, status in (("primary", "main"), ("pinned", "pinned"), ("archived", "archived")):
        statuses[repositories[name]] = (statuses[repositories[name]][0], status)
    root = tmp_path / "states"
    for index, (name, repository) in enumerate(repositories.items()):
        if name == "unlisted":
            continue
        manifest = write_foreign_state(root, name=name, repository=repository, port=7500 + index)
        (manifest.parent / "environment").write_text("synthetic environment\n")
        (manifest.parent / "local-text.sqlite3").write_bytes(b"synthetic database")
    write_foreign_state(root, name="pinned-extra", repository=repositories["pinned"], port=7600)
    monkeypatch.setattr(module, "repository_root", lambda: repositories["current"])
    monkeypatch.setattr(module, "supacode_worktrees", lambda: statuses.copy())
    monkeypatch.setattr(module, "service_is_loaded", lambda _state: False)
    monkeypatch.setattr(module, "stop_amp_runners", lambda _repository: None)
    monkeypatch.setattr(module, "stop_service", lambda _state: False)
    monkeypatch.setattr(module, "plist_path", lambda state: tmp_path / f"{state.name}.plist")
    monkeypatch.setattr(
        module, "legacy_configuration_path",
        lambda state: tmp_path / "legacy" / "config" / state.name / "environment",
    )
    events = []
    real_run = subprocess.run

    def run(command, **kwargs):
        if command[0] != "supacode":
            return real_run(command, **kwargs)
        operation = command[2]
        repository = Path(module.parse.unquote(command[4])).resolve()
        events.append((operation, repository))
        if operation == "archive":
            statuses[repository] = (statuses[repository][0], "archived")
        else:
            assert operation == "delete" and statuses[repository][1] == "archived"
            git("worktree", "remove", str(repository))
            statuses.pop(repository)
            # Simulate Supacode's delete hook having already removed an associated state.
            if repository == repositories["pinned"]:
                module.shutil.rmtree(root / "pinned-extra")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(module.subprocess, "run", run)
    return module, root, repositories, events


def test_list_uses_git_safety_not_pin_or_archive_status(git_prune_fixture, capsys) -> None:
    module, root, repositories, events = git_prune_fixture
    module.print_registered_states(root)
    rows = {line.split()[0]: line for line in capsys.readouterr().out.splitlines()[1:]}
    for name in ("pinned", "unpinned", "archived", "pinned-extra"):
        assert "yes: clean, pushed, merged" in rows[name]
    for name, reason in (
        ("primary", "primary worktree"), ("current", "current worktree"),
        ("dirty", "uncommitted changes"), ("untracked", "uncommitted changes"),
        ("unpushed", "unpushed commits"), ("unmerged", "not merged into local main"),
    ):
        assert f"no: {reason}" in rows[name]
    assert events == []
    assert all(repository.exists() for repository in repositories.values())


def test_list_prune_archives_and_deletes_only_git_safe_listed_worktrees(
    git_prune_fixture, monkeypatch
) -> None:
    module, root, repositories, events = git_prune_fixture
    monkeypatch.setattr("builtins.input", lambda _prompt: pytest.fail("must not prompt"))
    arguments = module.parser().parse_args(["--state-root", str(root), "list", "--prune"])
    assert module.command(arguments) == 0
    for name in ("pinned", "unpinned", "archived"):
        assert not repositories[name].exists()
        assert not (root / name).exists()
        expected = [("delete", repositories[name])]
        if name != "archived":
            expected.insert(0, ("archive", repositories[name]))
        assert [event for event in events if event[1] == repositories[name]] == expected
    assert not (root / "pinned-extra").exists()
    for name in ("primary", "current", "dirty", "untracked", "unpushed", "unmerged", "unlisted"):
        assert repositories[name].exists()
        if name != "unlisted":
            assert (root / name / "environment").read_text() == "synthetic environment\n"
            assert (root / name / "local-text.sqlite3").read_bytes() == b"synthetic database"


def test_list_prune_rechecks_git_before_archiving(git_prune_fixture, monkeypatch) -> None:
    module, root, repositories, events = git_prune_fixture

    def new_work(repository):
        (repository / "new-work").write_text("changed after list\n")

    monkeypatch.setattr(module, "stop_amp_runners", new_work)
    with pytest.raises(SystemExit, match="uncommitted changes"):
        module.print_registered_states(root, prune=True)
    assert events == []
    assert repositories["pinned"].exists() and (root / "pinned").exists()


@pytest.mark.parametrize("failure", ["archive", "new-work"])
def test_list_prune_preserves_resources_when_archiving_is_unsafe(
    git_prune_fixture, monkeypatch, failure
) -> None:
    module, root, repositories, events = git_prune_fixture
    run = module.subprocess.run

    def changed_archive(command, **kwargs):
        if command[:3] == ["supacode", "worktree", "archive"]:
            if failure == "archive":
                raise subprocess.CalledProcessError(1, command)
            result = run(command, **kwargs)
            (repositories["pinned"] / "new-work").write_text("changed during archive\n")
            return result
        return run(command, **kwargs)

    monkeypatch.setattr(module.subprocess, "run", changed_archive)
    expected = subprocess.CalledProcessError if failure == "archive" else SystemExit
    with pytest.raises(expected):
        module.print_registered_states(root, prune=True)
    assert not any(operation == "delete" for operation, _repository in events)
    assert repositories["pinned"].exists() and (root / "pinned" / "environment").exists()


@pytest.mark.parametrize("missing", ["main", "remotes"])
def test_list_blocks_pruning_without_git_evidence(git_prune_fixture, capsys, missing) -> None:
    module, root, repositories, events = git_prune_fixture
    refs = ["refs/heads/main"] if missing == "main" else [
        "refs/remotes/origin/main", "refs/remotes/origin/unmerged",
    ]
    for ref in refs:
        module.subprocess.run(
            ["git", "update-ref", "-d", ref], cwd=repositories["primary"], check=True,
        )
    module.print_registered_states(root, prune=True)
    rows = {line.split()[0]: line for line in capsys.readouterr().out.splitlines()[1:]}
    reason = "Git status unavailable" if missing == "main" else "unpushed commits"
    assert f"no: {reason}" in rows["pinned"]
    assert events == []
    assert repositories["pinned"].exists() and (root / "pinned").exists()


def test_amp_runner_processes_maps_runner_pids_to_checkout_paths(
    tmp_path: Path, monkeypatch
) -> None:
    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_dev_runner_script", REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)

    repository = tmp_path / "managed-worktree"
    responses = iter(
        (
            subprocess.CompletedProcess(
                [], 0, "101 /opt/bin/amp --no-tui\n202 /opt/bin/amp threads list\n"
            ),
            subprocess.CompletedProcess([], 0, f"p101\nn{repository}\n"),
        )
    )
    monkeypatch.setattr(module.shutil, "which", lambda command: f"/usr/bin/{command}")
    monkeypatch.setattr(module.subprocess, "run", lambda *_args, **_kwargs: next(responses))

    assert module.amp_runner_processes(required=True) == {repository.resolve(): {101}}


def test_amp_runner_processes_fail_closed_when_directory_inspection_fails(monkeypatch) -> None:
    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_dev_runner_failure_script", REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)

    responses = iter(
        (
            subprocess.CompletedProcess([], 0, "101 /opt/bin/amp --no-tui\n"),
            subprocess.CompletedProcess([], 1, "", "inspection failed"),
        )
    )
    monkeypatch.setattr(module.shutil, "which", lambda command: f"/usr/bin/{command}")
    monkeypatch.setattr(module.subprocess, "run", lambda *_args, **_kwargs: next(responses))

    with pytest.raises(SystemExit, match="could not inspect Amp runner directories"):
        module.amp_runner_processes(required=True)


def test_supacode_worktrees_preserve_encoded_ids_and_statuses(tmp_path: Path, monkeypatch) -> None:
    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_dev_supacode_script", REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)

    repository = tmp_path / "managed worktree"
    worktree_id = module.parse.quote(f"{repository}/", safe="")
    monkeypatch.setattr(module.shutil, "which", lambda _command: "/opt/bin/supacode")

    def fake_run(command: list[str], **_arguments) -> subprocess.CompletedProcess[str]:
        assert command == ["/opt/bin/supacode", "worktree", "list", "--with-status"]
        return subprocess.CompletedProcess(command, 0, f"{worktree_id}\tarchived\n")

    monkeypatch.setattr(module.subprocess, "run", fake_run)

    assert module.supacode_worktrees() == {
        repository.resolve(): (worktree_id, "archived")
    }


def test_prune_apply_stops_runner_before_deleting_worktree_and_state(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_dev_prune_script", REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)

    state_root = tmp_path / "states"
    repository = tmp_path / "managed-worktree"
    repository.mkdir()
    write_foreign_state(
        state_root,
        name="managed",
        repository=repository,
        port=unused_port(),
    )
    write_foreign_state(
        state_root,
        name="also-managed",
        repository=repository,
        port=unused_port(),
    )
    worktree_id = "%2Fmanaged-worktree%2F"
    unlisted = tmp_path / "archived-without-state"
    unlisted.mkdir()
    events: list[str] = []
    monkeypatch.setattr(
        module,
        "supacode_worktrees",
        lambda: {
            repository.resolve(): (worktree_id, "archived"),
            unlisted.resolve(): ("unlisted-id", "archived"),
        },
    )
    monkeypatch.setattr(
        module, "repository_worktrees", lambda: {repository.resolve(), unlisted.resolve()},
    )
    monkeypatch.setattr(module, "worktree_prune_reason", lambda _repository: None)
    monkeypatch.setattr(module, "service_is_loaded", lambda _state: False)
    monkeypatch.setattr(
        module, "stop_amp_runners", lambda _repository: events.append("stop runner")
    )

    def fake_run(command: list[str], **_arguments) -> subprocess.CompletedProcess[str]:
        assert command == [
            "supacode",
            "worktree",
            "delete",
            "--worktree",
            worktree_id,
            "--background",
        ]
        events.append("delete worktree")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(module.subprocess, "run", fake_run)
    monkeypatch.setattr(
        module,
        "remove_state",
        lambda _root, state, *, confirmed: events.append(f"remove state {state.name}"),
    )

    module.print_registered_states(state_root)

    assert capsys.readouterr().out.count("yes: clean, pushed, merged") == 2
    assert events == []

    arguments = module.parser().parse_args(["--state-root", str(state_root), "list", "--prune"])
    assert module.command(arguments) == 0

    assert events[:2] == [
        "stop runner",
        "delete worktree",
    ]
    assert set(events[2:]) == {"remove state also-managed", "remove state managed"}
    assert unlisted.exists()


def test_prune_protects_unsafe_foreign_and_unregistered_worktrees(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_dev_protected_prune_script", REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)

    state_root = tmp_path / "states"
    repositories = {
        name: tmp_path / name
        for name in ("active", "pinned", "primary", "foreign", "unregistered")
    }
    for index, (name, repository) in enumerate(repositories.items(), start=1):
        repository.mkdir()
        write_foreign_state(
            state_root,
            name=name,
            repository=repository,
            port=7400 + index,
        )
    monkeypatch.setattr(
        module,
        "supacode_worktrees",
        lambda: {
            repositories["active"].resolve(): ("active-id", "unpinned"),
            repositories["pinned"].resolve(): ("pinned-id", "pinned"),
            repositories["primary"].resolve(): ("primary-id", "main"),
            repositories["foreign"].resolve(): ("foreign-id", "archived"),
        },
    )
    monkeypatch.setattr(
        module,
        "repository_worktrees",
        lambda: {
            repositories["active"].resolve(),
            repositories["pinned"].resolve(),
            repositories["primary"].resolve(),
            repositories["unregistered"].resolve(),
        },
    )
    monkeypatch.setattr(
        module,
        "stop_amp_runners",
        lambda _repository: pytest.fail("protected worktrees must not be inspected for shutdown"),
    )
    monkeypatch.setattr(module, "worktree_prune_reason", lambda _repository: "uncommitted changes")

    module.print_registered_states(state_root, prune=True)

    assert "No prunable development states found." in capsys.readouterr().out
    assert all((state_root / name / "state.json").exists() for name in repositories)


def test_prune_apply_preserves_worktree_and_state_when_runner_does_not_stop(
    tmp_path: Path, monkeypatch
) -> None:
    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_dev_failed_prune_script", REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)

    state_root = tmp_path / "states"
    repository = tmp_path / "managed-worktree"
    repository.mkdir()
    manifest = write_foreign_state(
        state_root,
        name="managed",
        repository=repository,
        port=unused_port(),
    )
    monkeypatch.setattr(
        module,
        "supacode_worktrees",
        lambda: {repository.resolve(): ("%2Fmanaged-worktree%2F", "archived")},
    )
    monkeypatch.setattr(module, "repository_worktrees", lambda: {repository.resolve()})
    monkeypatch.setattr(module, "worktree_prune_reason", lambda _repository: None)
    monkeypatch.setattr(module, "service_is_loaded", lambda _state: False)
    monkeypatch.setattr(
        module,
        "stop_amp_runners",
        lambda _repository: module.fail("runner remained active; preserving its worktree"),
    )
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda *_arguments, **_keywords: pytest.fail("worktree deletion must not run"),
    )

    with pytest.raises(SystemExit, match="runner remained active"):
        module.print_registered_states(state_root, prune=True)

    assert repository.exists()
    assert manifest.exists()


def test_activate_swaps_the_raycast_port_and_repoints_installed_aliases(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", os.environ["PATH"])
    state_root = tmp_path / "states"
    selected_port = unused_port()
    assert (
        run_dev(state_root, "create", "selected", "--port", str(selected_port)).returncode == 0
    )
    write_foreign_state(
        state_root,
        name="raycast-owner",
        repository=tmp_path / "other-worktree",
        port=7523,
    )

    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_dev_script", REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)
    restarted = []
    development_state = sys.modules[module.state_configuration.__module__]
    monkeypatch.setattr(
        development_state, "DEFAULT_CONFIG_ROOT", tmp_path / "home/.config/local-text/development"
    )
    monkeypatch.setattr(module, "verify_repository", lambda: None)
    monkeypatch.setattr(
        module, "install_service", lambda state: restarted.append(state)
    )
    monkeypatch.setattr(module, "verify_service", lambda state: None)
    raycast_directory = tmp_path / "raycast-commands"
    raycast_directory.mkdir()
    old_checkout = tmp_path / "old-checkout" / "raycast"
    for source in (REPOSITORY_ROOT / "raycast").glob("*.sh"):
        if "# @raycast.schemaVersion" in source.read_text():
            (raycast_directory / f"dev-{source.name}").symlink_to(old_checkout / source.name)

    selected = module.load_state(state_root, "selected")
    prepare_maintenance(Path(selected.state_directory) / "local-text.sqlite3", Path.home())
    module.activate(state_root, selected, raycast_directory=raycast_directory)

    assert module.load_state(state_root, "selected").port == 7523
    foreign = json.loads((state_root / "raycast-owner/state.json").read_text())
    assert foreign["port"] == selected_port
    assert [state.name for state in restarted] == ["selected"]
    for alias in raycast_directory.iterdir():
        source = REPOSITORY_ROOT / "raycast" / alias.name.removeprefix("dev-")
        assert alias.resolve() == source.resolve()


def test_activate_rejects_alias_conflicts_before_changing_state(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    selected_port = unused_port()
    assert (
        run_dev(state_root, "create", "selected", "--port", str(selected_port)).returncode == 0
    )
    raycast_directory = tmp_path / "raycast-commands"
    raycast_directory.mkdir()
    conflict = raycast_directory / "dev-open-sayloom.sh"
    conflict.write_text("unrelated command\n")

    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_dev_conflict_script", REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)

    selected = module.load_state(state_root, "selected")
    with pytest.raises(SystemExit, match="refusing to replace existing entry"):
        module.activate(state_root, selected, raycast_directory=raycast_directory)

    assert module.load_state(state_root, "selected").port == selected_port
    assert conflict.read_text() == "unrelated command\n"


@pytest.mark.parametrize("interactive, registered", [(False, False), (True, False), (True, True)])
def test_activate_setup_refusal_preserves_active_state(
    tmp_path: Path, monkeypatch, interactive, registered
):
    root = tmp_path / "states with spaces"
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    module = load_dev_module("sayloom_dev_setup_consent")
    development_state = sys.modules[module.state_configuration.__module__]
    monkeypatch.setattr(
        development_state, "DEFAULT_CONFIG_ROOT", home / ".config/local-text/development"
    )
    peer = write_foreign_state(
        root, name="active", repository=tmp_path / "peer", port=7523
    )
    original = peer.read_bytes()
    monkeypatch.setattr(module, "verify_repository", lambda: None)
    monkeypatch.setattr(module, "service_is_loaded", lambda state: True)
    monkeypatch.setattr(module.sys.stdin, "isatty", lambda: interactive)

    def decline_setup(prompt):
        assert not registered, "a partial installation must not offer first-time setup"
        return "n"

    run = module.subprocess.run

    def fake_launchctl(arguments, **keywords):
        if arguments == [
            "launchctl", "print", f"gui/{os.getuid()}/{module.MAINTENANCE_LABEL}"
        ]:
            return subprocess.CompletedProcess(arguments, 0 if registered else 1, "", "")
        assert "install-agent" not in arguments, "refused setup must not invoke the installer"
        return run(arguments, **keywords)

    monkeypatch.setattr("builtins.input", decline_setup)
    monkeypatch.setattr(module.subprocess, "run", fake_launchctl)
    monkeypatch.setattr(module, "stop_service", lambda state: pytest.fail("must not stop"))
    raycast = tmp_path / "raycast"
    raycast.mkdir()
    with pytest.raises(SystemExit) as refused:
        module.activate(root, None, raycast_directory=raycast)
    expected = "explicit repair" if registered else (
        "declined" if interactive else "interactive terminal"
    )
    assert expected in str(refused.value)
    assert peer.read_bytes() == original
    assert list(root.iterdir()) == [peer.parent]
    assert not (home / "Library/LaunchAgents").exists()
    assert not (home / ".local/share/local-text").exists()
    assert not list(raycast.iterdir())


@pytest.fixture
def activation_environment(tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    module = load_dev_module("sayloom_activation_workflow")
    development_state = sys.modules[module.state_configuration.__module__]
    monkeypatch.setattr(
        development_state, "DEFAULT_CONFIG_ROOT", home / ".config/local-text/development"
    )
    prepare_maintenance(tmp_path / "unrelated/local-text.sqlite3", home)
    root = tmp_path / "states with spaces"
    peer_checkout = tmp_path / "peer-checkout"
    peer_checkout.mkdir()
    peer = write_foreign_state(root, name="active", repository=peer_checkout, port=7523)
    running = {"active"}

    def stop(state):
        was_running = state.name in running
        running.discard(state.name)
        return was_running

    monkeypatch.setattr(module, "verify_repository", lambda: None)
    monkeypatch.setattr(module, "service_is_loaded", lambda state: state.name in running)
    monkeypatch.setattr(module, "stop_service", stop)
    monkeypatch.setattr(module, "install_service", lambda state: running.add(state.name))
    monkeypatch.setattr(module, "verify_service", lambda state: None)
    monkeypatch.setattr(module, "port_is_available", lambda port: True)
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    raycast = tmp_path / "raycast"
    raycast.mkdir()
    activate = module.activate
    monkeypatch.setattr(
        module, "activate", lambda root, state: activate(root, state, raycast_directory=raycast)
    )
    return module, root, peer, running


def test_activate_infers_fresh_state_and_reuses_it_with_preserved_data(
    activation_environment, capsys
):
    module, root, peer, running = activation_environment
    arguments = module.parser().parse_args(["--state-root", str(root), "activate"])
    assert module.command(arguments) == 0
    state = module.state_for_current_checkout(root)
    assert state.name == module.default_state_name()
    assert state.port == 7523
    assert running == {"active", state.name}
    assert json.loads(peer.read_text())["port"] != 7523
    database = Path(state.state_directory) / "local-text.sqlite3"
    module.require_maintenance(database)
    with sqlite3.connect(database) as connection:
        connection.executescript(
            "CREATE TABLE activation_preservation(value TEXT);"
            "INSERT INTO activation_preservation VALUES ('synthetic retained record');"
        )
    assert module.command(arguments) == 0
    assert module.state_for_current_checkout(root) == state
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT value FROM activation_preservation").fetchall() == [
            ("synthetic retained record",)
        ]
    safety = SafetyStore.for_database(database)
    with safety.operation() as operation:
        snapshots = [item for item in operation.data["snapshots"] if item["state"] == "live"]
        assert len(snapshots) == 1
        assert snapshots[0]["retention_days"] == 30
        backup = safety.root / snapshots[0]["members"][0]["path"]
    with sqlite3.connect(backup) as connection:
        assert connection.execute("SELECT value FROM activation_preservation").fetchall() == [
            ("synthetic retained record",)
        ]
    assert "http://127.0.0.1:7523" in capsys.readouterr().out


def test_remove_then_activate_replaces_only_selected_backup_registration(activation_environment):
    module, root, peer, running = activation_environment
    activate = module.parser().parse_args(["--state-root", str(root), "activate"])
    assert module.command(activate) == 0
    state = module.state_for_current_checkout(root)
    database = Path(state.state_directory) / "local-text.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE removed_state_data(value INTEGER)")
    registry = module.maintenance_root() / "registry.json"
    original = json.loads(registry.read_text())
    selected = next(item for item in original["states"] if item["database"] == str(database))
    retained = [item for item in original["states"] if item != selected]
    unrelated = Path(retained[0]["root"]) / "safety.json"
    peer_before = peer.read_bytes()
    preserved = {
        path: path.read_bytes()
        for path in [unrelated, *module.maintenance_root().glob("*.py"),
                     *Path.home().glob("Library/LaunchAgents/*.plist")]
    }

    remove = module.parser().parse_args(["--state-root", str(root), "remove", "--yes"])
    assert module.command(remove) == 0
    assert not Path(state.state_directory).exists()
    assert running == {"active"}
    assert json.loads(registry.read_text()) == {"version": 1, "states": retained}
    assert {path: path.read_bytes() for path in preserved} == preserved
    assert peer.read_bytes() == peer_before

    assert module.command(activate) == 0
    assert module.state_for_current_checkout(root) == state
    module.require_maintenance(database)
    with sqlite3.connect(database) as connection:
        assert connection.execute(
            "SELECT name FROM sqlite_master WHERE name = 'removed_state_data'"
        ).fetchall() == []
    current = json.loads(registry.read_text())["states"]
    enrolled = next(item for item in current if item["database"] == str(database))
    assert enrolled["lineage_id"] != selected["lineage_id"]
    assert [item for item in current if item != enrolled] == retained
    assert {path: path.read_bytes() for path in preserved} == preserved


@pytest.mark.parametrize("failure", ["busy", "deletion"])
def test_failed_remove_preserves_backup_registration(activation_environment, monkeypatch, failure):
    module, root, peer, running = activation_environment
    state = module.create_state(root, "selected", unused_port())
    prepare_maintenance(Path(state.state_directory) / "local-text.sqlite3", Path.home())
    registry = module.maintenance_root() / "registry.json"
    original = registry.read_bytes()
    with (registry.parent / "registry.lock").open("a") as lock:
        if failure == "busy":
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        else:
            def refuse_deletion(directory):
                raise OSError("synthetic deletion failure")
            monkeypatch.setattr(module.shutil, "rmtree", refuse_deletion)
        with pytest.raises((OSError, module.SafetyError, SystemExit)):
            module.remove_state(root, state, confirmed=True)
    assert (Path(state.state_directory) / "state.json").is_file()
    assert registry.read_bytes() == original
    assert running == {"active"}


def test_activate_first_installation_requires_consent_once(activation_environment, monkeypatch):
    module, root, peer, running = activation_environment
    maintenance = module.maintenance_root()
    for name in ("maintenance.py", "managed_backups.py", "correction_deletion.py"):
        (maintenance / name).unlink()
    plist = Path.home() / "Library/LaunchAgents" / f"{module.MAINTENANCE_LABEL}.plist"
    plist.unlink()
    # Exercise the real installer and pinned controller with launchd replaced at the OS boundary.
    launchctl = Path.home() / "fixture-bin/launchctl"
    launchctl.write_text(
        f"#!{sys.executable}\n"
        "import plistlib, sys\nfrom pathlib import Path\n"
        f"plist = Path({str(plist)!r})\n"
        "if sys.argv[1] == 'bootstrap':\n"
        "    assert sys.argv[3] == str(plist)\n"
        "elif sys.argv[1] == 'print':\n"
        "    print('arguments = {')\n"
        "    print(*plistlib.loads(plist.read_bytes())['ProgramArguments'], sep=chr(10))\n"
        "    print('}')\n"
        "else: sys.exit(2)\n"
    )
    prompts = []
    monkeypatch.setattr(module.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda prompt: prompts.append(prompt) or "y")
    arguments = module.parser().parse_args(["--state-root", str(root), "activate"])
    assert module.command(arguments) == 0
    assert len(prompts) == 1
    assert plist.exists()
    original = {path.name: path.read_bytes() for path in maintenance.glob("*.py")}
    assert module.command(arguments) == 0
    assert len(prompts) == 1
    assert {path.name: path.read_bytes() for path in maintenance.glob("*.py")} == original
    assert running == {"active", module.state_for_current_checkout(root).name}


def test_activate_upgrades_supported_schema_after_preserving_existing_database(
    activation_environment
):
    from alembic import command

    from local_text.admin import _alembic_config
    from local_text.database import SCHEMA_REVISION

    module, root, peer, running = activation_environment
    state = module.create_state(root, "selected", unused_port())
    database = Path(state.state_directory) / "local-text.sqlite3"
    command.upgrade(_alembic_config(f"sqlite:///{database}"), "0008_personal_corrections_v3")
    with sqlite3.connect(database) as connection:
        connection.executescript(
            "CREATE TABLE activation_preservation(value INTEGER);"
            "INSERT INTO activation_preservation VALUES (37);"
        )
    assert module.command(
        module.parser().parse_args(["--state-root", str(root), "activate"])
    ) == 0
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT version_num FROM alembic_version").fetchone() == (
            SCHEMA_REVISION,
        )
        assert connection.execute("SELECT value FROM activation_preservation").fetchall() == [(37,)]
    safety = SafetyStore.for_database(database)
    with safety.operation() as operation:
        snapshot = operation.data["snapshots"][0]
        assert snapshot["schema_revision"] == "0008_personal_corrections_v3"
        backup = safety.root / snapshot["members"][0]["path"]
    with sqlite3.connect(backup) as connection:
        assert connection.execute("SELECT version_num FROM alembic_version").fetchone() == (
            "0008_personal_corrections_v3",
        )
        assert connection.execute("SELECT value FROM activation_preservation").fetchall() == [(37,)]


@pytest.mark.parametrize("failure", ["controller", "schema", "maintenance", "migration"])
def test_activate_preparation_failure_does_not_displace_active_state(
    activation_environment, monkeypatch, failure
):
    module, root, peer, running = activation_environment
    state = module.create_state(root, "selected", unused_port())
    original_peer = peer.read_bytes()
    original_state = (Path(state.state_directory) / "state.json").read_bytes()
    if failure == "controller":
        controller = module.maintenance_root() / "maintenance.py"
        controller.write_text("raise SystemExit(2)\n")
        original_controller = controller.read_bytes()
    elif failure == "schema":
        database = Path(state.state_directory) / "local-text.sqlite3"
        with sqlite3.connect(database) as connection:
            connection.execute("CREATE TABLE unversioned(value TEXT)")
    elif failure == "maintenance":
        with SafetyStore.for_database(
            Path(state.state_directory) / "local-text.sqlite3"
        ).operation(create=True) as safety:
            safety.prepare(entry_ids=[str(uuid4())], generation_floor=1)
    else:
        def fail_migration(state):
            raise module.SafetyError("synthetic migration failure")
        monkeypatch.setattr(module, "initialize", fail_migration)
    arguments = module.parser().parse_args(["--state-root", str(root), "activate"])
    with pytest.raises((SystemExit, subprocess.CalledProcessError, module.SafetyError)):
        module.command(arguments)
    assert running == {"active"}
    assert peer.read_bytes() == original_peer
    assert (Path(state.state_directory) / "state.json").read_bytes() == original_state
    if failure == "controller":
        assert controller.read_bytes() == original_controller


def test_help_lists_checkout_service_database_and_cleanup_commands() -> None:
    result = subprocess.run(
        [str(REPOSITORY_ROOT / "scripts/dev.py"), "--help"],
        cwd=REPOSITORY_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    for command_name in (
        "status",
        "create",
        "initialize",
        "restart",
        "activate",
        "logs",
        "list",
        "migrate-state-root",
        "remove",
        "db",
    ):
        assert command_name in result.stdout
    assert "evidence-package" not in result.stdout
    assert "Running without a command is equivalent to status" in result.stdout
    list_help = run_dev(Path("unused"), "list", "--help")
    assert list_help.returncode == 0
    assert "--prune" in list_help.stdout
    assert "without confirmation" in " ".join(list_help.stdout.split())
    for removed_command in ("prune", "retire"):
        assert run_dev(Path("unused"), removed_command).returncode != 0

    logs_help = run_dev(Path("unused"), "logs", "--help")
    assert logs_help.returncode == 0
    assert any(
        line.strip().startswith(("-n LINES, --lines LINES", "-n, --lines LINES"))
        for line in logs_help.stdout.splitlines()
    )
    assert "-f, --follow" in logs_help.stdout
    assert "--provider-traffic" in logs_help.stdout
    assert "default: 100" in logs_help.stdout
    normalized_help = " ".join(logs_help.stdout.split())
    assert "Valid JSON entries are indented" in normalized_help
    assert "private filesystem paths" in normalized_help
    assert "exact request and response content, including dictated/transcribed text" in (
        normalized_help
    )


def test_help_describes_configuration_preflight() -> None:
    top_level_help = run_dev(Path("unused"), "--help")
    assert top_level_help.returncode == 0
    assert "preflight" in top_level_help.stdout
    assert "check configuration before costly restart verification" in top_level_help.stdout

    preflight_help = run_dev(Path("unused"), "preflight", "--help")
    assert preflight_help.returncode == 0
    assert "check configuration before costly restart verification" in preflight_help.stdout.lower()


def test_provider_traffic_diagnostics_marker_is_temporary_and_exclusively_locked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0

    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_dev_provider_traffic_script", REPOSITORY_ROOT / "scripts/dev.py"
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)

    marker = state_root / "selected/.provider-traffic-diagnostics"
    marker.write_text(str(os.getpid()))
    observed: list[tuple[int, bool]] = []

    def observe_logs(state, *, lines: int, follow: bool) -> None:
        assert marker.read_text() == str(os.getpid())
        assert marker.stat().st_mode & 0o777 == 0o600
        with marker.open() as contender:
            with pytest.raises(BlockingIOError):
                fcntl.flock(contender, fcntl.LOCK_SH | fcntl.LOCK_NB)
        observed.append((lines, follow))

    module.show_logs = observe_logs
    arguments = module.parser().parse_args(
        ["--state-root", str(state_root), "logs", "--provider-traffic"]
    )

    assert module.command(arguments) == 0
    assert not marker.exists()
    assert observed == [(100, True)]
    warning = capsys.readouterr().out
    assert "exact dictated/transcribed text" in warning
    assert "Press Ctrl-C" in warning


def test_supacode_lifecycle_initializes_runs_and_deletes_without_archiving() -> None:
    configuration = json.loads((REPOSITORY_ROOT / "supacode.json").read_text())

    assert configuration["setupScript"] == "scripts/dev.py init"
    assert configuration["runScript"] == "scripts/dev.py restart"
    assert configuration["deleteScript"] == "scripts/dev.py remove --all --yes"
    assert "archiveScript" not in configuration


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("repository_root", "/tmp/another-checkout", "different checkout"),
        ("state_directory", "/tmp/outside-state-root", "outside its selected"),
        ("label", "local.local-text.development.other", "invalid service label"),
        ("port", 700, "invalid loopback port"),
        ("port", 7532, "reserved production port"),
    ],
)
def test_state_manifest_rejects_changed_bindings(
    tmp_path: Path, field: str, value: str | int, message: str
) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    manifest_path = state_root / "selected/state.json"
    manifest = json.loads(manifest_path.read_text())
    manifest[field] = value
    manifest_path.write_text(json.dumps(manifest))

    rejected = run_dev(state_root, "status", "--state", "selected")
    assert rejected.returncode != 0
    assert message in rejected.stderr


def test_state_rejects_unknown_and_root_escaping_selection(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    unknown = run_dev(state_root, "status", "--state", "missing")
    assert unknown.returncode != 0
    assert "unknown state" in unknown.stderr

    state_root.mkdir()
    (state_root / "escaped").symlink_to(tmp_path)
    escaped = run_dev(state_root, "status", "--state", "escaped")
    assert escaped.returncode != 0
    assert "outside the development-state root" in escaped.stderr


@pytest.mark.parametrize(
    "key",
    [
        "LOCAL_TEXT_DATABASE_PATH",
        "LOCAL_TEXT_CLEANUP_ROUTE_ORDRE",
        "OPENAI_API_KEY",
    ],
)
@pytest.mark.parametrize("command", ["preflight", "status"])
def test_configuration_warns_and_ignores_unknown_entries(
    tmp_path: Path, key: str, command: str
) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    home = tmp_path / "home"
    shared = home / ".config/local-text/development/environment"
    selected = state_root / "selected/environment"
    shared.parent.mkdir(parents=True)
    for path, model in ((shared, "shared-model"), (selected, "selected-model")):
        path.write_text(
            "# synthetic configuration\n"
            f"{key}=synthetic-secret\n"
            f"LOCAL_TEXT_GEMINI_MODEL={model}\n"
        )
        path.chmod(0o600)
    environment = {**os.environ, "HOME": str(home)}
    assert run_dev(state_root, "init", environment=environment).returncode == 0

    result = run_dev(
        state_root, command, "--state", "selected", environment=environment
    )

    assert result.returncode == 0, result.stderr
    assert result.stderr.splitlines() == [
        f"warning: ignoring unknown environment variable {key} at {selected}:2",
        f"warning: ignoring unknown environment variable {key} at {shared}:2",
    ]
    assert "synthetic-secret" not in result.stdout + result.stderr
    assert f"{key}=" not in result.stdout + result.stderr
    if command == "status":
        assert "Gemini model: selected-model" in result.stdout
        assert "Cleanup route order: legacy Gemini-only" in result.stdout
        assert "OpenAI credential: missing" in result.stdout


def test_configuration_preflight_accepts_valid_shared_and_state_entries(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    home = tmp_path / "home"
    shared = home / ".config/local-text/development/environment"
    selected = state_root / "selected/environment"
    shared.parent.mkdir(parents=True)
    shared.write_text("LOCAL_TEXT_GEMINI_MODEL=shared-synthetic-value\n")
    selected.write_text("LOCAL_TEXT_GEMINI_MODEL=state-synthetic-value\n")
    shared.chmod(0o600)
    selected.chmod(0o600)

    result = run_dev(
        state_root,
        "preflight",
        "--state",
        "selected",
        environment={**os.environ, "HOME": str(home)},
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout == "Configuration ready for isolated-state restart: selected\n"
    assert "synthetic-value" not in result.stdout
    assert "synthetic-value" not in result.stderr


@pytest.mark.parametrize(
    ("contents", "diagnostic"),
    [
        ("not-an-environment-entry=synthetic-secret\n", "invalid environment entry"),
        (
            "LOCAL_TEXT_GEMINI_MODEL=first-synthetic-secret\n"
            "LOCAL_TEXT_GEMINI_MODEL=second-synthetic-secret\n",
            "duplicate environment entry",
        ),
    ],
)
def test_configuration_preflight_reports_safe_remediation_for_invalid_entries(
    tmp_path: Path, contents: str, diagnostic: str
) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    home = tmp_path / "home"
    shared = home / ".config/local-text/development/environment"
    shared.parent.mkdir(parents=True)
    shared.write_text(contents)
    shared.chmod(0o600)

    result = run_dev(
        state_root,
        "preflight",
        "--state",
        "selected",
        environment={**os.environ, "HOME": str(home)},
    )

    assert result.returncode != 0
    assert diagnostic in result.stderr
    assert f"{shared}:" in result.stderr
    assert "then run scripts/dev.py preflight" in result.stderr
    assert "synthetic-secret" not in result.stdout
    assert "synthetic-secret" not in result.stderr


def test_restart_preflights_configuration_before_repository_verification(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = load_dev_module("sayloom_dev_preflight_script")
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    selected = module.load_state(state_root, "selected")

    def reject_configuration(_state: object) -> None:
        module.fail("synthetic configuration failure")

    monkeypatch.setattr(module, "state_configuration", reject_configuration)
    monkeypatch.setattr(
        module,
        "verify_repository",
        lambda: pytest.fail("repository verification must not run"),
    )
    monkeypatch.setattr(
        module,
        "stop_service",
        lambda _state: pytest.fail("service must not be stopped"),
    )

    with pytest.raises(SystemExit, match="synthetic configuration failure"):
        module.restart(selected)


def test_development_never_stops_same_label_loaded_from_another_state_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = load_dev_module("sayloom_dev_service_ownership")
    root = tmp_path / "selected-states"
    assert run_dev(root, "create", "selected").returncode == 0
    selected = module.load_state(root, "selected")
    arguments = [
        str(REPOSITORY_ROOT / "scripts/run-development.sh"),
        "--state-root",
        str(tmp_path / "other-states"),
        "--state",
        selected.name,
        "--label",
        selected.label,
        "--port",
        str(selected.port),
    ]
    monkeypatch.setattr(sys, "platform", "darwin")

    def launchctl(command, **kwargs):
        if command[1] == "print":
            return subprocess.CompletedProcess(
                command, 0, "arguments = {\n" + "\n".join(arguments) + "\n}\n", ""
            )
        pytest.fail("must not stop a service loaded from another state root")

    monkeypatch.setattr(module.subprocess, "run", launchctl)
    with pytest.raises(SystemExit, match="does not belong to the selected state"):
        module.stop_service(selected)


@pytest.mark.parametrize("other_root", [False, True])
def test_remove_only_owns_the_selected_state_roots_service_plist(
    tmp_path: Path,
    other_root: bool,
) -> None:
    root = tmp_path / "states"
    home = tmp_path / "synthetic-home"
    assert run_dev(root, "create", "selected").returncode == 0
    manifest = json.loads((root / "selected/state.json").read_text())
    plist = home / "Library/LaunchAgents" / f"{manifest['label']}.plist"
    plist.parent.mkdir(parents=True)
    plist.write_bytes(
        plistlib.dumps(
            {
                "Label": manifest["label"],
                "ProgramArguments": [
                    str(REPOSITORY_ROOT / "scripts/run-development.sh"),
                    "--state-root",
                    str(tmp_path / "another-root" if other_root else root),
                    "--state",
                    "selected",
                    "--label",
                    manifest["label"],
                    "--port",
                    str(manifest["port"]),
                ],
            }
        )
    )
    before = plist.read_bytes()
    result = run_dev(root, "remove", "--yes")
    if other_root:
        assert result.returncode != 0
        assert "does not belong to the selected state" in result.stderr
        assert plist.read_bytes() == before
        assert (root / "selected/state.json").is_file()
    else:
        assert result.returncode == 0, result.stderr
        assert not plist.exists()
        assert not (root / "selected").exists()


@pytest.mark.parametrize("other_installation", [False, True])
def test_development_database_commands_ignore_other_installation_paths(
    tmp_path: Path,
    other_installation: bool,
) -> None:
    home = tmp_path / "home"
    other = home / ".config/local-text/stable/environment.json"
    if other_installation:
        other.parent.mkdir(parents=True)
        other.write_text("not valid Stable configuration\n")
    root = tmp_path / "states"
    environment = {
        **os.environ,
        "HOME": str(home),
        "LOCAL_TEXT_PROFILE": "release",
        "LOCAL_TEXT_DATABASE_PATH": str(tmp_path / "other.sqlite3"),
        "LOCAL_TEXT_RAYCAST_DIRECTORY": str(other),
        "UV_PROJECT_ENVIRONMENT": str(tmp_path / "other-venv"),
        "PYTHONPATH": str(tmp_path / "other-source"),
    }
    created = run_dev(root, "create", "selected", environment=environment)
    assert created.returncode == 0, created.stderr
    initialized = run_dev(root, "db", "init", environment=environment)
    assert initialized.returncode == 0, initialized.stderr
    status = run_dev(root, "status", environment=environment)
    assert status.returncode == 0, status.stderr
    assert '"state": "current"' in status.stdout
    assert (root / "selected/local-text.sqlite3").is_file()
    assert not (tmp_path / "other.sqlite3").exists()
    assert not (tmp_path / "other-venv").exists()
    assert other.exists() is other_installation
    if other_installation:
        assert other.read_text() == "not valid Stable configuration\n"


@pytest.mark.parametrize(
    "providers", [("GEMINI",), ("OPENAI",), ("OPENROUTER",), ("GEMINI", "OPENAI", "OPENROUTER")]
)
def test_runtime_environment_passes_supported_runtime_configuration(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    providers: tuple[str, ...],
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", os.environ["PATH"])
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    manifest = json.loads((state_root / "selected/state.json").read_text())
    config_root = tmp_path / "home/.config/local-text/development"
    environment_path = config_root / "environment"
    environment_path.parent.mkdir(parents=True)
    shared_values = {"LOCAL_TEXT_CLEANUP_ROUTE_ATTEMPT_SECONDS": "18,12"}
    for provider in providers:
        shared_values[f"LOCAL_TEXT_{provider}_API_KEY"] = f"synthetic-{provider}-key"
        shared_values[f"LOCAL_TEXT_{provider}_MODEL"] = f"shared-{provider}-model"
    if "OPENROUTER" in providers:
        shared_values["LOCAL_TEXT_OPENROUTER_MODELS"] = "openai/gpt-4.1,openai/gpt-4.1-mini"
        shared_values["LOCAL_TEXT_OPENROUTER_ENDPOINTS"] = "azure,azure"
    environment_path.write_text(
        "LOCAL_TEXT_CLEANUP_ROUTE_ORDRE=openai\n"
        "OPENAI_API_KEY=synthetic-ignored-key\n"
        + "".join(f"{key}={value}\n" for key, value in shared_values.items())
    )
    environment_path.chmod(0o600)
    selected_values = {
        f"LOCAL_TEXT_{provider}_MODEL": f"selected-{provider}-model" for provider in providers
    }
    if "OPENROUTER" in providers:
        selected_values["LOCAL_TEXT_OPENROUTER_ENDPOINTS"] = "azure,azure/swedencentral"
    selected_path = state_root / "selected/environment"
    selected_path.write_text(
        "LOCAL_TEXT_DATABASE_PATH=synthetic-ignored-path\n"
        + "".join(f"{key}={value}\n" for key, value in selected_values.items())
    )
    selected_path.chmod(0o600)
    for provider in ("GEMINI", "OPENAI", "OPENROUTER"):
        monkeypatch.setenv(f"LOCAL_TEXT_{provider}_API_KEY", "ambient-must-not-leak")
    monkeypatch.setenv("OPENROUTER_API_KEY", "ambient-must-not-leak")
    for key in ("LOCAL_TEXT_RAYCAST_DIRECTORY", "UV_PROJECT_ENVIRONMENT", "PYTHONPATH"):
        monkeypatch.setenv(key, str(tmp_path / "irrelevant-other-installation"))
    monkeypatch.setenv("PYTEST_ADDOPTS", "-k unrelated_selection")

    scripts = str(REPOSITORY_ROOT / "scripts")
    sys.path.insert(0, scripts)
    try:
        specification = importlib.util.spec_from_file_location(
            "sayloom_run_development_script",
            REPOSITORY_ROOT / "scripts/run-development.py",
        )
        assert specification is not None and specification.loader is not None
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
    finally:
        sys.path.remove(scripts)

    development_state = sys.modules[module.state_environment.__module__]
    monkeypatch.setattr(development_state, "DEFAULT_CONFIG_ROOT", config_root)
    captured_environment: dict[str, str] = {}

    def capture_execve(
        executable: Path, arguments: list[str], environment: dict[str, str]
    ) -> None:
        captured_environment.update(environment)
        raise RuntimeError("execution intercepted")

    monkeypatch.setattr(module.os, "execve", capture_execve)
    prepare_maintenance(state_root / "selected/local-text.sqlite3", Path.home())
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run-development.py",
            "--state-root",
            str(state_root),
            "--state",
            "selected",
            "--label",
            manifest["label"],
            "--port",
            str(manifest["port"]),
        ],
    )

    with pytest.raises(RuntimeError, match="execution intercepted"):
        module.main()

    assert captured_environment["LOCAL_TEXT_CLEANUP_ROUTE_ATTEMPT_SECONDS"] == "18,12"
    for key, value in {**shared_values, **selected_values}.items():
        assert captured_environment[key] == value
    for provider in {"GEMINI", "OPENAI", "OPENROUTER"} - set(providers):
        assert f"LOCAL_TEXT_{provider}_API_KEY" not in captured_environment
    assert "OPENROUTER_API_KEY" not in captured_environment
    assert "OPENAI_API_KEY" not in captured_environment
    assert "LOCAL_TEXT_DATABASE_PATH" not in captured_environment
    assert "LOCAL_TEXT_CLEANUP_ROUTE_ORDRE" not in captured_environment
    assert "LOCAL_TEXT_CLEANUP_ROUTE_ORDER" not in captured_environment
    assert "LOCAL_TEXT_RAYCAST_DIRECTORY" not in captured_environment
    assert "UV_PROJECT_ENVIRONMENT" not in captured_environment
    assert "PYTHONPATH" not in captured_environment
    assert "PYTEST_ADDOPTS" not in captured_environment
    assert captured_environment["LOCAL_TEXT_PORT"] == str(manifest["port"])
    warnings = capsys.readouterr().err
    assert warnings.splitlines() == [
        "warning: ignoring unknown environment variable LOCAL_TEXT_DATABASE_PATH "
        f"at {selected_path}:1",
        "warning: ignoring unknown environment variable LOCAL_TEXT_CLEANUP_ROUTE_ORDRE "
        f"at {environment_path}:1",
        "warning: ignoring unknown environment variable OPENAI_API_KEY "
        f"at {environment_path}:2",
    ]
    assert "synthetic-ignored" not in warnings
    assert captured_environment["LOCAL_TEXT_PROVIDER_TRAFFIC_DIAGNOSTICS_FILE"] == str(
        state_root / "selected/.provider-traffic-diagnostics"
    )


def test_shared_configuration_is_overridden_by_checkout_state_without_printing_secret(
    tmp_path: Path,
) -> None:
    state_root = tmp_path / "states"
    assert run_dev(state_root, "create", "selected").returncode == 0
    manifest = json.loads((state_root / "selected/state.json").read_text())
    checkout_id = manifest["label"].split(".")[-2]
    home = tmp_path / "home"
    config_root = home / ".config/local-text/development"
    shared = config_root / "environment"
    legacy = config_root / f"states/{checkout_id}/selected/environment"
    selected = state_root / "selected/environment"
    shared.parent.mkdir(parents=True)
    legacy.parent.mkdir(parents=True)
    secret = "synthetic-secret-not-for-output"
    openai_secret = "synthetic-openai-secret-not-for-output"
    openrouter_secret = "synthetic-openrouter-secret-not-for-output"
    shared.write_text(
        f"LOCAL_TEXT_GEMINI_API_KEY={secret}\n"
        "LOCAL_TEXT_GEMINI_MODEL=shared-model\n"
        "LOCAL_TEXT_GEMINI_QUOTA_GROUP_ID=gemini-paid-project\n"
        f"LOCAL_TEXT_OPENAI_API_KEY={openai_secret}\n"
        "LOCAL_TEXT_OPENAI_MODEL=gpt-5.6-luna\n"
        "LOCAL_TEXT_OPENAI_QUOTA_GROUP_ID=openai-paid-project\n"
        f"LOCAL_TEXT_OPENROUTER_API_KEY={openrouter_secret}\n"
        "LOCAL_TEXT_OPENROUTER_MODEL=qwen/qwen3-30b-a3b-instruct-2507\n"
        "LOCAL_TEXT_OPENROUTER_MODELS=openai/gpt-4.1,openai/gpt-4.1-mini\n"
        "LOCAL_TEXT_OPENROUTER_ENDPOINTS=azure,azure/swedencentral\n"
        "LOCAL_TEXT_CLEANUP_ROUTE_ORDER=gemini,openai\n"
        "LOCAL_TEXT_CLEANUP_PAID_DATA_ACKNOWLEDGEMENT=paid-external-cleanup-v1\n"
    )
    legacy.write_text("LOCAL_TEXT_GEMINI_MODEL=selected-model\n")
    shared.chmod(0o600)
    legacy.chmod(0o600)
    environment = {**os.environ, "HOME": str(home)}

    status = run_dev(
        state_root,
        "status",
        "--state",
        "selected",
        environment=environment,
    )
    assert status.returncode == 1
    assert f"Shared configuration: {shared} (present)" in status.stdout
    assert f"State configuration: {legacy} (present; moves on init or restart)" in status.stdout
    assert "Gemini credential: configured" in status.stdout
    assert "Gemini model: selected-model" in status.stdout
    assert "Cleanup route order: gemini,openai" in status.stdout
    assert "Gemini quota group: configured" in status.stdout
    assert "OpenAI credential: configured" in status.stdout
    assert "OpenAI model: gpt-5.6-luna" in status.stdout
    assert "OpenAI quota group: configured" in status.stdout
    assert "OpenRouter credential: configured" in status.stdout
    assert "OpenRouter model: qwen/qwen3-30b-a3b-instruct-2507" in status.stdout
    assert "Paid-data acknowledgement: configured" in status.stdout
    assert secret not in status.stdout
    assert secret not in status.stderr
    assert openai_secret not in status.stdout
    assert openai_secret not in status.stderr
    assert openrouter_secret not in status.stdout
    assert openrouter_secret not in status.stderr

    initialized = run_dev(
        state_root,
        "init",
        environment=environment,
    )
    assert initialized.returncode == 0
    assert selected.read_text() == "LOCAL_TEXT_GEMINI_MODEL=selected-model\n"
    assert not legacy.exists()

    shared.chmod(0o644)
    insecure = run_dev(
        state_root,
        "status",
        "--state",
        "selected",
        environment=environment,
    )
    assert insecure.returncode != 0
    assert "must have mode 0600" in insecure.stderr


def test_runtime_helpers_require_explicit_state_selection(tmp_path: Path) -> None:
    state_root = tmp_path / "states"
    development = run_dev(state_root)
    assert development.returncode == 0
    assert "No development state for this checkout" in development.stdout

    for script_name in ("run-development.py", "render-launchd-plist.py"):
        result = subprocess.run(
            [
                str(REPOSITORY_ROOT / "scripts" / script_name),
                "--state-root",
                str(state_root),
            ],
            cwd=REPOSITORY_ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode != 0

    startup = (REPOSITORY_ROOT / "scripts/run-development.sh").read_text()
    assert "LOCAL_TEXT_STATE_DIRECTORY" not in startup
    assert "local_text.admin" not in startup
    assert "alembic" not in startup
    assert "migrate-state-root" not in startup


def test_normal_runtime_does_not_migrate_legacy_state_files(tmp_path: Path) -> None:
    legacy_root = tmp_path / "application-support/dev-states"
    destination_root = tmp_path / "xdg-data/local-text/dev-states"
    manifest_path = write_foreign_state(
        legacy_root,
        name="legacy",
        repository=REPOSITORY_ROOT,
        port=unused_port(),
    )
    manifest = json.loads(manifest_path.read_text())

    result = subprocess.run(
        [
            str(REPOSITORY_ROOT / "scripts/run-development.py"),
            "--state-root",
            str(destination_root),
            "--state",
            "legacy",
            "--label",
            manifest["label"],
            "--port",
            str(manifest["port"]),
        ],
        cwd=REPOSITORY_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "unknown state 'legacy'" in result.stderr
    assert manifest_path.is_file()
    assert not (destination_root / "legacy").exists()
