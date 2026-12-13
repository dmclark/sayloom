"""Private, text-free managed-backup catalog and deletion journal.

This module deliberately uses only the standard library: installed controllers
ship an immutable copy, while the application uses the packaged module.
All state changes require ``SafetyStore.operation`` before reserving SQLite.
"""

import fcntl
import hashlib
import json
import os
import plistlib
import re
import shutil
import sqlite3
import stat
import subprocess
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

MAX_GENERATION = 2**53 - 1
RETENTION_KEY = "LOCAL_TEXT_MANAGED_BACKUP_RETENTION_DAYS"
ID_FIELDS = ("entry_ids", "alias_ids", "episode_ids", "approval_ids")
MAINTENANCE_LABEL = "local.local-text.managed-backup-maintenance"


class SafetyError(RuntimeError):
    """Content-free failure: callers must not infer that a deletion rolled back."""


def utc_now() -> datetime:
    return datetime.now(UTC)


def timestamp(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise SafetyError("UTC clock required")
    return value.isoformat()


def retention_days(configuration: dict[str, str], now: datetime) -> int:
    value = configuration.get(RETENTION_KEY, "30")
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+", value):
        raise SafetyError("invalid managed backup retention")
    try:
        days = int(value)
        if days < 1:
            raise ValueError
        timestamp(now + timedelta(days=days))
    except (ValueError, OverflowError):
        raise SafetyError("invalid managed backup retention") from None
    return days


def private_path(path: Path, *, directory: bool = False, restricted: bool = True) -> None:
    """Refuse symlink traversal, foreign ownership and broad permissions."""
    for parent in (path, *path.parents):
        if parent.is_symlink():
            raise SafetyError("symlinked managed path")
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (
        not kind(info.st_mode) or info.st_uid != os.getuid()
        or (restricted and info.st_mode & 0o077)
    ):
        raise SafetyError("managed path must be private and owned")


def sync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def write_json(path: Path, value: dict) -> None:
    temporary = path.parent / f".{uuid4()}.tmp"
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, "w") as output:
            json.dump(value, output, sort_keys=True)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
        sync_directory(path.parent)
    finally:
        temporary.unlink(missing_ok=True)


def read_json(path: Path) -> dict:
    private_path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        with os.fdopen(descriptor) as source:
            value = json.load(source)
        if not isinstance(value, dict):
            raise ValueError
        return value
    except (ValueError, TypeError):
        raise SafetyError("invalid safety metadata") from None


def uuid_value(value: str) -> str:
    try:
        if str(UUID(value)) != value:
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise SafetyError("invalid opaque identifier") from None
    return value


def generation_value(value: int) -> int:
    if type(value) is not int or not 0 <= value <= MAX_GENERATION:
        raise SafetyError("invalid generation")
    return value


class SafetyStore:
    def __init__(self, root: Path, *, clock: Callable[[], datetime] = utc_now):
        self.root = Path(root).absolute()
        self.clock = clock

    @classmethod
    def for_database(cls, database: Path, **kwargs) -> "SafetyStore":
        # No resolve(): symlinks must be rejected, not canonicalized away.
        database = Path(database).absolute()
        key = hashlib.sha256(database.name.encode()).hexdigest()[:16]
        return cls(database.parent / f".managed-backups-{key}", **kwargs)

    @contextmanager
    def operation(self, *, create: bool = False) -> Iterator["SafetyOperation"]:
        created = False
        if not self.root.exists():
            if not create:
                raise SafetyError("missing safety state")
            private_path(self.root.parent, directory=True)
            self.root.mkdir(mode=0o700)
            sync_directory(self.root.parent)
            created = True
        private_path(self.root, directory=True)
        descriptor = os.open(
            self.root / "operation.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600
        )
        try:
            private_path(self.root / "operation.lock")
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise SafetyError("another state operation is active") from None
            path = self.root / "safety.json"
            if not path.exists():
                if not created:
                    raise SafetyError("missing safety journal")
                write_json(path, {
                    "version": 1, "lineage_id": str(uuid4()), "sequence": 0,
                    "generation_floor": 0, "oldest_checkpoint": 0,
                    "last_observed_utc": timestamp(self.clock()), "records": [], "snapshots": [],
                })
            operation = SafetyOperation(self, read_json(path))
            try:
                yield operation
            finally:
                operation.active = False
        finally:
            os.close(descriptor)


class SafetyOperation:
    """Lock-scoped interface. Do not keep an operation beyond its context."""

    def __init__(self, store: SafetyStore, data: dict):
        self.store, self.data, self.active = store, data, True
        try:
            if set(data) != {
                "version", "lineage_id", "sequence", "generation_floor", "oldest_checkpoint",
                "last_observed_utc", "records", "snapshots",
            } or data["version"] != 1:
                raise ValueError
            uuid_value(data["lineage_id"])
            for field in ("sequence", "generation_floor", "oldest_checkpoint"):
                generation_value(data[field])
            if data["oldest_checkpoint"] > data["sequence"]:
                raise ValueError
            previous = data["oldest_checkpoint"]
            for record in data["records"]:
                if set(record) != {
                    "operation_id", "lineage_id", "sequence", "generation_floor", "state",
                    "retain_until", *ID_FIELDS,
                }:
                    raise ValueError
                uuid_value(record["operation_id"])
                if record["lineage_id"] != self.lineage_id or record["sequence"] != previous + 1:
                    raise ValueError
                previous = record["sequence"]
                generation_value(record["generation_floor"])
                if record["state"] not in {"prepared", "committed", "aborted"}:
                    raise ValueError
                datetime.fromisoformat(record["retain_until"])
                for field in ID_FIELDS:
                    if not isinstance(record[field], list):
                        raise ValueError
                    for value in record[field]:
                        uuid_value(value)
            if previous != data["sequence"] or not isinstance(data["snapshots"], list):
                raise ValueError
            for item in data["snapshots"]:
                if set(item) != {
                    "version", "backup_id", "lineage_id", "created_utc", "expires_utc",
                    "retention_days", "schema_revision", "checkpoint", "state", "members",
                } or item["version"] != 1:
                    raise ValueError
                uuid_value(item["backup_id"])
                if item["lineage_id"] != self.lineage_id:
                    raise ValueError
                created = datetime.fromisoformat(item["created_utc"])
                expiry = datetime.fromisoformat(item["expires_utc"])
                days = retention_days({RETENTION_KEY: str(item["retention_days"])}, created)
                if timestamp(created + timedelta(days=days)) != timestamp(expiry):
                    raise ValueError
                generation_value(item["checkpoint"])
                if item["checkpoint"] > data["sequence"]:
                    raise ValueError
                if item["state"] not in {"creating", "live", "removed"}:
                    raise ValueError
                if item["schema_revision"] is not None and not re.fullmatch(
                    r"[a-z0-9_]{1,80}", item["schema_revision"]
                ):
                    raise ValueError
                for index, member in enumerate(item["members"]):
                    if set(member) != {"path", "sha256", "device", "inode", "size"}:
                        raise ValueError
                    if member["path"] != f"{item['backup_id']}.{index}":
                        raise ValueError
                    if item["state"] == "live":
                        if not re.fullmatch(r"[0-9a-f]{64}", member["sha256"]):
                            raise ValueError
                        if any(type(member[key]) is not int or member[key] < 0
                               for key in ("device", "inode", "size")):
                            raise ValueError
            last = datetime.fromisoformat(data["last_observed_utc"])
            if store.clock() < last:
                raise SafetyError("clock rollback requires reconciliation")
        except (KeyError, ValueError, TypeError):
            raise SafetyError("invalid safety journal") from None
        self._save()

    @property
    def lineage_id(self) -> str:
        return self.data["lineage_id"]

    @property
    def checkpoint(self) -> int:
        self.require_resolved()
        return self.data["sequence"]

    @property
    def generation_floor(self) -> int:
        return self.data["generation_floor"]

    def _save(self) -> None:
        if not self.active:
            raise SafetyError("state operation has ended")
        now = timestamp(self.store.clock())
        if datetime.fromisoformat(now) < datetime.fromisoformat(self.data["last_observed_utc"]):
            raise SafetyError("clock rollback requires reconciliation")
        self.data["last_observed_utc"] = now
        try:
            write_json(self.store.root / "safety.json", self.data)
        except OSError:
            self.active = False
            raise SafetyError("safety write failed; outcome requires reconciliation") from None

    def require_resolved(self) -> None:
        if not self.active:
            raise SafetyError("state operation has ended")
        if (self.store.root / "restore-intent.json").exists():
            raise SafetyError("pending restore requires stopped-app reconciliation")
        if any(record["state"] == "prepared" for record in self.data["records"]):
            raise SafetyError("pending deletion intent requires authoritative reconciliation")

    def prepare(
        self, *, generation_floor: int, entry_ids=(), alias_ids=(), episode_ids=(), approval_ids=()
    ) -> dict:
        self.require_resolved()
        generation_value(generation_floor)
        if generation_floor <= self.generation_floor:
            raise SafetyError("generation floor must advance")
        sequence = generation_value(self.data["sequence"] + 1)
        deadline = max(
            [timestamp(self.store.clock())]
            + [item["expires_utc"] for item in self.data["snapshots"] if item["state"] != "removed"]
        )
        record = {
            "operation_id": str(uuid4()), "lineage_id": self.lineage_id, "sequence": sequence,
            "generation_floor": generation_floor, "state": "prepared", "retain_until": deadline,
            **{
                field: sorted({uuid_value(value) for value in values})
                for field, values in zip(
                    ID_FIELDS, (entry_ids, alias_ids, episode_ids, approval_ids), strict=True
                )
            },
        }
        if not any(record[field] for field in ID_FIELDS):
            raise SafetyError("deletion intent requires removed identifiers")
        self.data["sequence"] = sequence
        self.data["records"].append(record)
        self._save()
        return json.loads(json.dumps(record))

    def finalize(self, operation_id: str, committed_generation: int) -> None:
        generation_value(committed_generation)
        record = next(
            (item for item in self.data["records"] if item["operation_id"] == operation_id), None
        )
        if record is None or record["state"] == "aborted":
            raise SafetyError("unknown deletion intent")
        if committed_generation != record["generation_floor"]:
            raise SafetyError("commit marker generation mismatch")
        record["state"] = "committed"
        self.data["generation_floor"] = max(self.generation_floor, committed_generation)
        self._save()

    def reconcile(self, marker_generation: Callable[[dict], int | None]) -> None:
        """Caller reads markers from authoritative live SQLite, never a backup.

        Return None only for a proven absent marker. Unreadable/unsupported
        SQLite must raise, leaving unresolved intents blocked.
        """
        for record in self.data["records"]:
            if record["state"] != "prepared":
                continue
            result = marker_generation(json.loads(json.dumps(record)))
            if result is None:
                record["state"] = "aborted"
                self._save()
            else:
                self.finalize(record["operation_id"], result)

    def committed_since(self, checkpoint: int, *, lineage_id: str | None = None) -> list[dict]:
        self.require_resolved()
        generation_value(checkpoint)
        if lineage_id is not None and lineage_id != self.lineage_id:
            raise SafetyError("foreign state lineage")
        if not self.data["oldest_checkpoint"] <= checkpoint <= self.checkpoint:
            raise SafetyError("incomplete deletion journal coverage")
        return json.loads(json.dumps([
            item for item in self.data["records"]
            if item["sequence"] > checkpoint and item["state"] == "committed"
        ]))

    def _new_snapshot(self, days: int, count: int) -> dict:
        self.require_resolved()
        now = self.store.clock()
        days = retention_days({RETENTION_KEY: str(days)}, now)
        backup_id = str(uuid4())
        item = {
            "version": 1, "backup_id": backup_id, "lineage_id": self.lineage_id,
            "created_utc": timestamp(now), "expires_utc": timestamp(now + timedelta(days=days)),
            "retention_days": days, "schema_revision": None, "checkpoint": self.checkpoint,
            "state": "creating", "members": [
                {"path": f"{backup_id}.{index}", "sha256": None, "device": None,
                 "inode": None, "size": None} for index in range(count)
            ],
        }
        self.data["snapshots"].append(item)
        self._save()  # Durable intent precedes the first byte of content.
        return item

    def _member_path(self, member: dict) -> Path:
        name = member["path"]
        if not isinstance(name, str) or not re.fullmatch(r"[a-f0-9-]{36}\.[0-9]+", name):
            raise SafetyError("invalid managed member path")
        return self.store.root / name

    def _seal(self, item: dict) -> None:
        for member in item["members"]:
            path = self._member_path(member)
            private_path(path)
            with path.open("rb") as source:
                os.fsync(source.fileno())
                info = os.fstat(source.fileno())
                member.update(
                    sha256=hashlib.file_digest(source, "sha256").hexdigest(),
                    device=info.st_dev, inode=info.st_ino, size=info.st_size,
                )
        sync_directory(self.store.root)
        item["state"] = "live"
        self._save()

    def capture_database(self, database: Path, *, days: int) -> Path:
        private_path(database, restricted=False)
        item = self._new_snapshot(days, 1)
        destination = self._member_path(item["members"][0])
        try:
            descriptor = os.open(
                destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600
            )
            os.close(descriptor)
            with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as source:
                with closing(sqlite3.connect(destination)) as target:
                    source.backup(target)
                    target.execute("PRAGMA journal_mode=DELETE")
                    if target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                        raise SafetyError("snapshot integrity verification failed")
                    row = target.execute("SELECT version_num FROM alembic_version").fetchone()
                    if not row or not isinstance(row[0], str) or not re.fullmatch(
                        r"[a-z0-9_]{1,80}", row[0]
                    ):
                        raise SafetyError("snapshot schema verification failed")
                    item["schema_revision"] = row[0]
            self._seal(item)
        except (OSError, sqlite3.Error, SafetyError):
            # A failed creation is never eligible. Maintenance knows its exact
            # members even if cleanup is interrupted or storage has failed.
            self._remove(item)
            raise SafetyError("managed snapshot creation failed") from None
        return destination

    def capture_files(self, sources: list[Path], *, days: int) -> list[Path]:
        """Capture configuration or damaged database members, never whole bundles."""
        for source in sources:
            private_path(source, restricted=False)
        item = self._new_snapshot(days, len(sources))
        try:
            for source, member in zip(sources, item["members"], strict=True):
                descriptor = os.open(
                    self._member_path(member),
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600,
                )
                with source.open("rb") as input_file, os.fdopen(descriptor, "wb") as output:
                    shutil.copyfileobj(input_file, output)
                    output.flush()
                    os.fsync(output.fileno())
            self._seal(item)
        except (OSError, SafetyError):
            self._remove(item)
            raise SafetyError("managed member capture failed") from None
        return [self._member_path(member) for member in item["members"]]

    @contextmanager
    def rehearsal(self, backup: Path) -> Iterator[Path]:
        """Lock-held, disposable database copy; interrupted work remains catalogued."""
        source = self.snapshot(backup)
        if source["schema_revision"] is None:
            raise SafetyError("rehearsal requires a database snapshot")
        temporary = self._new_snapshot(source["retention_days"], 1)
        temporary.update(
            created_utc=source["created_utc"], expires_utc=source["expires_utc"],
            checkpoint=source["checkpoint"], schema_revision=source["schema_revision"],
        )
        self._save()
        stage = self._member_path(temporary["members"][0])
        try:
            descriptor = os.open(stage, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with backup.open("rb") as input_file, os.fdopen(descriptor, "wb") as output:
                shutil.copyfileobj(input_file, output)
                output.flush()
                os.fsync(output.fileno())
            sync_directory(self.store.root)
            # Never seal a rehearsal: migrations can change its bytes, and it
            # must never qualify as a restorable backup, even after interruption.
            yield stage
        finally:
            self._remove(temporary)

    def snapshot(self, path: Path) -> dict:
        self.require_resolved()
        item = next((
            item for item in self.data["snapshots"]
            if any(self._member_path(member) == path for member in item["members"])
        ), None)
        if item is None:
            raise SafetyError("unregistered backup requires reviewed legacy reconciliation")
        if self.store.clock() >= datetime.fromisoformat(item["expires_utc"]):
            raise SafetyError("managed backup expired")
        if item["state"] != "live":
            raise SafetyError("managed backup is incomplete")
        self.committed_since(item["checkpoint"], lineage_id=item["lineage_id"])
        for member in item["members"]:
            candidate = self._member_path(member)
            private_path(candidate)
            info = candidate.stat()
            with candidate.open("rb") as source:
                digest = hashlib.file_digest(source, "sha256").hexdigest()
            if (info.st_dev, info.st_ino, info.st_size, digest) != (
                member["device"], member["inode"], member["size"], member["sha256"],
            ):
                raise SafetyError("managed member identity verification failed")
        return json.loads(json.dumps(item))

    def _remove(self, item: dict) -> None:
        for member in item["members"]:
            path = self._member_path(member)
            if path.exists() or path.is_symlink():
                private_path(path)
                info = path.stat()
                if member["inode"] is not None and (info.st_dev, info.st_ino) != (
                    member["device"], member["inode"],
                ):
                    raise SafetyError("managed member identity changed; expiry blocked")
                path.unlink()
            for suffix in ("-wal", "-shm", "-journal"):
                sidecar = Path(str(path) + suffix)
                if sidecar.exists() or sidecar.is_symlink():
                    private_path(sidecar)
                    sidecar.unlink()
        sync_directory(self.store.root)
        item["state"] = "removed"
        self._save()

    def expire(self) -> int:
        self.require_resolved()
        removed, failed = 0, []
        for item in self.data["snapshots"]:
            if item["state"] == "removed":
                continue
            if item["state"] == "creating" or self.store.clock() >= datetime.fromisoformat(
                item["expires_utc"]
            ):
                try:
                    self._remove(item)
                    removed += 1
                except (OSError, SafetyError):
                    failed.append(item["backup_id"])
        if failed:
            raise SafetyError(f"managed expiry blocked: {len(failed)} backups")
        return removed

    def compact(self) -> None:
        self.require_resolved()
        oldest = min(
            [item["checkpoint"] for item in self.data["snapshots"] if item["state"] != "removed"],
            default=self.checkpoint,
        )
        pruned = self.data["oldest_checkpoint"]
        for record in self.data["records"]:
            if record["sequence"] > oldest:
                break
            if self.store.clock() < datetime.fromisoformat(record["retain_until"]):
                break
            pruned = record["sequence"]
        self.data["oldest_checkpoint"] = pruned
        self.data["records"] = [item for item in self.data["records"] if item["sequence"] > pruned]
        self._save()

    def reconcile_database(self, database: Path) -> None:
        """Read #135's explicit marker schema without migrating or repairing it."""
        if (self.store.root / "restore-intent.json").exists():
            raise SafetyError("pending restore requires stopped-app reconciliation")
        if not any(item["state"] == "prepared" for item in self.data["records"]):
            return
        private_path(database, restricted=False)
        try:
            if __package__:
                from .correction_deletion import marker_generation
            else:
                from correction_deletion import marker_generation
            with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as connection:
                connection.execute("BEGIN")
                self.reconcile(lambda record: marker_generation(connection, record))
        except (sqlite3.Error, ImportError, ValueError):
            raise SafetyError("authoritative commit markers unavailable") from None

    def restore_database(self, backup: Path, database: Path, *, expected_revision: str) -> None:
        """Stopped-app restore only; older schemas require separate explicit staging support.

        The controller owns service stopping and a verified before-restore copy.
        This path always imports #135's real cascade, never a caller-supplied no-op.
        """
        item = self.snapshot(backup)
        if item["schema_revision"] != expected_revision:
            raise SafetyError("backup schema requires explicit supported staging migration")
        if self.store.root != SafetyStore.for_database(database).root:
            raise SafetyError("restore database is outside selected state")
        private_path(database, restricted=False)
        private_path(database.parent, directory=True)
        try:
            if __package__:
                from .correction_deletion import apply_deletion_graph, discover_deletion_graph
            else:
                from correction_deletion import apply_deletion_graph, discover_deletion_graph
        except ImportError:
            raise SafetyError("deletion-safe restore cascade unavailable") from None
        records = self.committed_since(item["checkpoint"], lineage_id=item["lineage_id"])
        sidecars = [
            Path(str(database) + suffix) for suffix in ("-wal", "-shm", "-journal")
            if Path(str(database) + suffix).exists() or Path(str(database) + suffix).is_symlink()
        ]
        for sidecar in sidecars:
            private_path(sidecar, restricted=False)
        temporary = self._new_snapshot(item["retention_days"], 1)
        # Temporary content inherits the source deadline and is never published
        # as a usable backup. An interrupted stage remains bounded and known.
        temporary.update(created_utc=item["created_utc"], expires_utc=item["expires_utc"])
        self._save()
        replacement = self._member_path(temporary["members"][0])
        try:
            descriptor = os.open(
                replacement, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600
            )
            os.close(descriptor)
            with closing(sqlite3.connect(backup.as_uri() + "?mode=ro", uri=True)) as source:
                with closing(sqlite3.connect(replacement)) as target:
                    source.backup(target)
                    target.execute("PRAGMA journal_mode=DELETE")
                    target.execute("PRAGMA foreign_keys=ON")
                    target.execute("BEGIN IMMEDIATE")
                    for record in records:
                        graph = discover_deletion_graph(
                            target, **{field: record[field] for field in ID_FIELDS}
                        )
                        apply_deletion_graph(target, graph)
                    row = target.execute(
                        "SELECT authorization_generation FROM personal_correction_profiles "
                        "WHERE owner_id = 'local'"
                    ).fetchone()
                    next_generation = generation_value(
                        max(generation_value(row[0]) if row else 0, self.generation_floor) + 1
                    )
                    if row:
                        target.execute(
                            "UPDATE personal_correction_profiles SET authorization_generation = ? "
                            "WHERE owner_id = 'local'", (next_generation,),
                        )
                    else:
                        target.execute(
                            "INSERT INTO personal_correction_profiles "
                            "(owner_id, enabled, authorization_generation, created_at, updated_at) "
                            "VALUES ('local', 0, ?, ?, ?)",
                            (next_generation, timestamp(self.store.clock()),
                             timestamp(self.store.clock())),
                        )
                    target.execute("DELETE FROM personal_correction_deletion_markers")
                    if target.execute("PRAGMA foreign_key_check").fetchall():
                        raise SafetyError("staged restore graph verification failed")
                    if target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                        raise SafetyError("staged restore integrity verification failed")
                    revision = target.execute("SELECT version_num FROM alembic_version").fetchone()
                    if revision != (expected_revision,):
                        raise SafetyError("staged restore schema verification failed")
                    target.commit()
            with replacement.open("rb") as source:
                os.fsync(source.fileno())
            # Publish the higher floor before replacing live content. Failure can
            # conservatively raise the floor but cannot publish a rollback.
            self.data["generation_floor"] = next_generation
            self._save()
            info = replacement.stat()
            write_json(self.store.root / "restore-intent.json", {
                "version": 1, "lineage_id": self.lineage_id,
                "backup_id": temporary["backup_id"], "database_name": database.name,
                "device": info.st_dev, "inode": info.st_ino,
                "sidecars": [
                    {"suffix": str(sidecar)[len(str(database)):],
                     "device": sidecar.stat().st_dev, "inode": sidecar.stat().st_ino}
                    for sidecar in sidecars
                ],
            })
            os.replace(replacement, database)
            sync_directory(database.parent)
            self.reconcile_stopped_restore(database)
        finally:
            # An interrupted replacement must retain its intent and stage until
            # a stopped-app controller proves which inode became authoritative.
            if not (self.store.root / "restore-intent.json").exists():
                self._remove(temporary)

    def reconcile_stopped_restore(self, database: Path) -> None:
        """Controller-only recovery. Maintenance never mutates a possibly running DB."""
        path = self.store.root / "restore-intent.json"
        if not path.exists():
            return
        intent = read_json(path)
        if set(intent) != {
            "version", "lineage_id", "backup_id", "database_name", "device", "inode", "sidecars",
        } or intent["version"] != 1:
            raise SafetyError("invalid restore intent")
        if (
            self.store.root != SafetyStore.for_database(database).root
            or intent["lineage_id"] != self.lineage_id or intent["database_name"] != database.name
        ):
            raise SafetyError("restore intent lineage mismatch")
        temporary = next((
            item for item in self.data["snapshots"] if item["backup_id"] == intent["backup_id"]
        ), None)
        if temporary is None:
            raise SafetyError("restore intent has no tracked stage")
        private_path(database, restricted=False)
        info = database.stat()
        replaced = (info.st_dev, info.st_ino) == (intent["device"], intent["inode"])
        if not replaced:
            stage = self._member_path(temporary["members"][0])
            private_path(stage)
            info = stage.stat()
            if (info.st_dev, info.st_ino) != (intent["device"], intent["inode"]):
                raise SafetyError("restore publication outcome unknown")
        if replaced:
            for member in intent["sidecars"]:
                if set(member) != {"suffix", "device", "inode"} or member["suffix"] not in {
                    "-wal", "-shm", "-journal",
                }:
                    raise SafetyError("invalid restore sidecar intent")
                sidecar = Path(str(database) + member["suffix"])
                if sidecar.exists() or sidecar.is_symlink():
                    private_path(sidecar, restricted=False)
                    info = sidecar.stat()
                    if (info.st_dev, info.st_ino) != (member["device"], member["inode"]):
                        raise SafetyError("restore sidecar changed; recovery blocked")
                    sidecar.unlink()
        sync_directory(database.parent)
        self._remove(temporary)
        path.unlink()
        sync_directory(self.store.root)


def run_maintenance(
    registry: Path, *, database: Path | None = None, clock: Callable[[], datetime] = utc_now
) -> dict:
    """Operate only explicitly registered safety roots; never launch an app."""
    values = read_json(registry)
    if set(values) != {"version", "states"} or values["version"] != 1:
        raise SafetyError("invalid maintenance registry")
    states = values["states"]
    if database is not None:
        states = [state for state in states if state.get("database") == str(database.absolute())]
        if len(states) != 1:
            raise SafetyError("selected state requires exact maintenance registration")
    removed, failed = 0, []
    for state in states:
        if set(state) != {"root", "database", "lineage_id"}:
            raise SafetyError("invalid maintenance state registration")
        lineage = uuid_value(state["lineage_id"])
        store = SafetyStore(Path(state["root"]), clock=clock)
        if store.root != SafetyStore.for_database(Path(state["database"])).root:
            raise SafetyError("maintenance state root mismatch")
        try:
            with store.operation() as operation:
                if operation.lineage_id != lineage:
                    raise SafetyError("maintenance state lineage mismatch")
                operation.reconcile_database(Path(state["database"]))
                removed += operation.expire()
                operation.compact()
            write_json(store.root / "maintenance-status.json", {
                "version": 1, "lineage_id": lineage, "success": True,
                "observed_utc": timestamp(clock()),
            })
        except (OSError, SafetyError):
            failed.append(lineage)
            # Failure status contains no exception text, database path or wording.
            try:
                private_path(store.root, directory=True)
                write_json(store.root / "maintenance-status.json", {
                    "version": 1, "lineage_id": lineage, "success": False,
                    "observed_utc": timestamp(clock()),
                })
            except (OSError, SafetyError):
                pass
    result = {"removed": removed, "failed_state_ids": failed, "states": len(states)}
    if failed:
        raise SafetyError(
            f"managed maintenance failed for {len(failed)} states: {','.join(failed)}"
        )
    return result


def maintenance_root() -> Path:
    return Path.home() / ".local/share/local-text/managed-backup-maintenance"


def agent_loaded(arguments: list[str]) -> bool:
    result = subprocess.run(
        ["launchctl", "print", f"gui/{os.getuid()}/{MAINTENANCE_LABEL}"],
        capture_output=True, text=True, timeout=10, check=False,
    )
    lines = [line.strip() for line in result.stdout.splitlines()]
    if result.returncode or "arguments = {" not in lines:
        return False
    values = lines[lines.index("arguments = {") + 1:]
    return "}" in values and values[:values.index("}")] == arguments


def require_maintenance(
    database: Path, *, root: Path | None = None, clock: Callable[[], datetime] = utc_now,
    probe: Callable[[list[str]], bool] = agent_loaded,
) -> None:
    """Ordinary-use readiness gate, independent from application schema readiness."""
    root = root or maintenance_root()
    private_path(root, directory=True)
    registered = read_json(root / "registry.json")
    store = SafetyStore.for_database(database, clock=clock)
    states = [
        item for item in registered["states"]
        if item["root"] == str(store.root) and item["database"] == str(database.absolute())
    ]
    if registered["version"] != 1 or len(states) != 1:
        raise SafetyError("selected state requires explicit maintenance registration")
    with store.operation() as safety:
        if safety.lineage_id != states[0]["lineage_id"]:
            raise SafetyError("maintenance lineage requires reconciliation")
        safety.reconcile_database(database)
        if any(item["state"] != "removed" and (
            item["state"] == "creating" or clock() >= datetime.fromisoformat(item["expires_utc"])
        ) for item in safety.data["snapshots"]):
            raise SafetyError("overdue managed content blocks ordinary use")
        status = read_json(store.root / "maintenance-status.json")
        observed = datetime.fromisoformat(status["observed_utc"])
        if (
            status["lineage_id"] != safety.lineage_id or status["success"] is not True
            or not timedelta(0) <= clock() - observed <= timedelta(seconds=3600)
        ):
            raise SafetyError("managed maintenance is unhealthy or overdue")
    require_maintenance_agent(root=root, probe=probe)


def require_maintenance_agent(
    *, root: Path | None = None, probe: Callable[[list[str]], bool] = agent_loaded
) -> list[str]:
    """Validate the pinned, loaded hourly agent without touching a state's journal."""
    root = root or maintenance_root()
    private_path(root, directory=True)
    plist = Path.home() / "Library/LaunchAgents" / f"{MAINTENANCE_LABEL}.plist"
    private_path(plist)
    private_path(root / "maintenance.py")
    private_path(root / "managed_backups.py")
    private_path(root / "correction_deletion.py")
    value = plistlib.loads(plist.read_bytes())
    arguments = value.get("ProgramArguments", [])
    if (
        value.get("Label") != MAINTENANCE_LABEL or value.get("RunAtLoad") is not True
        or value.get("StartInterval") != 3600 or len(arguments) != 5
        or arguments[1:] != [str(root / "maintenance.py"), "--root", str(root), "run"]
        or not probe(arguments)
    ):
        raise SafetyError("managed maintenance agent is uninstalled or unhealthy")
    return arguments
