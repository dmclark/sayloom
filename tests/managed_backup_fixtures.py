"""Synthetic maintenance setup for controller tests, with no real launchd calls."""

import json
import os
import plistlib
import shutil
import sys
from pathlib import Path

from local_text.managed_backups import (
    MAINTENANCE_LABEL,
    SafetyStore,
    run_maintenance,
    write_json,
)

REPOSITORY = Path(__file__).resolve().parents[1]


def prepare_maintenance(database: Path, home: Path, environment: dict | None = None) -> None:
    """Model an explicitly registered state and a loaded, healthy fake agent.

    The real readiness gate still checks the registry, journal, deadlines,
    status, private pinned files and loaded arguments. Only launchctl is fake.
    Registration may precede initialization of a synthetic database.
    """
    environment = os.environ if environment is None else environment
    database = database.absolute()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    database.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    root = home / ".local/share/local-text/managed-backup-maintenance"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with SafetyStore.for_database(database).operation(create=True) as safety:
        state = {
            "root": str(safety.store.root), "database": str(database),
            "lineage_id": safety.lineage_id,
        }
    registry = root / "registry.json"
    values = json.loads(registry.read_text()) if registry.exists() else {"version": 1, "states": []}
    if state not in values["states"]:
        values["states"].append(state)
    write_json(registry, values)
    for name, source in (
        ("maintenance.py", REPOSITORY / "scripts/managed-backup-maintenance.py"),
        ("managed_backups.py", REPOSITORY / "src/local_text/managed_backups.py"),
        ("correction_deletion.py", REPOSITORY / "src/local_text/correction_deletion.py"),
    ):
        destination = root / name
        if not destination.exists():
            with open(destination, "xb", opener=lambda p, f: os.open(p, f, 0o600)) as output:
                output.write(source.read_bytes())
    plist = home / "Library/LaunchAgents" / f"{MAINTENANCE_LABEL}.plist"
    plist.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not plist.exists():
        with open(plist, "xb", opener=lambda p, f: os.open(p, f, 0o600)) as output:
            plistlib.dump({
                "Label": MAINTENANCE_LABEL,
                "ProgramArguments": [
                    sys.executable, str(root / "maintenance.py"), "--root", str(root), "run",
                ],
                "RunAtLoad": True, "StartInterval": 3600,
            }, output)
    # Delegate application lifecycle only to the existing synthetic launchctl,
    # never to macOS launchctl, including in child controller processes.
    binary = home / "fixture-bin/launchctl"
    if not binary.exists():
        delegate = (
            shutil.which("launchctl", path=environment["PATH"])
            if environment.get("SYNTHETIC_SERVICE") else None
        )
        binary.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        binary.write_text(
            f"#!{sys.executable}\n"
            "import os, plistlib, sys\nfrom pathlib import Path\n"
            f"label = {MAINTENANCE_LABEL!r}\n"
            "if len(sys.argv) > 2 and sys.argv[2].endswith('/' + label):\n"
            "    if sys.argv[1] != 'print': sys.exit(2)\n"
            "    path = Path.home() / 'Library/LaunchAgents' / (label + '.plist')\n"
            "    value = plistlib.loads(path.read_bytes())\n"
            "    print('arguments = {')\n"
            "    print(*value['ProgramArguments'], sep=chr(10))\n"
            "    print('}')\n"
            "else:\n"
            f"    delegate = {delegate!r}\n"
            "    if delegate is None: sys.exit(3)\n"
            "    os.execv(delegate, [delegate, *sys.argv[1:]])\n"
        )
        binary.chmod(0o700)
    environment["PATH"] = str(binary.parent) + os.pathsep + environment["PATH"]
    run_maintenance(registry)


def controller_fixture_gate(real_gate):
    """Supply synthetic maintenance prerequisites, then execute the real gate."""
    def gate(database):
        prepare_maintenance(database, Path.home())
        return real_gate(database)

    return gate
