#!/usr/bin/env python3
"""Explicit per-user managed-backup registration and stopped-app maintenance.

Installation and registration are operational actions, never normal startup.
"""

import argparse
import fcntl
import json
import os
import plistlib
import subprocess
import sys
from pathlib import Path

if Path(__file__).parent.name == "scripts":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/local_text"))
else:
    sys.path.insert(0, str(Path(__file__).absolute().parent))

from managed_backups import (
    MAINTENANCE_LABEL,
    SafetyError,
    SafetyStore,
    maintenance_root,
    private_path,
    read_json,
    run_maintenance,
    write_json,
)

LABEL = MAINTENANCE_LABEL


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=maintenance_root())
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("capabilities")
    run = commands.add_parser("run")
    run.add_argument("--database", type=Path, help="maintain only this exactly registered database")
    registration = commands.add_parser("register")
    registration.add_argument("--database", type=Path, required=True)
    commands.add_parser("install-agent")
    arguments = parser.parse_args()
    if arguments.command == "capabilities":
        print(json.dumps({"selected_state_maintenance": 1}))
        return 0
    root = arguments.root.expanduser().absolute()
    try:
        if arguments.command != "run":
            root.mkdir(mode=0o700, parents=True, exist_ok=True)
        private_path(root, directory=True)
        descriptor = os.open(
            root / "registry.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600
        )
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            registry = root / "registry.json"
            if arguments.command == "register":
                database = arguments.database.expanduser().absolute()
                if database.exists() or database.is_symlink():
                    private_path(database, restricted=False)
                else:
                    private_path(database.parent, directory=True)
                store = SafetyStore.for_database(database)
                with store.operation(create=True) as safety:
                    safety.reconcile_database(database)
                    state = {
                        "root": str(store.root), "database": str(database),
                        "lineage_id": safety.lineage_id,
                    }
                value = read_json(registry) if registry.exists() else {"version": 1, "states": []}
                if any(
                    item["root"] == str(store.root) and item != state for item in value["states"]
                ):
                    raise SafetyError("state registration requires reviewed reconciliation")
                if state not in value["states"]:
                    value["states"].append(state)
                write_json(registry, value)
                print(json.dumps({"registered_state_id": state["lineage_id"]}))
            elif arguments.command == "run":
                database = (
                    arguments.database.expanduser().absolute() if arguments.database else None
                )
                print(json.dumps(run_maintenance(registry, database=database)))
            else:
                # Pin the controller and stdlib module outside mutable checkouts.
                source = Path(__file__).absolute()
                module = Path(sys.modules["managed_backups"].__file__)
                plist = Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"
                if plist.exists() or plist.is_symlink():
                    raise SafetyError("existing maintenance agent requires reviewed replacement")
                for name, contents in (
                    ("maintenance.py", source.read_bytes()),
                    ("managed_backups.py", module.read_bytes()),
                    (
                        "correction_deletion.py",
                        (module.parent / "correction_deletion.py").read_bytes(),
                    ),
                ):
                    destination = root / name
                    if destination.exists():
                        private_path(destination)
                    output = os.open(
                        destination, os.O_CREAT | os.O_TRUNC | os.O_WRONLY | os.O_NOFOLLOW, 0o600
                    )
                    with os.fdopen(output, "wb") as stream:
                        stream.write(contents)
                        stream.flush()
                        os.fsync(stream.fileno())
                plist.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                value = {
                    "Label": LABEL,
                    "ProgramArguments": [
                        str(Path(sys.executable).resolve()), str(root / "maintenance.py"),
                        "--root", str(root), "run",
                    ],
                    "RunAtLoad": True, "StartInterval": 3600,
                    "ProcessType": "Background", "Umask": 0o077,
                }
                output = os.open(plist, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
                with os.fdopen(output, "wb") as stream:
                    plistlib.dump(value, stream)
                    stream.flush()
                    os.fsync(stream.fileno())
                fcntl.flock(descriptor, fcntl.LOCK_UN)
                subprocess.run(
                    ["launchctl", "bootstrap", f"gui/{os.getuid()}", str(plist)], check=True,
                    capture_output=True,
                )
                print(json.dumps({"agent_installed": True, "interval_seconds": 3600}))
        finally:
            os.close(descriptor)
    except (OSError, ValueError, KeyError, SafetyError, subprocess.SubprocessError) as error:
        print(str(error) if isinstance(error, SafetyError) else "managed maintenance unavailable",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
