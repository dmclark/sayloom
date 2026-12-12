"""Legacy compatibility boundaries; v2 writer/receipt coverage lives beside this file."""

import sqlite3
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from fastapi.testclient import TestClient

from local_text.admin import _alembic_config
from local_text.app import create_app
from local_text.database import ApplicationDatabase
from local_text.models import (
    PersonalCorrectionAlias,
    PersonalCorrectionEntry,
    PersonalCorrectionEpisode,
    PersonalCorrectionEpisodeMapping,
    PersonalCorrectionEvent,
    utc_now,
)
from local_text.personal_corrections import PersonalCorrectionStore

APPROVAL_TABLES = (
    "personal_correction_profiles",
    "personal_correction_entries",
    "personal_correction_aliases",
    "personal_correction_episodes",
    "personal_correction_episode_mappings",
    "personal_correction_events",
)


def historical_approval(database):
    """Seed historical evidence without keeping a production v1 writer alive."""
    store = PersonalCorrectionStore(database)
    with sqlite3.connect(database.path) as connection:
        connection.execute(
            "INSERT INTO personal_correction_profiles "
            "(owner_id, enabled, created_at, updated_at) "
            "VALUES ('local', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        )
    entry_id, alias_id = str(uuid4()), str(uuid4())
    approval_id = str(uuid4())
    episode_id = str(uuid4())
    with database.session_factory.begin() as session:
        session.add(PersonalCorrectionEntry(
            id=entry_id, owner_id="local", intended_term="amber", intended_key="amber",
            enabled=True, revision=1, created_at=utc_now(), updated_at=utc_now(),
        ))
        session.flush()
        session.add(PersonalCorrectionAlias(
            id=alias_id, owner_id="local", entry_id=entry_id, observed_alias="umber",
            alias_key="umber", created_at=utc_now(), updated_at=utc_now(),
        ))
        session.add(PersonalCorrectionEpisode(
            id=episode_id, owner_id="local", approval_id=approval_id,
            observed_sentence=None, intended_sentence=None, source_mode="conservative",
            prompt_version_id=1, correction_contract_version="personal-correction-v1",
            created_at=utc_now(),
        ))
        session.flush()
        session.add(PersonalCorrectionEpisodeMapping(
            id=str(uuid4()), owner_id="local", episode_id=episode_id, ordinal=1,
            operation="replacement", observed_text="umber", intended_text="amber",
            entry_id=entry_id, alias_id=alias_id,
        ))
        session.add(PersonalCorrectionEvent(
            owner_id="local", entry_id=entry_id, alias_id=alias_id,
            episode_id=episode_id, use_id=approval_id, event_type="alias_observed",
            occurred_at=utc_now(),
        ))
    return store.read().entries[0], approval_id


def row_counts(path: Path) -> dict[str, int]:
    with sqlite3.connect(path) as connection:
        return {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in APPROVAL_TABLES
        }


def test_v1_export_keeps_legacy_absence_and_excludes_foreign_evidence(initialized_settings):
    database = ApplicationDatabase(initialized_settings.database_path)
    entry, approval_id = historical_approval(database)
    store = PersonalCorrectionStore(database)
    exported = store.export()["profile"]
    assert exported["entries"][0]["id"] == entry.id
    assert exported["entries"][0]["operation"] is None
    historical = exported["episodes"][0]
    assert historical["approval_id"] == approval_id
    assert historical["correction_contract_version"] == "personal-correction-v1"
    assert historical["original_text"] is None
    assert historical["original_revision"] is None
    assert historical["mappings"][0]["occurrences"] is None
    assert historical["mappings"][0]["saved_entry_revision"] is None
    assert historical["mappings"][0]["replacement"] is None
    with sqlite3.connect(database.path) as connection:
        connection.execute("PRAGMA ignore_check_constraints=ON")
        for suffix in ("episodes", "episode_mappings", "events"):
            connection.execute(f"UPDATE personal_correction_{suffix} SET owner_id='foreign'")
    isolated = store.export()["profile"]
    assert isolated["entries"] == exported["entries"]
    assert isolated["episodes"] == isolated["events"] == []


@pytest.mark.parametrize("source_mode,prompt", [("smart", 1), ("user_confirmed", None)])
def test_v1_writes_and_direct_creation_require_reload_without_writes(
    initialized_settings, source_mode, prompt,
):
    client = TestClient(create_app(initialized_settings))
    provenance = {
        "source_mode": source_mode,
        "prompt_version_id": prompt,
        "correction_contract_version": "personal-correction-v1",
    }
    for path, payload in [
        ("candidates", {**provenance, "before_text": "Private umber", "after_text": "amber"}),
        ("episodes", {
            **provenance, "approval_id": str(uuid4()),
            "mapping": {"operation": "replacement", "observed_text": "umber",
                        "intended_text": "amber"},
        }),
        ("entries", {"intended_term": "amber", "aliases": ["umber"]}),
    ]:
        response = client.post(f"/api/personal-corrections/{path}", json=payload)
        assert response.status_code == 409
        assert response.headers["cache-control"] == "no-store"
        assert response.json()["detail"]["code"] == "personal_correction_version_conflict"
        assert "Private umber" not in response.text
    assert row_counts(Path(initialized_settings.database_path)) == {
        table: 0 for table in APPROVAL_TABLES
    }


@pytest.mark.parametrize("evidence", ["mapping", "event"])
def test_legacy_evidence_blocks_destructive_update_without_inventing_v2_metadata(
    initialized_settings, evidence,
):
    database = ApplicationDatabase(Path(initialized_settings.database_path))
    store = PersonalCorrectionStore(database)
    entry, _ = historical_approval(database)
    with sqlite3.connect(database.path) as connection:
        connection.execute(
            "DELETE FROM " + (
                "personal_correction_events" if evidence == "mapping"
                else "personal_correction_episode_mappings"
            )
        )
        assert connection.execute(
            "SELECT operation FROM personal_correction_entries WHERE id = ?", (entry.id,),
        ).fetchone() == (None,)
    before = row_counts(database.path)
    response = TestClient(create_app(initialized_settings)).put(
        f"/api/personal-corrections/entries/{entry.id}", json={
            "expected_revision": 1, "intended_term": "changed", "aliases": ["new"],
            "applicability_context": None, "enabled": False,
        },
    )
    assert response.status_code == 409
    assert store.read().entries == (entry,)
    assert row_counts(database.path) == before
    with sqlite3.connect(database.path) as connection:
        assert connection.execute(
            "SELECT correction_contract_version, review_id, source_kind "
            "FROM personal_correction_episodes"
        ).fetchone() == ("personal-correction-v1", None, None)


def test_batch_migration_preserves_existing_episode_and_guards_downgrade(initialized_settings):
    database = ApplicationDatabase(Path(initialized_settings.database_path))
    config = _alembic_config(database.url)
    # Historical records are fixtures, not a live v1 HTTP saving path.
    _, approval_id = historical_approval(database)
    command.downgrade(config, "0006_confirmed_correction_batches")
    with sqlite3.connect(database.path) as connection:
        before = connection.execute("SELECT * FROM personal_correction_episodes").fetchall()
    counts = row_counts(database.path)
    command.downgrade(config, "0005_personal_correction_approval")
    command.upgrade(config, "0006_confirmed_correction_batches")
    assert row_counts(database.path) == counts
    with sqlite3.connect(database.path) as connection:
        assert connection.execute(
            "SELECT approval_id FROM personal_correction_episodes"
        ).fetchone() == (approval_id,)
        assert connection.execute(
            "SELECT * FROM personal_correction_episodes"
        ).fetchall() == before
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "UPDATE personal_correction_episodes SET source_mode = 'user_confirmed'"
            )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("UPDATE personal_correction_episode_mappings SET ordinal = 0")
    with sqlite3.connect(database.path) as connection:
        connection.execute(
            "UPDATE personal_correction_episodes SET source_mode = 'user_confirmed', "
            "prompt_version_id = NULL"
        )
    with pytest.raises(RuntimeError, match="cannot downgrade"):
        command.downgrade(config, "0005_personal_correction_approval")
    assert database.schema_status().current_revision == "0006_confirmed_correction_batches"


def test_database_rejects_invalid_approval_shapes_and_control_characters(initialized_settings):
    with sqlite3.connect(initialized_settings.database_path) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute(
            "INSERT INTO personal_correction_profiles "
            "(owner_id, enabled, created_at, updated_at) VALUES "
            "('local', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        )
        connection.execute(
            "INSERT INTO personal_correction_episodes "
            "(id, owner_id, approval_id, observed_sentence, intended_sentence, source_mode, "
            "prompt_version_id, correction_contract_version, created_at) VALUES "
            "('episode', 'local', ?, NULL, NULL, 'smart', 1, 'personal-correction-v1', "
            "CURRENT_TIMESTAMP)", (str(uuid4()),),
        )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO personal_correction_episode_mappings "
                "(id, owner_id, episode_id, ordinal, operation, observed_text, intended_text, "
                "entry_id, alias_id) VALUES "
                "('invalid-shape', 'local', 'episode', 1, 'replacement', '', 'term', NULL, NULL)"
            )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO personal_correction_episodes "
                "(id, owner_id, approval_id, observed_sentence, intended_sentence, source_mode, "
                "prompt_version_id, correction_contract_version, created_at) VALUES "
                "('controls', 'local', ?, 'bad' || char(10) || 'sentence', NULL, 'smart', 1, "
                "'personal-correction-v1', CURRENT_TIMESTAMP)", (str(uuid4()),),
            )
