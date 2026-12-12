"""Shared controller/runtime cascade contract using isolated synthetic SQLite."""

import sqlite3
from uuid import uuid4

import pytest
from alembic import command
from test_prepared_corrections import approval, mapping, save

from local_text.admin import _alembic_config
from local_text.correction_deletion import (
    apply_deletion_graph,
    discover_deletion_graph,
    marker_generation,
)
from local_text.database import ApplicationDatabase
from local_text.personal_corrections import PersonalCorrectionNotFoundError, PersonalCorrectionStore


def test_shared_cascade_preserves_other_entries_and_rollback(initialized_settings):
    store = PersonalCorrectionStore(ApplicationDatabase(initialized_settings.database_path))
    payload = approval(
        store.application_instance_id,
        original_text="umber tan grey",
        mappings=[mapping(), mapping("tan", "teal", start=6), mapping("grey", "green", start=10)],
    )
    saved, _ = save(store, payload)
    target, survivor, other = saved["approval"]["mappings"]
    independent = approval(
        store.application_instance_id,
        original_text="tan grey",
        mappings=[mapping("tan", "teal"), mapping("grey", "green", start=4)],
    )
    save(store, independent)
    before = store.read()
    with sqlite3.connect(store.database.path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        graph = discover_deletion_graph(connection, entry_ids=(target["entry_id"],))
        assert len(graph.episode_ids) == 1
        assert len(graph.mapping_ids) == len(graph.event_ids) == 3
        assert set(graph.surviving_entry_ids) == {survivor["entry_id"], other["entry_id"]}
        apply_deletion_graph(connection, graph)
        connection.rollback()
        assert store.read() == before
        assert store.approval_detail(payload["approval_id"])["approval"] == saved["approval"]
        connection.execute("BEGIN IMMEDIATE")
        assert discover_deletion_graph(connection, entry_ids=(target["entry_id"],)) == graph
        apply_deletion_graph(connection, graph)
    assert {entry.id for entry in store.read().entries} == {
        survivor["entry_id"],
        other["entry_id"],
    }
    assert (
        store.approval_detail(independent["approval_id"])["approval"]["original_text"] == "tan grey"
    )
    with pytest.raises(PersonalCorrectionNotFoundError):
        store.approval_detail(payload["approval_id"])


def test_alias_cascade_keeps_parent_and_other_alias_but_advances_revision(initialized_settings):
    store = PersonalCorrectionStore(ApplicationDatabase(initialized_settings.database_path))
    payload = approval(store.application_instance_id)
    saved, _ = save(store, payload)
    target = saved["approval"]["mappings"][0]
    other_alias = str(uuid4())
    with sqlite3.connect(store.database.path) as connection:
        connection.execute(
            "INSERT INTO personal_correction_aliases "
            "(id, owner_id, entry_id, observed_alias, alias_key, created_at, updated_at) "
            "VALUES (?, 'local', ?, 'umberr', 'umberr', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
            (other_alias, target["entry_id"]),
        )
        connection.commit()
        connection.execute("BEGIN IMMEDIATE")
        graph = discover_deletion_graph(connection, alias_ids=(target["alias_id"],))
        assert graph.entry_ids == ()
        assert graph.revised_entry_ids == (target["entry_id"],)
        apply_deletion_graph(connection, graph)
    retained = store.read().entries[0]
    assert retained.id == target["entry_id"]
    assert retained.revision == 2
    assert [alias.id for alias in retained.aliases] == [other_alias]
    with pytest.raises(PersonalCorrectionNotFoundError):
        store.approval_detail(payload["approval_id"])


def test_marker_absence_only_authoritative_on_supported_schema(initialized_settings):
    database = ApplicationDatabase(initialized_settings.database_path)
    record = {
        "operation_id": str(uuid4()),
        "lineage_id": str(uuid4()),
        "sequence": 1,
        "generation_floor": 3,
    }
    with sqlite3.connect(database.path) as connection:
        assert marker_generation(connection, record) is None
        connection.execute(
            "INSERT INTO personal_correction_deletion_markers VALUES (?, ?, ?, ?)",
            tuple(record.values()),
        )
        assert marker_generation(connection, record) == 3
        with pytest.raises(ValueError, match="mismatch"):
            marker_generation(connection, {**record, "sequence": 2})
    with pytest.raises(RuntimeError, match="deletion"):
        command.downgrade(_alembic_config(database.url), "0008_personal_corrections_v3")
    with sqlite3.connect(database.path) as connection:
        connection.execute("DELETE FROM personal_correction_deletion_markers")
    command.downgrade(_alembic_config(database.url), "0008_personal_corrections_v3")
    with sqlite3.connect(database.path) as connection:
        with pytest.raises(ValueError, match="unsupported"):
            marker_generation(connection, record)
