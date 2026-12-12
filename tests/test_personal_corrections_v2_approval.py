"""Read-only v2 cutover and retained #209 independent alignment regressions.

New-write/transaction/HTTP coverage now uses the selected v3 contract in
test_prepared_corrections.py. Legacy rows are synthetic SQL fixtures, not a
compatibility writer that could bypass the cutover.
"""

import copy
import sqlite3
from uuid import uuid4

import pytest
from alembic import command
from fastapi.testclient import TestClient
from pydantic import ValidationError
from test_personal_corrections_v2_migration import entry, episode, insert, mapping, profile

from local_text.admin import _alembic_config
from local_text.app import create_app
from local_text.config import Profile, Settings
from local_text.database import ApplicationDatabase
from local_text.personal_corrections import (
    ApprovalSpan,
    CandidateExpansion,
    PersonalCorrectionStore,
    ReviewedApproval,
    ReviewedMapping,
)
from local_text.personal_corrections import (
    reviewed_candidates as _reviewed_candidates,
)
from local_text.prepared_corrections import PreparedConflict


def reviewed_candidates(before, after, **options):
    return _reviewed_candidates(
        before,
        after,
        **{
            "source": before,
            "source_offset": 0,
            "original_selection": True,
            "expansions": (),
            **options,
        },
    )


def snapshot(path):
    with sqlite3.connect(path) as db:
        return list(db.iterdump())


def populated_v2(path):
    database = ApplicationDatabase(path)
    command.upgrade(_alembic_config(database.url), "0007_personal_corrections_v2")
    identifier = str(uuid4())
    with sqlite3.connect(path) as db:
        profile(db)
        db.execute("UPDATE personal_correction_profiles SET authorization_generation=7")
        entry(db, operation="replacement", reusable_before_text="blue boot", before_key="blue boot")
        insert(
            db,
            "aliases",
            id="alias",
            owner_id="local",
            entry_id="entry",
            observed_alias="blue boot",
            alias_key="blue boot",
            created_at="2026-11-25 12:00:00",
            updated_at="2026-11-25 12:00:00",
        )
        episode(db, approval_id=identifier, selection_end=22)
        mapping(db)
        insert(
            db,
            "events",
            owner_id="local",
            entry_id="entry",
            alias_id="alias",
            episode_id="episode",
            use_id=identifier,
            event_type="alias_observed",
            occurred_at="2026-11-25 12:00:00",
        )
    # Build expected legacy payload from known fixture fields, not current entry state.
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        row = dict(db.execute("SELECT * FROM personal_correction_episodes").fetchone())
    payload = {
        key: row[key]
        for key in ReviewedApproval.model_fields
        if key
        not in (
            "mappings",
            "expected_authorization_generation",
        )
    }
    payload["expected_authorization_generation"] = row["authorization_generation"]
    payload["mappings"] = [
        {
            "operation": "replacement",
            "reusable_before_text": "blue boot",
            "reusable_intended_text": "blue boat",
            "before_change_span": {"start": 5, "end": 9},
            "after_change_span": {"start": 5, "end": 9},
            "source_start": 13,
            "source_end": 22,
        }
    ]
    return database, payload


def test_marker_upgrade_preserves_populated_v2_and_refuses_lossy_downgrade(tmp_path):
    database, payload = populated_v2(tmp_path / "markers.sqlite3")
    config = _alembic_config(database.url)
    command.upgrade(config, "head")
    store = PersonalCorrectionStore(database)
    exported = store.export()["profile"]
    assert exported["authorization_generation"] == 7
    historical = exported["episodes"][0]
    assert historical["approval_id"] == payload["approval_id"]
    assert historical["original_text"] is None
    assert historical["mappings"][0]["saved_entry_revision"] is None
    assert historical["mappings"][0]["occurrences"] is None
    from local_text.correction_deletion import marker_generation

    record = {
        "operation_id": str(uuid4()),
        "lineage_id": str(uuid4()),
        "sequence": 1,
        "generation_floor": 8,
    }
    with sqlite3.connect(database.path) as connection:
        assert marker_generation(connection, record) is None
        connection.execute(
            "INSERT INTO personal_correction_deletion_markers VALUES (?, ?, ?, ?)",
            tuple(record.values()),
        )
        assert marker_generation(connection, record) == 8
        with pytest.raises(ValueError, match="mismatch"):
            marker_generation(connection, {**record, "lineage_id": str(uuid4())})
    before = snapshot(database.path)
    with pytest.raises(RuntimeError, match="deletion"):
        command.downgrade(config, "0008_personal_corrections_v3")
    assert snapshot(database.path) == before
    assert store.export()["profile"] == exported


def test_populated_v2_upgrade_preserves_unknown_fields_and_exact_receipt(tmp_path):
    database, payload = populated_v2(tmp_path / "synthetic.sqlite3")
    # Query v2 rows with today's model only after adding v3 nullable columns; obtain
    # the historical serializer's expected shape explicitly below.
    with sqlite3.connect(database.path) as db:
        db.execute("ALTER TABLE personal_correction_episodes ADD COLUMN unknown_legacy TEXT")
        db.execute("DROP TRIGGER pc_v2_episode_immutable")
        db.execute("UPDATE personal_correction_episodes SET unknown_legacy='opaque legacy value'")
        db.execute(
            "CREATE TRIGGER pc_v2_episode_immutable BEFORE UPDATE ON "
            "personal_correction_episodes BEGIN SELECT RAISE(ABORT, 'immutable'); END"
        )
        before = {
            name: db.execute(f"SELECT * FROM {name}").fetchall()
            for (name,) in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name LIKE 'personal_correction_%'"
            ).fetchall()
        }
        columns = {
            name: [r[1] for r in db.execute(f"PRAGMA table_info({name})")] for name in before
        }
    command.upgrade(_alembic_config(database.url), "head")
    store = PersonalCorrectionStore(database)
    with sqlite3.connect(database.path) as db:
        for name in before:
            assert (
                db.execute(f"SELECT {', '.join(columns[name])} FROM {name}").fetchall()
                == before[name]
            )
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert (
            db.execute(
                "SELECT original_text, original_revision, prepared_revision, base_kind "
                "FROM personal_correction_episodes"
            ).fetchone()
            == (None,) * 4
        )
        assert (
            db.execute(
                "SELECT occurrences_json, saved_entry_revision, replacement_json "
                "FROM personal_correction_episode_mappings"
            ).fetchone()
            == (None,) * 3
        )
    receipt = store.approval_detail(payload["approval_id"])
    expected_approval = {
        **payload,
        "id": "episode",
        "created_at": receipt["approval"]["created_at"],
        "mappings": [
            {**payload["mappings"][0], "ordinal": 1, "entry_id": "entry", "alias_id": "alias"}
        ],
    }
    assert receipt["approval"] == expected_approval
    assert set(receipt) == {"approval", "profile", "corrections"}
    assert receipt["profile"] == {"enabled": False, "authorization_generation": 7}
    assert receipt["corrections"][0]["enabled"] is False
    client = TestClient(create_app(Settings(Profile.DEVELOPMENT, database_path=database.path)))
    before_retry = snapshot(database.path)
    response = client.post("/api/personal-corrections/episodes", json=payload)
    assert response.status_code == 200, response.text
    assert (
        response.json()
        == client.get("/api/personal-corrections/episodes/" + payload["approval_id"]).json()
    )
    assert store.approve_reviewed_mappings(ReviewedApproval.model_validate(payload)) == receipt
    for changes, code in (
        ({"approval_id": str(uuid4())}, "personal_correction_version_conflict"),
        ({"applicability_context": "changed"}, "approval_payload_changed"),
    ):
        changed = {**payload, **changes}
        response = client.post("/api/personal-corrections/episodes", json=changed)
        assert response.status_code == 409
        assert response.json()["detail"]["code"] == code
        with pytest.raises(PreparedConflict, match=code):
            store.approve_reviewed_mappings(ReviewedApproval.model_validate(changed))
    assert snapshot(database.path) == before_retry
    command.downgrade(_alembic_config(database.url), "0007_personal_corrections_v2")
    with sqlite3.connect(database.path) as db:
        assert db.execute("SELECT unknown_legacy FROM personal_correction_episodes").fetchone() == (
            "opaque legacy value",
        )
        for name in before:
            assert (
                db.execute(f"SELECT {', '.join(columns[name])} FROM {name}").fetchall()
                == before[name]
            )


@pytest.mark.parametrize("version", ["personal-correction-v1", "personal-correction-v2"])
def test_legacy_candidate_paths_cannot_write_or_derive(initialized_settings, version):
    client = TestClient(create_app(initialized_settings))
    # Version dispatch rejects legacy envelopes before any candidate work.
    payload = {
        "correction_contract_version": version,
        "source_mode": "user_confirmed",
        "prompt_version_id": None,
        "source_kind": "original_selection",
        "review_id": str(uuid4()),
        "passage_id": str(uuid4()),
        "draft_revision": 0,
        "selection_start": 0,
        "selection_end": 5,
        "original_text": "umber",
        "before_text": "umber",
        "after_text": "amber",
    }
    before = snapshot(initialized_settings.database_path)
    response = client.post("/api/personal-corrections/candidates", json=payload)
    # v1's legacy schema differs, but neither path may enter derivation.
    assert response.status_code in (409, 422)
    assert snapshot(initialized_settings.database_path) == before


@pytest.mark.parametrize(
    "before,after,operation,before_span,after_span",
    [
        ("send  parcel!", "send  blue parcel!", "addition", (6, 6), (6, 11)),
        ("blue—parcel", "parcel", "removal", (0, 5), (0, 0)),
        ("parcel", "parcel,\u00a0now!", "addition", (6, 6), (6, 12)),
        ("𐐀 cafe\u0301!", "𐐀 bright cafe\u0301!", "addition", (2, 2), (2, 9)),
        ("red,\u00a0 bird!", "blue;\u00a0bird!", "replacement", (0, 6), (0, 6)),
        ("𐐀" * 198, "𐐀" * 198 + " b", "addition", (198, 198), (198, 200)),
    ],
)
def test_209_exact_character_reconstruction(before, after, operation, before_span, after_span):
    (candidate,) = reviewed_candidates(
        before,
        after,
        expansions=[
            CandidateExpansion(
                queue_position=1,
                source_start=0,
                source_end=len(before),
            )
        ],
    )
    assert candidate["saveable"], candidate["explanation"]
    result = candidate["mapping"]
    assert result["operation"] == operation
    assert result["reusable_before_text"] == before
    assert result["reusable_intended_text"] == after
    assert result["before_change_span"] == {"start": before_span[0], "end": before_span[1]}
    assert result["after_change_span"] == {"start": after_span[0], "end": after_span[1]}
    assert before[: before_span[0]] + after[slice(*after_span)] + before[before_span[1] :] == after
    assert ReviewedMapping.model_validate(result)


@pytest.mark.parametrize("source_kind", ["original_selection", "manual_prepared"])
def test_209_mixed_repairs_independently_expand_without_crossing_neighbor(source_kind):
    before, after = "send old parcel now umber", "send parcel now amber"
    rows = reviewed_candidates(
        before,
        after,
        original_selection=source_kind == "original_selection",
        expansions=[CandidateExpansion(queue_position=1, source_start=0, source_end=20)],
    )
    assert [
        (r["mapping"]["reusable_before_text"], r["mapping"]["reusable_intended_text"]) for r in rows
    ] == [("send old parcel now ", "send parcel now "), ("umber", "amber")]
    rows = reviewed_candidates(
        before,
        after,
        expansions=[
            CandidateExpansion(
                queue_position=2,
                source_start=5,
                source_end=25,
            )
        ],
    )
    assert rows[1]["mapping"] is None
    assert "another change" in rows[1]["explanation"]


@pytest.mark.parametrize(
    "before,after,expansion,explanation",
    [
        ("go go", "go", (0, 5), "ambiguous"),
        ("a b", "a b a b", (0, 3), "ambiguous"),
        ("a b", "b a", (0, 3), "ambiguous"),
        ("send old parcel now umber", "send parcel now amber", (0, 25), "another change"),
        ("send old parcel", "send parcel", (1, 9), "complete lexical token"),
        ("send old parcel", "send parcel", (5, 9), "unchanged anchor"),
        ("parcel", "blue parcel", (0, 7), "frozen source"),
        ("parcel", "blue parcel", (4, 2), "frozen source"),
        ("a" * 199 + " b", "a" * 199 + " blue b", (0, 201), "200 code points"),
        ("send,parcel", "send blue parcel", (0, 11), "exact separators"),
        ("send, parcel now", "send; parcel now blue", (0, 17), "frozen source"),
        ("send, parcel now", "send; parcel now blue", (0, 16), "another change"),
    ],
)
def test_209_unsafe_candidates_stay_visible(before, after, expansion, explanation):
    candidate = reviewed_candidates(
        before,
        after,
        expansions=[
            CandidateExpansion(
                queue_position=1,
                source_start=expansion[0],
                source_end=expansion[1],
            )
        ],
    )[0]
    assert candidate["saveable"] is False
    assert candidate["mapping"] is None
    assert explanation in candidate["explanation"]


@pytest.mark.parametrize(
    "operation,before,after,b,a",
    [
        ("addition", "parcel", "blue parcel", (0, 0), (0, 4)),
        ("replacement", "parcel", "blue parcel", (0, 6), (0, 11)),
        ("addition", "parcel", "blue parcel", (0, 6), (0, 11)),
        ("removal", "blue parcel", "parcel", (0, 5), (0, 6)),
        ("removal", "blue", "", (0, 4), (0, 0)),
        ("addition", "", "blue", (0, 0), (0, 4)),
        ("removal", "go go", "go", (0, 3), (0, 0)),
        ("addition", "parcel!", "parcel? blue", (7, 7), (7, 12)),
        ("addition", "red box", "red blue parcel", (4, 4), (4, 9)),
        ("removal", "blue!", "!", (0, 4), (0, 0)),
        ("addition", "parcel", "parcel " + "b" * 200, (6, 6), (6, 207)),
        ("replacement", "umber", "umber", (0, 5), (0, 5)),
        ("replacement", "umber", "UMBER", (0, 5), (0, 5)),
        ("replacement", "one red parcel", "two red boxes", (0, 14), (0, 13)),
    ],
)
def test_209_independent_mapping_validation(operation, before, after, b, a):
    with pytest.raises(ValidationError):
        ReviewedMapping(
            operation=operation,
            reusable_before_text=before,
            reusable_intended_text=after,
            before_change_span=ApprovalSpan(start=b[0], end=b[1]),
            after_change_span=ApprovalSpan(start=a[0], end=a[1]),
        )


def test_209_original_second_occurrence_anchors_and_exact_display_choices():
    source = "🧭 old box. send old parcel"
    (row,) = reviewed_candidates(
        "old ", "", source=source, source_offset=16, original_selection=True
    )
    assert not row["saveable"]
    (row,) = reviewed_candidates(
        "old ",
        "",
        source=source,
        source_offset=16,
        original_selection=True,
        expansions=[CandidateExpansion(queue_position=1, source_start=11, source_end=20)],
    )
    assert row["mapping"]["reusable_before_text"] == "send old "
    assert row["mapping"]["source_start"] == 11
    first, second = reviewed_candidates("umber and Umber", "amber and Amber")
    assert first["identity_key"] == second["identity_key"] == ["umber", "amber"]
    assert first["original_span"]["text"] != second["original_span"]["text"]
    # Candidate presentation never deduplicates normalized-but-different display choices.
    assert (
        len(
            reviewed_candidates(
                " and ".join(f"umber{i}" for i in range(21)),
                " and ".join(f"amber{i}" for i in range(21)),
            )
        )
        == 21
    )


def test_v2_unicode_and_exact_payload_are_not_current_entry_keys(tmp_path):
    database, payload = populated_v2(tmp_path / "legacy.sqlite3")
    command.upgrade(_alembic_config(database.url), "head")
    store = PersonalCorrectionStore(database)
    before = snapshot(database.path)
    for changed in (
        {"review_id": str(uuid4())},
        {"application_instance_id": str(uuid4())},
        {"draft_revision": 8},
        {"intended_sentence": " A blue boat. "},
        {"mappings": [{**payload["mappings"][0], "reusable_before_text": "BLUE BOOT"}]},
    ):
        candidate = copy.deepcopy(payload)
        candidate.update(changed)
        with pytest.raises((ValidationError, PreparedConflict)):
            store.approve_reviewed_mappings(ReviewedApproval.model_validate(candidate))
    assert snapshot(database.path) == before
