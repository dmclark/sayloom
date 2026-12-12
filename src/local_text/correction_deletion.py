"""Owner-scoped, text-free deletion graphs shared by live deletion and staged restore.

Only the standard library is used so installed controllers can ship this module.
Callers own the operation lock and SQLite transaction. No function commits.
"""

import hashlib
import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import UTC, datetime

MAX_GENERATION = 2**53 - 1
MARKER_REVISION = "0009_correction_deletion_markers"


@dataclass(frozen=True)
class DeletionGraph:
    owner_id: str
    entry_ids: tuple[str, ...]
    alias_ids: tuple[str, ...]
    episode_ids: tuple[str, ...]
    approval_ids: tuple[str, ...]
    mapping_ids: tuple[str, ...]
    event_ids: tuple[int, ...]
    surviving_entry_ids: tuple[str, ...]
    revised_entry_ids: tuple[str, ...]

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(
            json.dumps(asdict(self), sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()


def discover_deletion_graph(
    connection: sqlite3.Connection,
    *,
    owner_id="local",
    entry_ids=(),
    alias_ids=(),
    episode_ids=(),
    approval_ids=(),
) -> DeletionGraph:
    """Find entire shared episodes, without following their other entries outward.

    Missing roots are valid during restore: history may still refer to an entry
    absent from that snapshot. Live callers separately require a current target.
    """
    if owner_id != "local":
        raise ValueError("unsupported correction owner")
    entries, aliases, episodes, approvals = map(
        set, (entry_ids, alias_ids, episode_ids, approval_ids)
    )
    alias_rows = connection.execute(
        "SELECT id, entry_id FROM personal_correction_aliases WHERE owner_id=?", (owner_id,)
    ).fetchall()
    aliases.update(row[0] for row in alias_rows if row[1] in entries)
    revised = {row[1] for row in alias_rows if row[0] in aliases and row[1] not in entries}
    mappings = connection.execute(
        "SELECT id, episode_id, entry_id, alias_id, replacement_json "
        "FROM personal_correction_episode_mappings WHERE owner_id=?",
        (owner_id,),
    ).fetchall()
    for row in mappings:
        replacement = json.loads(row[4]) if row[4] is not None else None
        if (
            row[2] in entries
            or row[3] in aliases
            or (replacement is not None and replacement["replace_entry_id"] in entries)
        ):
            episodes.add(row[1])
    episode_rows = connection.execute(
        "SELECT id, approval_id FROM personal_correction_episodes WHERE owner_id=?", (owner_id,)
    ).fetchall()
    episodes.update(row[0] for row in episode_rows if row[1] in approvals)
    events = connection.execute(
        "SELECT id, entry_id, alias_id, episode_id "
        "FROM personal_correction_events WHERE owner_id=?",
        (owner_id,),
    ).fetchall()
    episodes.update(
        row[3] for row in events if row[3] is not None and (row[1] in entries or row[2] in aliases)
    )
    approvals.update(row[1] for row in episode_rows if row[0] in episodes)
    affected_mappings = [row for row in mappings if row[1] in episodes]
    current_entries = {
        row[0]
        for row in connection.execute(
            "SELECT id FROM personal_correction_entries WHERE owner_id=?", (owner_id,)
        )
    }
    return DeletionGraph(
        owner_id=owner_id,
        entry_ids=tuple(sorted(entries)),
        alias_ids=tuple(sorted(aliases)),
        episode_ids=tuple(sorted(episodes)),
        approval_ids=tuple(sorted(approvals)),
        mapping_ids=tuple(sorted(row[0] for row in affected_mappings)),
        event_ids=tuple(
            sorted(
                row[0]
                for row in events
                if (row[1] in entries or row[2] in aliases or row[3] in episodes)
            )
        ),
        surviving_entry_ids=tuple(
            sorted(({row[2] for row in affected_mappings} | revised) & current_entries - entries)
        ),
        revised_entry_ids=tuple(sorted(revised & current_entries)),
    )


def apply_deletion_graph(connection: sqlite3.Connection, graph: DeletionGraph) -> None:
    """Apply a freshly discovered graph inside the caller's writer reservation."""
    if graph.owner_id != "local" or not connection.in_transaction:
        raise ValueError("owner-scoped deletion requires a transaction")
    now = datetime.now(UTC).isoformat()
    # Check every counter before deleting anything, including surviving alias parents.
    for entry_id in graph.revised_entry_ids:
        row = connection.execute(
            "SELECT revision FROM personal_correction_entries WHERE owner_id=? AND id=?",
            (graph.owner_id, entry_id),
        ).fetchone()
        if row is None or not 1 <= row[0] < MAX_GENERATION:
            raise ValueError("correction revision exhausted or changed")
    for suffix, identifiers in (
        ("events", graph.event_ids),
        ("episode_mappings", graph.mapping_ids),
        ("episodes", graph.episode_ids),
        ("aliases", graph.alias_ids),
        ("entries", graph.entry_ids),
    ):
        connection.executemany(
            f"DELETE FROM personal_correction_{suffix} WHERE owner_id=? AND id=?",
            ((graph.owner_id, identifier) for identifier in identifiers),
        )
    connection.executemany(
        "UPDATE personal_correction_entries SET revision=revision+1, updated_at=? "
        "WHERE owner_id=? AND id=?",
        ((now, graph.owner_id, entry_id) for entry_id in graph.revised_entry_ids),
    )


def marker_generation(connection: sqlite3.Connection, record: dict) -> int | None:
    """Read an authoritative live commit marker, refusing unknown schemas/mismatches."""
    revision = connection.execute("SELECT version_num FROM alembic_version").fetchall()
    if len(revision) != 1 or revision[0][0] != MARKER_REVISION:
        raise ValueError("unsupported deletion marker schema")
    marker = connection.execute(
        "SELECT lineage_id, sequence, required_generation "
        "FROM personal_correction_deletion_markers "
        "WHERE operation_id=?",
        (record["operation_id"],),
    ).fetchone()
    if marker is None:
        return None
    if tuple(marker) != (record["lineage_id"], record["sequence"], record["generation_floor"]):
        raise ValueError("deletion commit marker mismatch")
    return marker[2]
