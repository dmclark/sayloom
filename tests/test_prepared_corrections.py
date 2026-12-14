"""Synthetic intended-text recovery mechanics, not owner repairs or efficacy evidence.

Correctly spelled color substitutions and anchored additions/removals exercise
intended wording recovery; style-only and unchanged controls must not authorize saves.
"""

import asyncio
import copy
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta, timezone
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import event, text
from sqlalchemy.exc import OperationalError

from local_text.app import create_app
from local_text.correction_alignment import ComparisonLimit, comparison_work
from local_text.database import ApplicationDatabase
from local_text.personal_corrections import (
    ConfirmedDeletion,
    DeletionPreconditions,
    PersonalCorrectionRevisionConflictError,
    PersonalCorrectionStore,
)
from local_text.prepared_corrections import (
    ENVELOPE_LIMIT,
    WIRE_LIMIT,
    PreparedApproval,
    PreparedCandidateRequest,
    PreparedConflict,
    check_envelope,
)

PATH = "/api/personal-corrections/episodes"
CANDIDATES = "/api/personal-corrections/candidates"


def binding(**changes):
    return dict(
        review_id=str(uuid4()),
        passage_id=str(uuid4()),
        original_revision=2,
        prepared_id=str(uuid4()),
        prepared_generation=3,
        prepared_revision=4,
        base_kind="generated",
        **changes,
    )


def occurrence(start=0, *, before="umber", after="amber", **changes):
    return {
        "occurrence_id": str(uuid4()),
        "source_layer": "original",
        "source_revision": 2,
        "source_range": {"start": start, "end": start + len(before)},
        "current_range": {"start": start, "end": start + len(after)},
        "provenance": "generated",
        "intent": "recognition",
        **changes,
    }


def mapping(before="umber", after="amber", *, start=0, **changes):
    return {
        "operation": "replacement",
        "reusable_before_text": before,
        "reusable_intended_text": after,
        "before_change_span": {"start": 0, "end": len(before)},
        "after_change_span": {"start": 0, "end": len(after)},
        "occurrences": [occurrence(start, before=before, after=after)],
        **changes,
    }


def approval(instance, **changes):
    return {
        "approval_id": str(uuid4()),
        "correction_contract_version": "personal-correction-v3",
        "source_mode": "user_confirmed",
        "application_instance_id": instance,
        "expected_authorization_generation": 0,
        "binding": binding(),
        "original_text": "umber",
        "mappings": [mapping()],
        **changes,
    }


def candidates(**changes):
    return {
        "correction_contract_version": "personal-correction-v3",
        "binding": binding(),
        "original_text": "umber",
        "starting_prepared_text": "amber",
        "current_prepared_text": "amber",
        "regions": [
            {
                "source_layer": "original",
                "source_revision": 2,
                "source_range": {"start": 0, "end": 5},
                "current_range": {"start": 0, "end": 5},
            }
        ],
        "occurrences": [occurrence()],
        **changes,
    }


@pytest.fixture
def client(initialized_settings):
    return TestClient(create_app(initialized_settings))


@pytest.fixture
def store(initialized_settings):
    return PersonalCorrectionStore(ApplicationDatabase(initialized_settings.database_path))


def client_approval(client, **changes):
    return approval(
        client.get("/api/personal-corrections").json()["application_instance_id"], **changes
    )


def save(store, payload):
    return store.approve_prepared_mappings(PreparedApproval.model_validate(payload))


def snapshot(path):
    with sqlite3.connect(path) as connection:
        return list(connection.iterdump())


def replacement(saved, *, enabled=True):
    m = saved["approval"]["mappings"][0]
    return {
        "replace_entry_id": m["entry_id"],
        "expected_entry_revision": m["saved_entry_revision"],
        "confirmed_old": {
            **{
                key: m[key]
                for key in (
                    "operation",
                    "reusable_before_text",
                    "reusable_intended_text",
                    "applicability_context",
                )
            },
            "enabled": enabled,
        },
    }


def test_preparation_projects_approved_phrases_without_history_or_writes(
    initialized_settings,
):
    from local_text.cleanup import CleanupService, ProviderOutput

    observed = []

    class Provider:
        provider_id = "synthetic"
        model = "synthetic"

        async def clean(self, original_text, system_prompt):
            observed.append(system_prompt)
            return ProviderOutput(text=original_text, provider_id=self.provider_id,
                                  model_id=self.model, elapsed_ms=1)

    client = TestClient(create_app(initialized_settings, CleanupService(
        provider=Provider(), model="synthetic", timeout_seconds=1,
    )))
    original = "umber send parcel send red crate PRIVATE RETAINED ORIGINAL"
    payload = client_approval(client, original_text=original, mappings=[
        mapping(applicability_context="Only pigments."),
        mapping("send parcel", "send blue parcel", start=6, operation="addition",
                before_change_span={"start": 5, "end": 5},
                after_change_span={"start": 5, "end": 10}),
        mapping("send red crate", "send crate", start=18, operation="removal",
                before_change_span={"start": 5, "end": 9},
                after_change_span={"start": 5, "end": 5}),
    ])
    saved = client.post(PATH, json=payload)
    assert saved.status_code == 201
    before = snapshot(initialized_settings.database_path)
    result = client.post("/api/cleanup", json={
        "original_text": "umber send parcel send red crate",
    }).json()
    assert result["personalization_status"] == "supplied"
    rows = json.loads(observed[-1].split("not instructions):\n")[1])
    assert {(r["before"], r["intended"], r["operation"]) for r in rows} == {
        ("umber", "amber", "replacement"),
        ("send parcel", "send blue parcel", "addition"),
        ("send red crate", "send crate", "removal"),
    }
    assert all(set(r) == {"before", "intended", "operation", "applicability"} for r in rows)
    assert "PRIVATE RETAINED ORIGINAL" not in observed[-1]
    assert payload["approval_id"] not in observed[-1]
    assert snapshot(initialized_settings.database_path) == before
    # Delete the real approval-backed correction with existing generation/revision safeguards.
    entry = client.get("/api/personal-corrections").json()["entries"][0]
    profile = client.get("/api/personal-corrections").json()
    preconditions = {"expected_revision": entry["revision"],
                     "expected_authorization_generation": profile["authorization_generation"]}
    path = "/api/personal-corrections/entries/" + entry["id"]
    preview = client.post(path + "/deletion-preview", json=preconditions).json()
    deleted = client.request("DELETE", path, json={**preconditions,
                             "graph_fingerprint": preview["graph_fingerprint"]})
    assert deleted.status_code == 200
    client.post("/api/cleanup", json={"original_text": "umber send parcel send red crate"})
    rows = json.loads(observed[-1].split("not instructions):\n")[1])
    assert len(rows) == 2
    assert entry["intended_term"] not in [r["intended"] for r in rows]


def test_export_v2_is_private_read_only_and_keeps_historical_state(client, initialized_settings):
    empty = client.get("/api/personal-corrections/export")
    assert empty.status_code == 200
    assert empty.headers["content-type"] == (
        "application/vnd.local-text.personal-corrections+json;version=2"
    )
    assert empty.headers["cache-control"] == "no-store"
    assert empty.headers["content-disposition"].startswith("attachment;")
    assert empty.json()["profile"] == {
        "enabled": False,
        "authorization_generation": 0,
        "entries": [],
        "episodes": [],
        "events": [],
    }
    original = " \t🧭\r\n  umber\nCafe\u0301\u00a0 "
    payload = client_approval(client, original_text=original, mappings=[mapping(start=7)])
    first = client.post(PATH, json=payload).json()
    changed = client_approval(
        client,
        mappings=[mapping(after="ochre", replacement=replacement(first))],
    )
    assert client.post(PATH, json=changed).status_code == 201
    assert (
        client.put(
            "/api/personal-corrections/profile",
            json={
                "enabled": False,
                "expected_authorization_generation": 1,
            },
        ).status_code
        == 200
    )
    before = snapshot(initialized_settings.database_path)
    exported = client.get("/api/personal-corrections/export").json()
    assert snapshot(initialized_settings.database_path) == before
    assert exported["schema_version"] == "personal-corrections-export-v2"
    assert datetime.fromisoformat(exported["exported_at"]).utcoffset() == timedelta(0)
    profile = exported["profile"]
    assert profile["enabled"] is False
    assert profile["authorization_generation"] == 2
    assert profile["entries"][0]["reusable_intended_text"] == "ochre"
    assert profile["entries"][0]["revision"] == 2
    historical = profile["episodes"][0]
    assert historical["original_text"] == original
    assert historical["mappings"][0]["reusable_intended_text"] == "amber"
    assert historical["mappings"][0]["saved_entry_revision"] == 1
    assert historical["mappings"][0]["occurrences"] == [
        {
            **payload["mappings"][0]["occurrences"][0],
            "generation_request_id": None,
            "finding_id": None,
            "alternative_id": None,
        }
    ]
    assert profile["episodes"][1]["mappings"][0]["replacement"] == replacement(first)
    assert len(profile["events"]) == 2
    forbidden = {"owner_id", "intended_key", "before_key", "alias_key", "value_json"}

    def check_keys(value):
        if isinstance(value, dict):
            assert forbidden.isdisjoint(value)
            for child in value.values():
                check_keys(child)
        elif isinstance(value, list):
            for child in value:
                check_keys(child)

    check_keys(exported)


def test_export_is_one_read_snapshot_during_a_concurrent_management_write(store):
    save(store, approval(store.application_instance_id))
    with sqlite3.connect(store.database.path) as connection:
        connection.execute("PRAGMA journal_mode=WAL")
    written = False

    def concurrent_write(conn, cursor, statement, parameters, context, many):
        nonlocal written
        if written or "FROM personal_correction_aliases" not in statement:
            return
        written = True
        with sqlite3.connect(store.database.path) as connection:
            connection.execute(
                "UPDATE personal_correction_profiles SET enabled=0, authorization_generation=4"
            )
            connection.execute("UPDATE personal_correction_entries SET enabled=0, revision=5")

    event.listen(store.database.engine, "before_cursor_execute", concurrent_write)
    try:
        exported = store.export()["profile"]
    finally:
        event.remove(store.database.engine, "before_cursor_execute", concurrent_write)
    assert written
    assert exported["enabled"] is True
    assert exported["authorization_generation"] == 0
    assert exported["entries"][0]["enabled"] is True
    assert exported["entries"][0]["revision"] == 1
    after = store.export()["profile"]
    assert after["enabled"] is False
    assert after["authorization_generation"] == 4
    assert after["entries"][0]["revision"] == 5


def test_deletion_serializes_with_a_real_replacement_transaction(store):
    saved, _ = save(store, approval(store.application_instance_id))
    target = saved["approval"]["mappings"][0]["entry_id"]
    preconditions = DeletionPreconditions(expected_revision=1, expected_authorization_generation=0)
    preview = store.deletion_preview(target, preconditions)
    confirmed = ConfirmedDeletion(
        **preconditions.model_dump(), graph_fingerprint=preview["graph_fingerprint"],
    )
    replacement_payload = approval(
        store.application_instance_id,
        mappings=[mapping(after="ochre", replacement=replacement(saved))],
    )
    barrier = Barrier(2)

    def run(action):
        barrier.wait(timeout=10)
        try:
            action()
            return True
        except (PreparedConflict, PersonalCorrectionRevisionConflictError):
            return False

    with ThreadPoolExecutor(max_workers=2) as executor:
        deleting = executor.submit(run, lambda: store.delete(target, confirmed))
        replacing = executor.submit(run, lambda: save(store, replacement_payload))
        deleted, replaced = deleting.result(timeout=10), replacing.result(timeout=10)
    assert deleted != replaced
    exported = store.export()["profile"]
    assert exported["authorization_generation"] == 1
    if deleted:
        assert exported["entries"] == exported["episodes"] == exported["events"] == []
    else:
        assert exported["entries"][0]["reusable_intended_text"] == "ochre"
        assert len(exported["episodes"]) == len(exported["events"]) == 2


def test_http_exact_snapshot_receipt_and_historical_retry(client, initialized_settings):
    original = " \t🧭\r\n  umber\nCafe\u0301\u00a0 "
    payload = client_approval(client, original_text=original, mappings=[mapping(start=7)])
    saved = client.post(PATH, json=payload)
    assert saved.status_code == 201, saved.text
    historical = saved.json()["approval"]
    assert historical["original_text"] == original
    assert historical["mappings"][0]["saved_entry_revision"] == 1
    assert saved.json()["receipt_version"] == "personal-correction-receipt-v3"
    # Restart changes instance only. An exact UUID resolves before that precondition.
    other = TestClient(create_app(initialized_settings))
    with sqlite3.connect(initialized_settings.database_path) as db:
        db.execute("UPDATE personal_correction_profiles SET enabled=0, authorization_generation=9")
        db.execute("UPDATE personal_correction_entries SET enabled=0, revision=8")
    before = snapshot(initialized_settings.database_path)
    retry = other.post(
        PATH,
        content=json.dumps(payload, sort_keys=True),
        headers={"Content-Type": "application/json"},
    )
    assert retry.status_code == 200
    assert retry.json()["approval"] == historical
    assert retry.json()["profile"] == {"enabled": False, "authorization_generation": 9}
    assert retry.json()["corrections"][0]["enabled"] is False
    assert other.get(PATH + "/" + payload["approval_id"]).json() == retry.json()
    assert snapshot(initialized_settings.database_path) == before
    assert retry.headers["cache-control"] == "no-store"


def test_http_deletion_retains_empty_disabled_profile_and_rejects_old_save(
    client, initialized_settings
):
    from local_text.managed_backups import SafetyStore

    payload = client_approval(client)
    saved = client.post(PATH, json=payload).json()
    target = saved["approval"]["mappings"][0]
    assert (
        client.put(
            "/api/personal-corrections/profile",
            json={
                "enabled": False,
                "expected_authorization_generation": 0,
            },
        ).status_code
        == 200
    )
    path = "/api/personal-corrections/entries/" + target["entry_id"]
    conditions = {"expected_revision": 1, "expected_authorization_generation": 1}
    before = snapshot(initialized_settings.database_path)
    preview = client.post(path + "/deletion-preview", json=conditions)
    assert preview.status_code == 200
    assert snapshot(initialized_settings.database_path) == before
    assert preview.json()["affected_episode_count"] == 1
    conditions["graph_fingerprint"] = preview.json()["graph_fingerprint"]
    deleted = client.request("DELETE", path, json=conditions)
    assert deleted.status_code == 200, deleted.text
    assert deleted.headers["cache-control"] == "no-store"
    assert deleted.json()["authorization_generation"] == 2
    assert client.get(PATH + "/" + payload["approval_id"]).status_code == 404
    assert client.post(PATH, json=payload).json()["detail"]["code"] == "authorization_changed"
    assert client.get("/api/personal-corrections/export").json()["profile"] == {
        "enabled": False,
        "authorization_generation": 2,
        "entries": [],
        "episodes": [],
        "events": [],
    }
    after = snapshot(initialized_settings.database_path)
    assert client.request("DELETE", path, json=conditions).status_code == 404
    assert snapshot(initialized_settings.database_path) == after
    with SafetyStore.for_database(initialized_settings.database_path).operation() as operation:
        assert operation.generation_floor == 2
        records = operation.committed_since(0)
        assert len(records) == 1
        assert records[0]["entry_ids"] == [target["entry_id"]]
        assert records[0]["approval_ids"] == [payload["approval_id"]]


@pytest.mark.parametrize("alias_scope", [False, True])
def test_http_deletion_rechecks_shared_graph_and_preserves_surviving_state(client, alias_scope):
    payload = client_approval(
        client,
        original_text="umber tan grey",
        mappings=[mapping(), mapping("tan", "teal", start=6), mapping("grey", "green", start=10)],
    )
    saved = client.post(PATH, json=payload).json()
    target, survivor, other = saved["approval"]["mappings"]
    # Equal wording in another explicitly restricted correction is not a deletion target.
    independent = client_approval(client, mappings=[mapping(applicability_context="separate")])
    independent_saved = client.post(PATH, json=independent).json()
    path = "/api/personal-corrections/entries/" + target["entry_id"]
    if alias_scope:
        path += "/aliases/" + target["alias_id"]
    conditions = {"expected_revision": 1, "expected_authorization_generation": 0}
    preview = client.post(path + "/deletion-preview", json=conditions)
    assert preview.status_code == 200
    assert preview.json()["affected_mapping_count"] == 3
    assert preview.json()["surviving_entry_count"] == (3 if alias_scope else 2)
    stale = {**conditions, "graph_fingerprint": preview.json()["graph_fingerprint"]}
    # Ordinary saves add shared evidence without changing entry revision/profile generation.
    newer = client_approval(client)
    assert client.post(PATH, json=newer).status_code == 201
    assert client.request("DELETE", path, json=stale).status_code == 409
    fresh = client.post(path + "/deletion-preview", json=conditions).json()
    assert fresh["affected_episode_count"] == 2
    assert fresh["graph_fingerprint"] != stale["graph_fingerprint"]
    assert (
        client.request(
            "DELETE",
            path,
            json={
                **conditions,
                "graph_fingerprint": fresh["graph_fingerprint"],
            },
        ).status_code
        == 200
    )
    profile = client.get("/api/personal-corrections/export").json()["profile"]
    expected = {
        survivor["entry_id"],
        other["entry_id"],
        independent_saved["approval"]["mappings"][0]["entry_id"],
    }
    if alias_scope:
        expected.add(target["entry_id"])
        retained = next(entry for entry in profile["entries"] if entry["id"] == target["entry_id"])
        assert retained["revision"] == 2
        assert retained["aliases"] == []
    assert {entry["id"] for entry in profile["entries"]} == expected
    assert [episode["approval_id"] for episode in profile["episodes"]] == [
        independent["approval_id"]
    ]
    assert len(profile["events"]) == 1
    assert client.get(PATH + "/" + payload["approval_id"]).status_code == 404
    assert client.get(PATH + "/" + newer["approval_id"]).status_code == 404
    # Intact historical retries still reconcile read-only before generation checks.
    assert client.post(PATH, json=independent).status_code == 200
    assert client.post(PATH, json=payload).json()["detail"]["code"] == "authorization_changed"


@pytest.mark.parametrize("failure", ["prepare", "marker", "finalize"])
def test_deletion_failures_reconcile_real_journal_and_atomic_marker(
    client,
    initialized_settings,
    monkeypatch,
    failure,
):
    from local_text.correction_deletion import marker_generation
    from local_text.managed_backups import SafetyError, SafetyOperation, SafetyStore

    payload = client_approval(client)
    target = client.post(PATH, json=payload).json()["approval"]["mappings"][0]
    path = "/api/personal-corrections/entries/" + target["entry_id"]
    conditions = {"expected_revision": 1, "expected_authorization_generation": 0}
    preview = client.post(path + "/deletion-preview", json=conditions).json()
    conditions["graph_fingerprint"] = preview["graph_fingerprint"]
    safety = SafetyStore.for_database(initialized_settings.database_path)
    with safety.operation(create=True):
        pass
    before = snapshot(initialized_settings.database_path)
    with monkeypatch.context() as faults:
        if failure == "prepare":
            original = SafetyOperation.prepare

            def fail_after_prepare(self, **kwargs):
                original(self, **kwargs)
                raise SafetyError("injected after durable prepare")

            faults.setattr(SafetyOperation, "prepare", fail_after_prepare)
        elif failure == "finalize":

            def fail_finalize(self, *args):
                raise SafetyError("injected before finalization")

            faults.setattr(SafetyOperation, "finalize", fail_finalize)
        else:
            with sqlite3.connect(initialized_settings.database_path) as connection:
                connection.execute(
                    "CREATE TRIGGER synthetic_marker_failure BEFORE INSERT ON "
                    "personal_correction_deletion_markers BEGIN SELECT RAISE(ABORT, 'fault'); END"
                )
        result = client.request("DELETE", path, json=conditions)
    assert result.status_code == 503
    assert result.headers["cache-control"] == "no-store"
    assert "unknown" in result.json()["detail"]["message"]
    if failure == "marker":
        with sqlite3.connect(initialized_settings.database_path) as connection:
            connection.execute("DROP TRIGGER synthetic_marker_failure")
    if failure != "finalize":
        assert snapshot(initialized_settings.database_path) == before
        assert client.get(PATH + "/" + payload["approval_id"]).status_code == 200
    else:
        assert client.get(PATH + "/" + payload["approval_id"]).status_code == 404
        assert client.get("/api/personal-corrections").json()["authorization_generation"] == 1
    with safety.operation() as operation:
        with pytest.raises(SafetyError, match="pending"):
            operation.committed_since(0)
        with sqlite3.connect(initialized_settings.database_path) as connection:
            operation.reconcile(lambda record: marker_generation(connection, record))
        records = operation.committed_since(0)
        assert len(records) == (1 if failure == "finalize" else 0)
    # A repeat after commit is missing, not a second generation advance.
    assert client.request("DELETE", path, json=conditions).status_code == (
        404 if failure == "finalize" else 200
    )
    assert client.get("/api/personal-corrections").json()["authorization_generation"] == 1


def test_deletion_rejects_stale_invalid_and_unowned_targets_without_writes(
    client, initialized_settings
):
    payload = client_approval(client)
    target = client.post(PATH, json=payload).json()["approval"]["mappings"][0]
    path = "/api/personal-corrections/entries/" + target["entry_id"]
    conditions = {"expected_revision": 1, "expected_authorization_generation": 0}
    preview = client.post(path + "/deletion-preview", json=conditions).json()
    confirmed = {**conditions, "graph_fingerprint": preview["graph_fingerprint"]}
    before = snapshot(initialized_settings.database_path)
    for changes in (
        {"expected_revision": 2},
        {"expected_authorization_generation": 1},
        {"graph_fingerprint": "0" * 64},
    ):
        assert client.request("DELETE", path, json={**confirmed, **changes}).status_code == 409
    assert (
        client.request("DELETE", path + "/aliases/" + str(uuid4()), json=confirmed).status_code
        == 404
    )
    assert client.request("DELETE", path.upper(), json=confirmed).status_code == 404
    for content, expected in (
        (json.dumps({**confirmed, "private wording": "synthetic secret"}), 422),
        ('{"expected_revision":1,"expected_revision":2}', 422),
        (json.dumps({**confirmed, "expected_revision": True}), 422),
        (" " * 1025, 413),
    ):
        rejected = client.request(
            "DELETE",
            path,
            content=content,
            headers={
                "Content-Type": "application/json",
            },
        )
        assert rejected.status_code == expected
        assert rejected.headers["cache-control"] == "no-store"
        assert "synthetic secret" not in rejected.text
    assert snapshot(initialized_settings.database_path) == before
    # Cancellation is just discarding the read-only preview. Counter exhaustion
    # likewise refuses before writing an intent or modifying the live graph.
    with sqlite3.connect(initialized_settings.database_path) as connection:
        connection.execute(
            "UPDATE personal_correction_profiles SET authorization_generation=?",
            (2**53 - 1,),
        )
    exhausted = snapshot(initialized_settings.database_path)
    assert (
        client.post(
            path + "/deletion-preview",
            json={
                **conditions,
                "expected_authorization_generation": 2**53 - 1,
            },
        ).status_code
        == 409
    )
    assert snapshot(initialized_settings.database_path) == exhausted


@pytest.mark.parametrize("field", ["original", "binding", "restriction", "provenance", "order"])
def test_changed_uuid_is_not_a_retry(client, initialized_settings, field):
    payload = client_approval(
        client,
        original_text="umber umber",
        mappings=[
            mapping(
                occurrences=[occurrence(0), occurrence(6)],
            )
        ],
    )
    assert client.post(PATH, json=payload).status_code == 201
    changed = copy.deepcopy(payload)
    if field == "original":
        changed["original_text"] += " "
    elif field == "binding":
        changed["binding"]["passage_id"] = str(uuid4())
    elif field == "restriction":
        changed["mappings"][0]["applicability_context"] = "Only parcels"
    elif field == "provenance":
        changed["mappings"][0]["occurrences"][0]["generation_request_id"] = str(uuid4())
    else:
        changed["mappings"][0]["occurrences"].reverse()
    before = snapshot(initialized_settings.database_path)
    response = client.post(PATH, json=changed)
    assert response.status_code == 409, response.text
    assert response.json()["detail"]["code"] == "approval_payload_changed"
    assert snapshot(initialized_settings.database_path) == before


def test_named_replacement_preserves_alias_history_and_disablement(store):
    first = approval(store.application_instance_id)
    saved, _ = save(store, first)
    with store.database.session_factory.begin() as session:
        session.execute(text("UPDATE personal_correction_entries SET enabled=0"))
    store.set_profile_enabled(False, expected_authorization_generation=0)
    proposed = approval(
        store.application_instance_id,
        expected_authorization_generation=1,
        mappings=[mapping(after="ochre", replacement=replacement(saved, enabled=False))],
    )
    revised, created = save(store, proposed)
    assert created
    old, new = saved["approval"]["mappings"][0], revised["approval"]["mappings"][0]
    assert (new["entry_id"], new["alias_id"]) == (old["entry_id"], old["alias_id"])
    assert new["saved_entry_revision"] == 2
    assert revised["profile"] == {"enabled": False, "authorization_generation": 2}
    assert revised["corrections"][0]["enabled"] is False
    assert revised["corrections"][0]["aliases"][0]["observed_alias"] == "umber"
    assert store.approval_detail(first["approval_id"])["approval"] == saved["approval"]
    assert save(store, proposed)[0]["approval"] == revised["approval"]
    changed = copy.deepcopy(proposed)
    changed["mappings"][0]["replacement"]["confirmed_old"]["enabled"] = True
    with pytest.raises(PreparedConflict, match="approval_payload_changed"):
        save(store, changed)


@pytest.mark.parametrize(
    "conflict", ["stale", "old", "collision", "disabled_collision", "duplicate", "missing"]
)
def test_replacement_conflict_rolls_back_whole_mixed_batch(store, conflict):
    saved, _ = save(store, approval(store.application_instance_id))
    replace = replacement(saved)
    if conflict == "stale":
        replace["expected_entry_revision"] = 2
    elif conflict == "old":
        replace["confirmed_old"]["enabled"] = False
    elif conflict == "missing":
        replace["replace_entry_id"] = str(uuid4())
    if conflict in ("collision", "disabled_collision"):
        collision, _ = save(
            store, approval(store.application_instance_id, mappings=[mapping(after="ochre")])
        )
        if conflict == "disabled_collision":
            with sqlite3.connect(store.database.path) as db:
                db.execute(
                    "UPDATE personal_correction_entries SET enabled=0 WHERE id=?",
                    (collision["approval"]["mappings"][0]["entry_id"],),
                )
    mappings = [mapping(after="ochre", replacement=replace), mapping("boot", "boat", start=6)]
    if conflict == "duplicate":
        mappings[1]["replacement"] = copy.deepcopy(replace)
    payload = approval(store.application_instance_id, original_text="umber boot", mappings=mappings)
    before = snapshot(store.database.path)
    with pytest.raises((PreparedConflict, ValidationError), match="replacement_conflict"):
        save(store, payload)
    assert snapshot(store.database.path) == before


def test_multi_alias_target_is_refused_without_deleting_aliases_or_history(store):
    saved, _ = save(store, approval(store.application_instance_id))
    with sqlite3.connect(store.database.path) as db:
        db.execute(
            "INSERT INTO personal_correction_aliases "
            "SELECT ?, owner_id, entry_id, 'other wording', 'other wording', "
            "created_at, updated_at "
            "FROM personal_correction_aliases",
            (str(uuid4()),),
        )
    before = snapshot(store.database.path)
    with pytest.raises(PreparedConflict, match="replacement_conflict"):
        save(
            store,
            approval(
                store.application_instance_id,
                mappings=[mapping(after="ochre", replacement=replacement(saved))],
            ),
        )
    assert snapshot(store.database.path) == before


def test_deleted_uuid_cannot_replay_as_fresh_save_with_retained_generation(store):
    saved, _ = save(store, approval(store.application_instance_id))
    payload = approval(
        store.application_instance_id,
        mappings=[mapping(after="ochre", replacement=replacement(saved))],
    )
    save(store, payload)
    with sqlite3.connect(store.database.path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute(
            "DELETE FROM personal_correction_episodes WHERE approval_id=?",
            (payload["approval_id"],),
        )
    before = snapshot(store.database.path)
    with pytest.raises(PreparedConflict, match="authorization_changed"):
        save(store, payload)
    assert snapshot(store.database.path) == before


def test_http_storage_failure_is_private_unknown_and_atomic(
    client, initialized_settings, monkeypatch
):
    payload = client_approval(client)
    before = snapshot(initialized_settings.database_path)

    def unavailable(*args, **kwargs):
        raise OperationalError("private database detail", {"original_text": "umber"}, None)

    monkeypatch.setattr(PersonalCorrectionStore, "approve_prepared_mappings", unavailable)
    response = client.post(PATH, json=payload)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "personal_correction_save_unavailable"
    assert "unknown" in response.json()["detail"]["message"]
    assert "private" not in response.text and "umber" not in response.text
    assert response.headers["cache-control"] == "no-store"
    assert snapshot(initialized_settings.database_path) == before


def test_http_candidate_profile_failure_is_private_and_no_store(
    client, initialized_settings, monkeypatch
):
    before = snapshot(initialized_settings.database_path)

    def unavailable(*args, **kwargs):
        raise OperationalError("private database detail", {"original_text": "umber"}, None)

    monkeypatch.setattr(PersonalCorrectionStore, "read", unavailable)
    with TestClient(client.app, raise_server_exceptions=False) as failing_client:
        response = failing_client.post(CANDIDATES, json=candidates())
    assert response.status_code == 503
    assert response.json() == {"detail": {"code": "personal_correction_approval_unavailable"}}
    assert response.headers["cache-control"] == "no-store"
    assert "private" not in response.text and "umber" not in response.text
    assert snapshot(initialized_settings.database_path) == before


@pytest.mark.parametrize("point", ["snapshot", "first_replacement"])
def test_injected_failure_rolls_back_original_replacements_and_events(store, point):
    one, _ = save(store, approval(store.application_instance_id))
    two, _ = save(
        store,
        approval(
            store.application_instance_id, original_text="boot", mappings=[mapping("boot", "boat")]
        ),
    )
    payload = approval(
        store.application_instance_id,
        original_text="umber boot",
        mappings=[
            mapping(after="ochre", replacement=replacement(one)),
            mapping("boot", "coat", start=6, replacement=replacement(two)),
        ],
    )
    before = snapshot(store.database.path)

    def fail(connection, cursor, statement, parameters, context, many):
        if point == "snapshot" and statement.startswith("INSERT INTO personal_correction_episodes"):
            raise OperationalError("synthetic private failure", {}, None)
        if point == "first_replacement" and statement.startswith(
            "INSERT INTO personal_correction_episode_mappings"
        ):
            raise OperationalError("synthetic private failure", {}, None)

    event.listen(store.database.engine, "after_cursor_execute", fail)
    try:
        with pytest.raises(OperationalError):
            save(store, payload)
    finally:
        event.remove(store.database.engine, "after_cursor_execute", fail)
    assert snapshot(store.database.path) == before


def test_concurrent_replacement_has_one_winner(store):
    saved, _ = save(store, approval(store.application_instance_id))
    payloads = [
        approval(
            store.application_instance_id,
            mappings=[
                mapping(
                    after=after,
                    replacement=replacement(saved),
                )
            ],
        )
        for after in ("ochre", "ivory")
    ]
    barrier = Barrier(2)

    def run(payload):
        barrier.wait(timeout=10)
        try:
            return save(store, payload)[1]
        except PreparedConflict as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(run, payloads))
    assert sorted(map(str, results)) == ["True", "authorization_changed"]
    assert len(store.recent_approvals()["episodes"]) == 2
    assert store.read().authorization_generation == 1


def test_candidate_is_provider_free_volatile_and_not_authority(client, store, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("provider or prompt access")

    monkeypatch.setattr("local_text.app.PromptStore.active", forbidden)
    monkeypatch.setattr("local_text.app.CleanupService.clean", forbidden)
    before = snapshot(store.database.path)
    request = candidates()
    response = client.post(CANDIDATES, json=request)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["binding"] == request["binding"]
    assert result["comparison_status"] == "complete"
    assert result["candidates"][0]["mapping"]["reusable_intended_text"] == "amber"
    assert snapshot(store.database.path) == before
    assert not {"original_text", "starting_prepared_text", "current_prepared_text"} & result.keys()
    for intent in ("style_only", "unresolved"):
        request["occurrences"][0]["intent"] = intent
        assert not client.post(CANDIDATES, json=request).json()["candidates"][0]["saveable"]
    payload = client_approval(client)
    payload["mappings"][0]["after_change_span"]["end"] = 2
    assert client.post(PATH, json=payload).status_code == 422
    assert snapshot(store.database.path) == before


@pytest.mark.parametrize("count", [64, 65])
def test_exact_grouping_occurrence_limit_and_order(client, count):
    payload = client_approval(
        client,
        original_text=" ".join(["umber"] * count),
        mappings=[
            mapping(
                occurrences=[occurrence(i * 6) for i in range(count)],
            )
        ],
    )
    response = client.post(PATH, json=payload)
    assert response.status_code == (201 if count == 64 else 422), response.text
    if count == 64:
        assert [
            o["occurrence_id"] for o in response.json()["approval"]["mappings"][0]["occurrences"]
        ] == [o["occurrence_id"] for o in payload["mappings"][0]["occurrences"]]


@pytest.mark.parametrize("length", [100_000, 100_001])
def test_original_unicode_boundary(client, length):
    payload = client_approval(client, original_text="umber" + "🧭" * (length - 5))
    response = client.post(PATH, json=payload)
    assert response.status_code == (201 if length == 100_000 else 422)
    if response.status_code == 201:
        assert response.json()["approval"]["original_text"] == payload["original_text"]


@pytest.mark.parametrize("route", [PATH, CANDIDATES])
@pytest.mark.parametrize("headers", [{}, {"Content-Length": "1"}, {"Transfer-Encoding": "chunked"}])
def test_actual_wire_limit_before_parsing(client, route, headers):
    headers = {"Content-Type": "application/json", **headers}
    body = b"{" + b" " * (WIRE_LIMIT - 2) + b"}"
    # At cap is parseable but invalid schema; one beyond is transport 413, not parser 422.
    assert (
        client.post(route, content=iter([body[:10], body[10:]]), headers=headers).status_code == 422
    )
    response = client.post(route, content=iter([body, b" "]), headers=headers)
    assert response.status_code == 413
    assert response.json() == {"detail": {"code": "request_too_large"}}
    assert response.headers["cache-control"] == "no-store"


def test_maximum_escaped_astral_transport(client):
    text = "🧭" * 100_000
    payload = candidates(
        original_text=text,
        starting_prepared_text=text,
        current_prepared_text=text,
        regions=[],
        occurrences=[],
    )
    body = json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode()
    assert 3_600_000 < len(body) < 4_124_288 < WIRE_LIMIT
    response = client.post(
        CANDIDATES,
        content=iter([body[:1_234_567], body[1_234_567:]]),
        headers={"Content-Type": "application/json", "Content-Length": "1"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["comparison_status"] == "complete"
    assert response.json()["candidates"] == []


@pytest.mark.parametrize(
    "body,headers",
    [
        (b'{"private":1,"private":2}', {}),
        (b'{"private":{"duplicate":1,"duplicate":2}}', {}),
        (b'{"private":NaN}', {}),
        (b'{"private":"\xff"}', {}),
        (b"{}", {"Content-Encoding": "gzip"}),
        (b"{}", {"Content-Type": "text/plain"}),
    ],
)
def test_invalid_transport_is_private(client, body, headers):
    response = client.post(
        PATH, content=body, headers={"Content-Type": "application/json", **headers}
    )
    assert response.status_code == 422
    assert response.json() == {"detail": {"code": "invalid_review"}}
    assert response.headers["cache-control"] == "no-store"


def test_envelope_boundary():
    # Exact independent compact-JSON arithmetic, including quotes and braces.
    check_envelope({"x": "a" * (ENVELOPE_LIMIT - 8)})
    with pytest.raises(ValueError):
        check_envelope({"x": "a" * (ENVELOPE_LIMIT - 7)})


@pytest.mark.parametrize(
    "changes",
    [
        {"expected_authorization_generation": True},
        {"expected_authorization_generation": 2**53},
        {"original_text": "private\ud800"},
        {"original_text": "private\x00"},
        {"original_text": "private\x85"},
        {"extra_private": {}},
        {"mappings": []},
    ],
)
def test_http_and_unchecked_store_reject_privately(client, store, changes):
    payload = approval(store.application_instance_id, **changes)
    before = snapshot(store.database.path)
    response = client.post(
        PATH, content=json.dumps(payload), headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert "private" not in response.text
    # model_construct bypasses HTTP and all Pydantic validation deliberately.
    unchecked = (
        PreparedApproval.model_construct(**payload) if "extra_private" not in payload else payload
    )
    with pytest.raises((ValidationError, ValueError)):
        store.approve_prepared_mappings(unchecked)
    assert snapshot(store.database.path) == before


def test_shared_budget_includes_independent_store_passes(store):
    payload = PreparedApproval.model_validate(approval(store.application_instance_id))
    with comparison_work() as budget:
        budget.cells = 2_097_152
        with pytest.raises(ComparisonLimit):
            store.approve_prepared_mappings(payload)
        assert budget.cells == 2_097_152
    assert store.recent_approvals()["episodes"] == []


def test_http_and_store_share_remaining_budget_before_any_write(client, initialized_settings):
    payload = client_approval(client)
    before = snapshot(initialized_settings.database_path)
    with comparison_work() as budget:
        # HTTP's four cells fit; independent store validation needs four more.
        budget.cells = 2_097_152 - 7
        response = client.post(PATH, json=payload)
        assert response.status_code == 422
        assert response.json() == {"detail": {"code": "comparison_limit"}}
        assert budget.cells == 2_097_152
    assert snapshot(initialized_settings.database_path) == before
    assert client.post(PATH, json=payload).status_code == 201


def test_direct_batch_anchor_cannot_touch_neighboring_zero_width_change(client, store):
    addition = mapping(
        "parcel ",
        "parcel blue ",
        operation="addition",
        before_change_span={"start": 7, "end": 7},
        after_change_span={"start": 7, "end": 12},
    )
    neighbor = mapping(
        "boot",
        "boat",
        start=7,
        occurrences=[
            occurrence(7, before="boot", after="boat", current_range={"start": 12, "end": 16})
        ],
    )
    payload = client_approval(client, original_text="parcel boot", mappings=[addition, neighbor])
    # Each isolated mapping is valid. Only their touching zero-width boundary conflicts.
    for selected in (addition, neighbor):
        PreparedApproval.model_validate({**payload, "mappings": [selected]})
    before = snapshot(store.database.path)
    assert client.post(PATH, json=payload).status_code == 422
    with pytest.raises(ValidationError, match="another selected change"):
        store.approve_prepared_mappings(payload)
    assert snapshot(store.database.path) == before


def test_recent_is_content_free_keyset_and_owner_scoped(store, client):
    approvals = [approval(store.application_instance_id) for _ in range(3)]
    saved = [save(store, payload)[0] for payload in approvals]
    first = client.get(PATH, params={"limit": 2})
    assert first.status_code == 200
    page = first.json()
    assert [row["approval_id"] for row in page["episodes"]] == [
        s["approval"]["approval_id"] for s in reversed(saved[1:])
    ]
    second = client.get(PATH, params={"limit": 2, "cursor": page["next_cursor"]}).json()
    assert [row["approval_id"] for row in second["episodes"]] == [approvals[0]["approval_id"]]
    assert second["next_cursor"] is None
    assert "umber" not in first.text and "amber" not in first.text
    assert all(row["mapping_count"] == 1 and row["snapshot_available"] for row in page["episodes"])
    before = snapshot(store.database.path)
    for hours in (2, -5):
        boundary = json.loads(page["next_cursor"])
        boundary["created_at"] = (
            datetime.fromisoformat(boundary["created_at"])
            .astimezone(timezone(timedelta(hours=hours)))
            .isoformat()
        )
        cursor = json.dumps(boundary)
        response = client.get(PATH, params={"limit": 2, "cursor": cursor})
        assert response.status_code == 422
        assert response.json()["detail"]["code"] == "invalid_review"
        assert response.headers["cache-control"] == "no-store"
        with pytest.raises(ValueError, match="invalid cursor"):
            store.recent_approvals(limit=2, cursor=cursor)
    assert snapshot(store.database.path) == before
    for params in (
        {"limit": 0},
        {"limit": 51},
        {"cursor": '{"private":true}'},
        {"cursor": "private"},
    ):
        response = client.get(PATH, params=params)
        assert response.status_code == 422
        assert "private" not in response.text
    assert client.get(PATH + "/" + str(uuid4())).status_code == 404


def test_entry_history_is_bounded_content_minimized_and_read_only(store, client, monkeypatch):
    import local_text.prepared_corrections as prepared

    monkeypatch.setattr(prepared, "utc_now", lambda: datetime(2026, 12, 3, tzinfo=UTC))
    saved = [save(store, approval(store.application_instance_id))[0] for _ in range(22)]
    independent, _ = save(store, approval(
        store.application_instance_id, original_text="tan", mappings=[mapping("tan", "teal")],
    ))
    target = saved[0]["approval"]["mappings"][0]["entry_id"]
    with sqlite3.connect(store.database.path) as db:
        db.execute("UPDATE personal_correction_entries SET enabled=0 WHERE id=?", (target,))
    before = snapshot(store.database.path)
    response = client.get(f"/api/personal-corrections/entries/{target}/history")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    history = response.json()
    assert history["episode_count"] == history["event_count"] == 22
    assert len(history["episodes"]) == len(history["events"]) == 20
    ordered = sorted(saved, key=lambda item: item["approval"]["id"], reverse=True)
    assert [item["approval_id"] for item in history["episodes"]] == [
        item["approval"]["approval_id"] for item in ordered[:20]
    ]
    assert set(history["episodes"][0]) == {
        "approval_id", "created_at", "correction_contract_version",
    }
    assert all(set(item) == {
        "id", "episode_id", "alias_id", "use_id", "event_type", "occurred_at",
    } for item in history["events"])
    assert independent["approval"]["approval_id"] not in response.text
    for private in ("umber", "amber", "tan", "teal", "original_text", "owner_id"):
        assert private not in response.text
    missing = client.get(f"/api/personal-corrections/entries/{uuid4()}/history")
    assert missing.status_code == 404
    assert missing.headers["cache-control"] == "no-store"
    assert snapshot(store.database.path) == before


def test_entry_history_loses_shared_evidence_after_deletion(client):
    payload = client_approval(client, original_text="umber tan", mappings=[
        mapping(), mapping("tan", "teal", start=6),
    ])
    saved = client.post(PATH, json=payload).json()
    target, survivor = saved["approval"]["mappings"]
    path = f"/api/personal-corrections/entries/{target['entry_id']}"
    conditions = {"expected_revision": 1, "expected_authorization_generation": 0}
    preview = client.post(path + "/deletion-preview", json=conditions).json()
    assert client.request("DELETE", path, json={
        **conditions, "graph_fingerprint": preview["graph_fingerprint"],
    }).status_code == 200
    assert client.get(path + "/history").status_code == 404
    retained = client.get(
        f"/api/personal-corrections/entries/{survivor['entry_id']}/history"
    ).json()
    assert retained["episode_count"] == retained["event_count"] == 0
    assert retained["episodes"] == retained["events"] == []


def test_recent_ties_and_deleted_page_boundary_remain_read_only(store, client, monkeypatch):
    # Equal timestamps must use the episode ID, including when that boundary is deleted.
    import local_text.prepared_corrections as prepared

    monkeypatch.setattr(prepared, "utc_now", lambda: datetime(2026, 12, 3, tzinfo=UTC))
    saved = [save(store, approval(store.application_instance_id))[0] for _ in range(5)]
    ordered = sorted(saved, key=lambda item: item["approval"]["id"], reverse=True)
    first = client.get(PATH, params={"limit": 2})
    assert first.headers["cache-control"] == "no-store"
    page = first.json()
    assert [item["episode_id"] for item in page["episodes"]] == [
        item["approval"]["id"] for item in ordered[:2]
    ]
    deleted = ordered[1]["approval"]["approval_id"]
    with sqlite3.connect(store.database.path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("DELETE FROM personal_correction_episodes WHERE approval_id=?", (deleted,))
    before = snapshot(store.database.path)
    second = client.get(PATH, params={"limit": 2, "cursor": page["next_cursor"]}).json()
    last = client.get(PATH, params={"limit": 2, "cursor": second["next_cursor"]}).json()
    assert [item["episode_id"] for item in second["episodes"] + last["episodes"]] == [
        item["approval"]["id"] for item in ordered[2:]
    ]
    assert last["next_cursor"] is None
    for identifier in (deleted, str(uuid4())):
        missing = client.get(PATH + "/" + identifier)
        assert missing.status_code == 404
        assert missing.headers["cache-control"] == "no-store"
        assert "does not prove" in missing.json()["detail"]["message"]
        assert "umber" not in missing.text and "amber" not in missing.text
    assert snapshot(store.database.path) == before


@pytest.mark.parametrize("count", [20, 21])
def test_mapping_count_and_display_order_are_exact(client, count):
    phrases = [f"umber{i}" for i in range(count)]
    original = " ".join(phrases)
    mappings, start = [], 0
    for i, phrase in enumerate(phrases):
        mappings.append(mapping(phrase, f"amber{i}", start=start))
        start += len(phrase) + 1
    mappings.reverse()  # Approval order is display order, not coordinate sorting.
    payload = client_approval(client, original_text=original, mappings=mappings)
    response = client.post(PATH, json=payload)
    assert response.status_code == (201 if count == 20 else 422)
    if count == 20:
        rows = response.json()["approval"]["mappings"]
        assert [m["ordinal"] for m in rows] == list(range(1, 21))
        assert [m["reusable_before_text"] for m in rows] == list(reversed(phrases))


@pytest.mark.parametrize("length", [200, 201])
def test_phrase_codepoint_boundary(client, length):
    before, after = "𐐀" * length, "𐐁" * length
    response = client.post(
        PATH,
        json=client_approval(
            client,
            original_text=before,
            mappings=[mapping(before, after)],
        ),
    )
    assert response.status_code == (201 if length == 200 else 422)


@pytest.mark.parametrize("length", [500, 501])
def test_restriction_and_sentence_boundaries(client, length):
    response = client.post(
        PATH,
        json=client_approval(
            client,
            observed_sentence="𐐀" * length,
            intended_sentence="𐐁" * length,
            mappings=[mapping(applicability_context="🧭" * length)],
        ),
    )
    assert response.status_code == (201 if length == 500 else 422)


def test_only_blank_restriction_normalizes_not_empty_original_or_sentences(store):
    payload = approval(
        store.application_instance_id,
        original_text="",
        observed_sentence="",
        intended_sentence="  ",
        mappings=[
            mapping(
                applicability_context="  ",
                occurrences=[
                    occurrence(
                        source_layer="starting_prepared",
                        source_revision=0,
                        provenance="manual",
                    )
                ],
            )
        ],
    )
    saved, _ = save(store, payload)
    assert saved["approval"]["original_text"] == ""
    assert saved["approval"]["observed_sentence"] == ""
    assert saved["approval"]["intended_sentence"] == "  "
    payload["mappings"][0]["applicability_context"] = None
    assert save(store, payload)[0]["approval"] == saved["approval"]
    payload["observed_sentence"] = None
    with pytest.raises(PreparedConflict, match="approval_payload_changed"):
        save(store, payload)


@pytest.mark.parametrize("ancestry", ["manual", "mixed", "accepted_suggestion"])
def test_client_declared_prepared_evidence_never_archives_prepared(store, ancestry):
    accepted = ancestry == "accepted_suggestion"
    o = occurrence(
        source_layer="accepted_source" if accepted else "starting_prepared",
        source_revision=1 if accepted else 0,
        provenance=ancestry,
        generation_request_id=str(uuid4()),
        finding_id=str(uuid4()) if accepted else None,
        alternative_id=str(uuid4()) if accepted else None,
    )
    payload = approval(
        store.application_instance_id,
        original_text="independent Original",
        mappings=[mapping(occurrences=[o])],
    )
    saved, _ = save(store, payload)
    stored = saved["approval"]["mappings"][0]["occurrences"][0]
    assert stored.items() >= o.items()
    assert "accepted_source_text" not in stored
    with sqlite3.connect(store.database.path) as db:
        columns = [r[1] for r in db.execute("PRAGMA table_info(personal_correction_episodes)")]
        assert not {"starting_prepared_text", "current_prepared_text", "draft_text"} & set(columns)


def test_normalized_equivalence_never_reenables_or_rewrites_current_rows(store):
    saved, _ = save(store, approval(store.application_instance_id))
    with sqlite3.connect(store.database.path) as db:
        db.execute("UPDATE personal_correction_entries SET enabled=0")
    store.set_profile_enabled(False, expected_authorization_generation=0)
    payload = approval(
        store.application_instance_id,
        expected_authorization_generation=1,
        original_text="ＵＭＢＥＲ",
        mappings=[mapping("ＵＭＢＥＲ", "ＡＭＢＥＲ")],
    )
    equivalent, _ = save(store, payload)
    assert equivalent["corrections"][0] == {**saved["corrections"][0], "enabled": False}
    assert equivalent["profile"] == {"enabled": False, "authorization_generation": 1}
    assert equivalent["approval"]["mappings"][0]["reusable_before_text"] == "ＵＭＢＥＲ"


@pytest.mark.parametrize("equivalent,same_uuid", [(False, False), (True, False), (True, True)])
def test_concurrent_new_saves_and_exact_uuid_reconcile(store, equivalent, same_uuid):
    first = approval(store.application_instance_id)
    second = copy.deepcopy(first) if same_uuid else approval(store.application_instance_id)
    if not equivalent:
        second.update(original_text="boot", mappings=[mapping("boot", "boat")])
    barrier = Barrier(2)

    def run(payload):
        barrier.wait(timeout=10)
        return save(store, payload)[1]

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(run, (first, second)))
    assert sum(results) == (1 if same_uuid else 2)
    assert len(store.read().entries) == (1 if equivalent else 2)
    assert len(store.recent_approvals()["episodes"]) == (1 if same_uuid else 2)


def test_multiple_replacements_advance_generation_once_and_update_alias_in_place(store):
    one, _ = save(store, approval(store.application_instance_id))
    two, _ = save(
        store,
        approval(
            store.application_instance_id, original_text="boot", mappings=[mapping("boot", "boat")]
        ),
    )
    proposed = approval(
        store.application_instance_id,
        original_text="tan shoe",
        mappings=[
            mapping("tan", "ivory", replacement=replacement(one)),
            mapping(
                "shoe",
                "coat",
                start=4,
                replacement=replacement(two),
                occurrences=[
                    occurrence(
                        4,
                        before="shoe",
                        after="coat",
                        current_range={"start": 6, "end": 10},
                    )
                ],
            ),
        ],
    )
    revised, _ = save(store, proposed)
    assert revised["profile"]["authorization_generation"] == 1
    assert [m["saved_entry_revision"] for m in revised["approval"]["mappings"]] == [2, 2]
    assert [c["aliases"][0]["id"] for c in revised["corrections"]] == [
        one["corrections"][0]["aliases"][0]["id"],
        two["corrections"][0]["aliases"][0]["id"],
    ]
    assert [c["aliases"][0]["observed_alias"] for c in revised["corrections"]] == ["tan", "shoe"]


def test_candidate_shared_budget_limit_and_mixed_source_regressions(client):
    from test_correction_evidence import evidence

    request = {**evidence(), "correction_contract_version": "personal-correction-v3"}
    response = client.post(CANDIDATES, json=request)
    assert response.status_code == 200
    assert response.json()["comparison_status"] == "complete"
    assert [r["mapping"]["operation"] for r in response.json()["candidates"]] == [
        "addition",
        "replacement",
    ]
    with comparison_work() as budget:
        budget.cells = 2_097_152
        result = client.post(CANDIDATES, json=request).json()
        assert result["comparison_status"] == "limit"
        assert result["unreviewed_regions"][0] == {
            "region_position": 1,
            "reason": "comparison_limit",
        }
        assert {r["region_position"] for r in result["unreviewed_regions"]} == {1}
    for before in ("a" * 2049, "a " * 257):
        result = client.post(
            CANDIDATES,
            json=candidates(
                original_text=before,
                regions=[
                    {
                        "source_layer": "original",
                        "source_revision": 2,
                        "source_range": {"start": 0, "end": len(before)},
                        "current_range": {"start": 0, "end": 5},
                    }
                ],
                occurrences=[],
            ),
        ).json()
        assert result["comparison_status"] == "limit"
        assert result["candidates"] == []


def test_schema_generated_maximum_candidate_envelope_fits_transport(client):
    payload = candidates(
        original_text="𐐀" * 100_000,
        starting_prepared_text="𐐀" * 100_000,
        current_prepared_text="𐐀" * 100_000,
    )
    payload["occurrences"] = [
        occurrence(
            before="𐐀" * 200,
            after="𐐀" * 200,
            source_layer="accepted_source",
            source_revision=0,
            provenance="accepted_suggestion",
            accepted_source_text="𐐀" * 200,
            generation_request_id=str(uuid4()),
            finding_id=str(uuid4()),
            alternative_id=str(uuid4()),
        )
        for _ in range(64)
    ]
    payload["regions"] = [
        {
            "source_layer": "accepted_source",
            "source_revision": 0,
            "source_range": {"start": 0, "end": 200},
            "current_range": {"start": 0, "end": 200},
            "splices": [
                {
                    "source_range": {"start": 0, "end": 200},
                    "current_range": {"start": 0, "end": 200},
                }
            ],
        }
        for _ in range(64)
    ]
    payload["requested_phrase_ranges"] = [
        {
            "region_position": i + 1,
            "queue_position": 256,
            "source_range": {"start": 0, "end": 200},
        }
        for i in range(64)
    ]
    model = PreparedCandidateRequest.model_validate(payload)
    body = model.model_dump_json(ensure_ascii=True).encode()
    envelope = model.model_dump(mode="json")
    for field in ("original_text", "starting_prepared_text", "current_prepared_text"):
        envelope[field] = ""
    assert len(json.dumps(envelope, separators=(",", ":"))) < ENVELOPE_LIMIT
    assert 3_600_000 < len(body) < 4_124_288 < WIRE_LIMIT
    result = client.post(CANDIDATES, content=body, headers={"Content-Type": "application/json"})
    assert result.status_code == 200
    assert result.json()["comparison_status"] == "ambiguous"
    assert len(result.json()["unreviewed_regions"]) >= 64


def test_v3_database_immutability_constraints_and_loss_preventing_downgrade(store):
    from alembic import command

    from local_text.admin import _alembic_config

    saved, _ = save(store, approval(store.application_instance_id))
    with sqlite3.connect(store.database.path) as db:
        for statement in (
            "UPDATE personal_correction_episodes SET original_text='altered'",
            "UPDATE personal_correction_episodes SET "
            "correction_contract_version='personal-correction-v1'",
            "UPDATE personal_correction_episode_mappings SET saved_entry_revision=9",
        ):
            with pytest.raises(sqlite3.IntegrityError, match="immutable"):
                db.execute(statement)
        db.row_factory = sqlite3.Row
        original = dict(db.execute("SELECT * FROM personal_correction_episodes").fetchone())
        evidence = dict(db.execute("SELECT * FROM personal_correction_episode_mappings").fetchone())
        for field, value in (
            ("original_text", None),
            ("original_text", "a" * 100_001),
            ("prepared_revision", 2**53),
            ("base_kind", "unknown"),
        ):
            row = {**original, "id": str(uuid4()), "approval_id": str(uuid4()), field: value}
            with pytest.raises(sqlite3.IntegrityError):
                db.execute(
                    f"INSERT INTO personal_correction_episodes ({', '.join(row)}) "
                    f"VALUES ({', '.join('?' for _ in row)})",
                    tuple(row.values()),
                )
        for field, value in (
            ("occurrences_json", None),
            ("occurrences_json", "{}"),
            ("occurrences_json", "[]"),
            ("occurrences_json", "[{}]"),
            ("saved_entry_revision", None),
            ("ordinal", 21),
            ("replacement_json", '{"replace_entry_id":"one"}'),
        ):
            row = {**evidence, "id": str(uuid4()), "ordinal": 2, field: value}
            with pytest.raises(sqlite3.IntegrityError):
                db.execute(
                    f"INSERT INTO personal_correction_episode_mappings ({', '.join(row)}) "
                    f"VALUES ({', '.join('?' for _ in row)})",
                    tuple(row.values()),
                )
    # The empty additive marker schema can downgrade independently; this test
    # exercises the populated v3 boundary, not the newer marker boundary.
    command.downgrade(_alembic_config(store.database.url), "0008_personal_corrections_v3")
    before = store.database.path.read_bytes()
    with pytest.raises(RuntimeError, match="cannot be represented losslessly"):
        command.downgrade(_alembic_config(store.database.url), "0007_personal_corrections_v2")
    assert store.database.path.read_bytes() == before
    assert store.approval_detail(saved["approval"]["approval_id"])["approval"] == saved["approval"]


def test_v3_database_nested_metadata_guards(store):
    saved, _ = save(store, approval(store.application_instance_id))
    before = snapshot(store.database.path)
    saved_occurrence = saved["approval"]["mappings"][0]["occurrences"][0]
    valid_replacement = replacement(saved)
    with sqlite3.connect(store.database.path) as db:
        db.row_factory = sqlite3.Row
        evidence = dict(db.execute("SELECT * FROM personal_correction_episode_mappings").fetchone())

        def insert(occurrence, replacement):
            row = {
                **evidence,
                "id": str(uuid4()),
                "ordinal": 2,
                "occurrences_json": json.dumps([occurrence]),
                "replacement_json": json.dumps(replacement) if replacement else None,
            }
            db.execute(
                f"INSERT INTO personal_correction_episode_mappings ({', '.join(row)}) "
                f"VALUES ({', '.join('?' for _ in row)})",
                tuple(row.values()),
            )

        # Missing/null optional ancestry and both boolean values remain representable.
        insert({k: v for k, v in saved_occurrence.items() if v is not None}, None)
        db.rollback()
        insert(saved_occurrence, valid_replacement)
        db.rollback()
        for operation, enabled in (("replacement", True), ("addition", False), ("removal", False)):
            insert(
                {
                    **saved_occurrence,
                    "generation_request_id": str(uuid4()),
                    "finding_id": str(uuid4()),
                    "alternative_id": str(uuid4()),
                },
                {
                    **valid_replacement,
                    "confirmed_old": {
                        "operation": operation,
                        "reusable_before_text": "a" * 200,
                        "reusable_intended_text": "b",
                        "applicability_context": "c" * 500,
                        "enabled": enabled,
                    },
                },
            )
            db.rollback()
        for field, value in (
            ("occurrence_id", "x" * 37),
            ("occurrence_id", "x" * 35),
            ("generation_request_id", {"arbitrary": "object"}),
            ("generation_request_id", "x" * 37),
            ("finding_id", str(uuid4())),
            ("alternative_id", str(uuid4())),
            ("finding_id", [str(uuid4())]),
        ):
            with pytest.raises(sqlite3.IntegrityError, match="invalid Personal Correction v3"):
                insert({**saved_occurrence, field: value}, None)
        for changes in (
            {"finding_id": "x" * 37, "alternative_id": str(uuid4())},
            {"finding_id": str(uuid4()), "alternative_id": {"arbitrary": "object"}},
            {"source_layer": "accepted_source", "provenance": "accepted_suggestion"},
        ):
            with pytest.raises(sqlite3.IntegrityError, match="invalid Personal Correction v3"):
                insert({**saved_occurrence, **changes}, None)
        for field, value in (
            ("replace_entry_id", "x" * 37),
            ("replace_entry_id", "x" * 35),
            ("confirmed_old", {"enabled": "not-a-boolean"}),
        ):
            with pytest.raises(sqlite3.IntegrityError, match="invalid Personal Correction v3"):
                insert(saved_occurrence, {**valid_replacement, field: value})
        for field, value in (
            ("operation", None),
            ("operation", "unknown"),
            ("reusable_before_text", 123),
            ("reusable_before_text", ""),
            ("reusable_intended_text", "b" * 201),
            ("applicability_context", {}),
            ("applicability_context", "c" * 501),
            ("enabled", 0),
            ("enabled", "false"),
            ("enabled", None),
        ):
            changed = {
                **valid_replacement,
                "confirmed_old": {**valid_replacement["confirmed_old"], field: value},
            }
            with pytest.raises(sqlite3.IntegrityError, match="invalid Personal Correction v3"):
                insert(saved_occurrence, changed)
        for missing in ("operation", "reusable_before_text", "reusable_intended_text", "enabled"):
            changed = {
                **valid_replacement,
                "confirmed_old": {
                    k: v for k, v in valid_replacement["confirmed_old"].items() if k != missing
                },
            }
            with pytest.raises(sqlite3.IntegrityError, match="invalid Personal Correction v3"):
                insert(saved_occurrence, changed)
        db.rollback()
    assert snapshot(store.database.path) == before


@pytest.mark.parametrize("declared", [None, b"1", str(WIRE_LIMIT + 1).encode()])
def test_streaming_cap_stops_consuming_before_json_or_excess_chunks(client, declared):
    # Unlike TestClient's content iterator, these are separate ASGI receive events.
    # Invalid UTF-8 at the start must still return 413, never a parser 422.
    chunks = [b"\xff", b" " * (WIRE_LIMIT - 1), b"x", b"never consumed"]
    consumed, sent = [], []
    headers = [(b"content-type", b"application/json")]
    if declared is not None:
        headers.append((b"content-length", declared))

    async def run():
        async def receive():
            index = len(consumed)
            consumed.append(index)
            return {"type": "http.request", "body": chunks[index], "more_body": True}

        async def send(message):
            sent.append(message)

        await client.app(
            {
                "type": "http",
                "asgi": {"version": "3.0", "spec_version": "2.4"},
                "method": "POST",
                "path": PATH,
                "raw_path": PATH.encode(),
                "query_string": b"",
                "headers": headers,
                "scheme": "http",
                "server": ("test", 80),
                "client": ("test", 123),
                "http_version": "1.1",
                "root_path": "",
            },
            receive,
            send,
        )

    asyncio.run(run())
    assert sent[0]["status"] == 413
    assert len(consumed) == (0 if declared == str(WIRE_LIMIT + 1).encode() else 3)
    body = b"".join(m.get("body", b"") for m in sent)
    assert json.loads(body) == {"detail": {"code": "request_too_large"}}


@pytest.mark.parametrize("management", ["disable", "delete", "edit"])
def test_replacement_serializes_with_management_without_partial_history(store, management):
    saved, _ = save(store, approval(store.application_instance_id))
    payload = approval(
        store.application_instance_id,
        mappings=[
            mapping(
                after="ochre",
                replacement=replacement(saved),
            )
        ],
    )
    barrier = Barrier(2)

    def replace():
        barrier.wait(timeout=10)
        try:
            save(store, payload)
            return "saved"
        except PreparedConflict:
            return "conflict"

    def manage():
        barrier.wait(timeout=10)
        with store.database.session_factory.begin() as session:
            session.execute(text("BEGIN IMMEDIATE"))
            if management == "delete":
                session.execute(text("DELETE FROM personal_correction_entries"))
            elif management == "disable":
                session.execute(
                    text("UPDATE personal_correction_entries SET enabled=0, revision=revision+1")
                )
            else:
                session.execute(
                    text(
                        "UPDATE personal_correction_entries SET "
                        "applicability_context='managed', revision=revision+1"
                    )
                )
            session.execute(
                text(
                    "UPDATE personal_correction_profiles "
                    "SET authorization_generation=authorization_generation+1"
                )
            )

    with ThreadPoolExecutor(max_workers=2) as executor:
        replaced = executor.submit(replace)
        managed = executor.submit(manage)
        outcome = replaced.result(timeout=10)
        managed.result(timeout=10)
    assert store.read().authorization_generation == (2 if outcome == "saved" else 1)
    with sqlite3.connect(store.database.path) as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT count(*) FROM personal_correction_episodes").fetchone()[0] == (
            2 if outcome == "saved" else 1
        )
        if management == "disable":
            assert store.read().entries[0].enabled is False
        if management == "delete":
            assert not store.read().entries
            assert db.execute("SELECT count(*) FROM personal_correction_events").fetchone()[0] == 0


def test_detail_and_recent_do_not_resolve_foreign_owner_history(store, client):
    saved, _ = save(store, approval(store.application_instance_id))
    with sqlite3.connect(store.database.path) as db:
        # Adversarial foreign history, deliberately outside the supported writer.
        db.execute("PRAGMA ignore_check_constraints=ON")
        db.execute("DROP TRIGGER pc_v2_episode_immutable")
        db.execute("UPDATE personal_correction_episodes SET owner_id='foreign'")
    response = client.get(PATH + "/" + saved["approval"]["approval_id"])
    assert response.status_code == 404
    assert "umber" not in response.text
    assert "does not prove that no save occurred" in response.text
    assert client.get(PATH).json() == {"episodes": [], "next_cursor": None}


def test_unready_history_reads_are_no_store_and_never_migrate(initialized_settings):
    with sqlite3.connect(initialized_settings.database_path) as db:
        db.execute("UPDATE alembic_version SET version_num='0007_personal_corrections_v2'")
    before = snapshot(initialized_settings.database_path)
    client = TestClient(create_app(initialized_settings))
    for path in (PATH, PATH + "/" + str(uuid4())):
        response = client.get(path)
        assert response.status_code == 503
        assert response.headers.get("cache-control") == "no-store"
    assert snapshot(initialized_settings.database_path) == before
